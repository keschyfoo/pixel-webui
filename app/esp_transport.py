"""
A `Transport` for idotmatrix-api-client that talks to the display through the ESP32 BLE bridge
(project `esp32-ble-bridge`) over a WebSocket instead of a local Bluetooth adapter.

Bridge protocol (see the README of the bridge):
  text  -> {"op": "connect", "addr": ""} / "disconnect" / "subscribe" / "read" / "status" / "scan"
  text  <- {"ev": "connected" | "error" | "subscribed" | "read" | "ack" | "disconnected" | ...}
  bin   -> [0x01 write without response | 0x02 write with response][seq u16 BE][payload]
  bin   <- [0x80][notification payload]
"""
import asyncio
import contextlib
import itertools
import json
import logging
from collections import deque
from collections.abc import Callable
from typing import Any, Optional

import websockets

BIN_WRITE_NO_RESPONSE = 0x01
BIN_WRITE_RESPONSE = 0x02
BIN_NOTIFY = 0x80

log = logging.getLogger(__name__)


class BridgeError(RuntimeError):
    pass


class EspTransport:
    """Implements `idotmatrix.transport.Transport` over the ESP32 bridge."""

    WRITE_WINDOW = 16

    def __init__(
        self,
        url: str,
        display_address: str | None,
        on_disconnected: Callable[[], None],
        connect_timeout: float = 30.0,
        write_timeout: float = 10.0,
    ) -> None:
        self.url = url
        self.address = display_address or "auto"
        self._wanted = "" if display_address in (None, "", "auto") else display_address
        self._on_disconnected = on_disconnected
        self._connect_timeout = connect_timeout
        self._write_timeout = write_timeout
        self._ws: Optional[websockets.ClientConnection] = None
        self._reader: Optional[asyncio.Task] = None
        self._ble_connected = False
        self._mtu = 23
        self._seq = itertools.count(1)
        self._acks: dict[int, asyncio.Future] = {}
        self._pending_writes: deque[int] = deque()
        self._write_failed = False
        self._reads: dict[int, asyncio.Future] = {}
        self._events: dict[str, asyncio.Future] = {}
        self._op_lock = asyncio.Lock()
        self._notify_callback: Optional[Callable[[bytes], None]] = None
        self.status: dict[str, Any] = {}

    # -- Transport -------------------------------------------------------------------------------

    @property
    def is_connected(self) -> bool:
        return self._ws is not None and self._ble_connected

    async def connect(self) -> None:
        await self._open_ws()
        reply = await self._control({"op": "connect", "addr": self._wanted}, ("connected",), self._connect_timeout)
        self._ble_connected = True
        self._mtu = int(reply.get("mtu") or 23)
        self.address = reply.get("addr") or self.address
        self.status = reply
        log.info("bridge connected to %s (%s), mtu %s", reply.get("name"), self.address, self._mtu)

    async def disconnect(self) -> None:
        if self._ws is not None:
            with contextlib.suppress(Exception):
                await self.flush()
            with contextlib.suppress(Exception):
                await self._control({"op": "disconnect"}, ("disconnected",), 5)
        await self._close_ws()
        self._ble_connected = False

    async def write(self, data: bytes | bytearray, response: bool) -> None:
        """
        Writes are pipelined: up to `WRITE_WINDOW` of them are on their way at once and `write` only waits when the
        window is full. The bridge performs them strictly in order. Waiting for every single acknowledgement would add
        a WiFi round trip (30-100 ms, the ESP32 has to keep WiFi power saving on while Bluetooth runs) to every write.
        A failed write is reported by the next call to `write` or `flush`. It also counts as a lost display link,
        so the next action connects again (cheap if the bridge still has the link).
        """
        self._raise_failed_write()
        ws = self._require_ws()
        while len(self._pending_writes) >= self.WRITE_WINDOW:
            await self._await_write(self._pending_writes.popleft())
        seq = next(self._seq) & 0xFFFF
        future = asyncio.get_running_loop().create_future()
        self._acks[seq] = future
        frame = bytes([BIN_WRITE_RESPONSE if response else BIN_WRITE_NO_RESPONSE, seq >> 8, seq & 0xFF]) + bytes(data)
        await ws.send(frame)
        self._pending_writes.append(seq)

    async def flush(self) -> None:
        """Waits until all pipelined writes are done."""
        while self._pending_writes:
            await self._await_write(self._pending_writes.popleft())
        self._raise_failed_write()

    async def read(self) -> bytes:
        await self.flush()
        return await self._read("data")

    async def read_device_name(self) -> bytes:
        await self.flush()
        return await self._read("name")

    async def start_notify(self, callback: Callable[[bytes], None]) -> None:
        await self.flush()
        self._notify_callback = callback
        await self._control({"op": "subscribe"}, ("subscribed",), 10)

    async def max_write_without_response_size(self) -> int:
        # 3 bytes of the ATT MTU are used by the ATT header
        return max(20, self._mtu - 3)

    # -- extras for the web UI -------------------------------------------------------------------

    async def bridge_status(self) -> dict:
        await self._open_ws()
        return await self._control({"op": "status"}, ("status",), 5)

    async def check_link(self) -> bool:
        """Asks the bridge whether it still has the display link; a dead link is handled like a disconnect."""
        if not self.is_connected:
            return False
        try:
            status = await self._control({"op": "status"}, ("status",), 3)
        except Exception as e:  # noqa: BLE001
            self._link_lost(f"bridge status failed: {e}")
            return False
        if status.get("ble") != "connected":
            self._link_lost("the bridge has no display link")
            return False
        return True

    # -- internals -------------------------------------------------------------------------------

    async def _await_write(self, seq: int) -> None:
        future = self._acks.get(seq)
        if future is None:
            return
        try:
            ok = await asyncio.wait_for(future, self._write_timeout)
        finally:
            self._acks.pop(seq, None)
        if not ok:
            self._write_failed = True

    def _raise_failed_write(self) -> None:
        if self._write_failed:
            self._write_failed = False
            # writes queued behind the failed one are pointless now; the next action must start clean
            self._drop_pending_writes()
            raise BridgeError("the bridge could not write to the display")

    def _drop_pending_writes(self) -> None:
        for seq in self._pending_writes:
            future = self._acks.pop(seq, None)
            if future is not None and not future.done():
                future.cancel()
        self._pending_writes.clear()

    def _link_lost(self, reason: str) -> None:
        if self._ble_connected:
            log.warning("display link lost: %s", reason)
            self._ble_connected = False
            self._on_disconnected()

    def _require_ws(self) -> websockets.ClientConnection:
        if self._ws is None:
            raise BridgeError("not connected to the bridge")
        return self._ws

    async def _open_ws(self) -> None:
        if self._ws is not None:
            return
        log.info("connecting to bridge %s", self.url)
        try:
            self._ws = await asyncio.wait_for(
                websockets.connect(self.url, max_size=2**20, ping_interval=20, ping_timeout=20), 10)
        except Exception as e:
            raise BridgeError(f"bridge {self.url} not reachable: {e}") from e
        hello = json.loads(await asyncio.wait_for(self._ws.recv(), 5))
        self.status = hello
        self._reader = asyncio.create_task(self._read_loop(self._ws))

    async def _close_ws(self) -> None:
        ws, self._ws = self._ws, None
        if self._reader is not None:
            self._reader.cancel()
            self._reader = None
        if ws is not None:
            with contextlib.suppress(Exception):
                await ws.close()
        self._fail_pending(BridgeError("connection to the bridge closed"))
        self._pending_writes.clear()

    async def _control(self, message: dict, expected: tuple[str, ...], timeout: float) -> dict:
        async with self._op_lock:
            ws = self._require_ws()
            future = asyncio.get_running_loop().create_future()
            for ev in expected + ("error",):
                self._events[ev] = future
            try:
                await ws.send(json.dumps(message))
                reply = await asyncio.wait_for(future, timeout)
            finally:
                for ev in expected + ("error",):
                    if self._events.get(ev) is future:
                        del self._events[ev]
            if reply.get("ev") == "error":
                raise BridgeError(f"{reply.get('op')}: {reply.get('msg')}")
            return reply

    async def _read(self, what: str) -> bytes:
        ws = self._require_ws()
        request_id = next(self._seq)
        future = asyncio.get_running_loop().create_future()
        self._reads[request_id] = future
        try:
            await ws.send(json.dumps({"op": "read", "what": what, "id": request_id}))
            return await asyncio.wait_for(future, 10)
        finally:
            self._reads.pop(request_id, None)

    async def _read_loop(self, ws: websockets.ClientConnection) -> None:
        try:
            async for message in ws:
                if isinstance(message, bytes):
                    if message and message[0] == BIN_NOTIFY and self._notify_callback is not None:
                        try:
                            self._notify_callback(message[1:])
                        except Exception:  # noqa: BLE001 - a bad callback must not kill the reader
                            log.exception("notification callback failed")
                    continue
                self._handle_text(json.loads(message))
        except asyncio.CancelledError:
            return
        except Exception as e:  # noqa: BLE001
            log.warning("bridge connection lost: %s", e)
        # the socket is gone: the display link is gone with it
        if self._ws is ws:
            self._ws = None
            self._reader = None
            self._fail_pending(BridgeError("connection to the bridge lost"))
            self._link_lost("connection to the bridge lost")

    def _handle_text(self, msg: dict) -> None:
        ev = msg.get("ev")
        if ev == "ack":
            ok = bool(msg.get("ok"))
            future = self._acks.get(msg.get("seq"))
            if future is not None and not future.done():
                future.set_result(ok)
            if not ok:
                # Handled right away, not when the pipelined write is awaited: the bridge retries a write for a while
                # before it gives up, so the link is most likely gone even if no "disconnected" event comes.
                self._write_failed = True
                self._link_lost("the bridge could not write to the display")
            return
        if ev == "read":
            future = self._reads.get(msg.get("id"))
            if future is not None and not future.done():
                future.set_result(bytes.fromhex(msg.get("hex", "")))
            return
        if ev == "error" and msg.get("op") == "read":
            for future in self._reads.values():
                if not future.done():
                    future.set_exception(BridgeError(msg.get("msg", "read failed")))
            return
        future = self._events.get(ev)
        if future is not None and not future.done():
            future.set_result(msg)
            return
        if ev == "disconnected":
            self._link_lost("the bridge reports that the display disconnected")

    def _fail_pending(self, error: Exception) -> None:
        for futures in (self._acks, self._reads, self._events):
            for future in futures.values():
                if not future.done():
                    future.set_exception(error)
