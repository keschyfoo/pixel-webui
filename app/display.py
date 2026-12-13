"""Keeps one connection to the display (through the ESP32 bridge) and serializes all commands to it."""
import asyncio
import json
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import websockets
from idotmatrix import IDotMatrixClient, ScreenSize

from .esp_transport import EspTransport

log = logging.getLogger(__name__)

SCREEN_SIZES = {16: ScreenSize.SIZE_16x16, 32: ScreenSize.SIZE_32x32, 64: ScreenSize.SIZE_64x64}


@dataclass
class Config:
    esp_host: str = ""
    esp_port: int = 81
    display_address: str = ""  # empty: the bridge picks the IDM-* display with the best signal
    screen_size: int = 64


class ConfigStore:
    def __init__(self, path: Path, defaults: Config) -> None:
        self.path = path
        self.config = defaults
        if path.exists():
            stored = json.loads(path.read_text())
            self.config = Config(**{**asdict(defaults), **stored})

    def save(self, config: Config) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(asdict(config), indent=2))
        self.config = config


@dataclass
class Job:
    """What the display is busy with right now, for the progress shown in the UI."""

    label: str
    media: Optional[str] = None  # file name, for media transfers
    phase: str = "connecting"  # connecting | preparing | transferring
    done: int = 0
    total: int = 0
    size_bytes: int = 0
    estimated_seconds: float = 0.0
    started_at: float = field(default_factory=time.time)
    transfer_started_at: Optional[float] = None


class JobCancelled(Exception):
    pass


class LinkLost(Exception):
    """The display link went down while an action ran."""


class DisplayService:
    def __init__(self, store: ConfigStore, state_path: Path) -> None:
        self.store = store
        self.state_path = state_path
        self.client: Optional[IDotMatrixClient] = None
        self.transport: Optional[EspTransport] = None
        self.lock = asyncio.Lock()
        self.job: Optional[Job] = None
        self.now_showing: Optional[dict] = None
        self.last_error: Optional[str] = None
        self._task: Optional[asyncio.Task] = None
        self._link_lost_in_task = False
        self._bridge_cache: tuple[float, dict] = (0.0, {})
        self._load_state()

    def _load_state(self) -> None:
        """What was shown last survives a restart of the container (the display keeps showing it)."""
        try:
            self.now_showing = json.loads(self.state_path.read_text()).get("now_showing")
        except (OSError, ValueError):
            self.now_showing = None

    def _save_state(self) -> None:
        try:
            self.state_path.write_text(json.dumps({"now_showing": self.now_showing}))
        except OSError:
            log.warning("could not write %s", self.state_path)

    @property
    def config(self) -> Config:
        return self.store.config

    @property
    def bridge_url(self) -> str:
        return f"ws://{self.config.esp_host}:{self.config.esp_port}"

    @property
    def connected(self) -> bool:
        return self.transport is not None and self.transport.is_connected

    def _make_client(self) -> IDotMatrixClient:
        def factory(_address, on_disconnected):
            def lost():
                on_disconnected()
                # do not let a running action wait for answers that cannot come any more
                if self._task is not None and not self._task.done():
                    self._link_lost_in_task = True
                    self._task.cancel()

            self.transport = EspTransport(self.bridge_url, self.config.display_address or None, lost)
            return self.transport

        return IDotMatrixClient(
            screen_size=SCREEN_SIZES.get(self.config.screen_size, ScreenSize.SIZE_64x64),
            mac_address="auto",
            transport_factory=factory,
            install_signal_handlers=False,
        )

    async def _ensure_connected(self) -> IDotMatrixClient:
        if not self.config.esp_host:
            raise RuntimeError("no ESP32 address configured (see Settings)")
        if self.client is None:
            self.client = self._make_client()
        if not self.connected:
            await self.client.connect()
            # the display has no clock source of its own
            await self.client.common.set_time(datetime.now())
        return self.client

    async def run(
        self,
        label: str,
        action: Callable[[IDotMatrixClient], Awaitable[Any]],
        showing: Optional[dict] = None,
        media: Optional[str] = None,
    ) -> Any:
        """
        Runs `action` with a connected client, one at a time. `showing` describes the result for the UI.
        If the display link turns out to be dead, it connects again and runs `action` once more.
        """
        async with self.lock:
            self.job = Job(label=label, media=media)
            try:
                try:
                    result = await self._run_once(label, action)
                except LinkLost as e:
                    log.warning("%s: %s, connecting again", label, e)
                    self.job = Job(label=label, media=media)
                    result = await self._run_once(label, action)
                self.last_error = None
                if showing is not None:
                    self.now_showing = {**showing, "since": time.time()}
                    self._save_state()
                return result
            except JobCancelled:
                raise
            except Exception as e:
                log.exception("%s failed", label)
                self.last_error = f"{label}: {e}"
                raise
            finally:
                self._task = None
                self.job = None

    async def _run_once(self, label: str, action: Callable[[IDotMatrixClient], Awaitable[Any]]) -> Any:
        client = await self._ensure_connected()
        self.job.phase = "preparing"
        self._link_lost_in_task = False
        self._task = asyncio.ensure_future(action(client))
        try:
            return await self._task
        except asyncio.CancelledError:
            if not self._task.cancelled():
                raise
            if self._link_lost_in_task:
                raise LinkLost("the display disconnected") from None
            raise JobCancelled(f"{label} cancelled") from None
        except Exception as e:
            # A link that died silently looks like a write error or a missing answer from the display.
            if self._link_lost_in_task or not await self._link_ok():
                raise LinkLost(f"the display disconnected ({e})") from e
            raise

    async def _link_ok(self) -> bool:
        if self.transport is None:
            return False
        try:
            return await self.transport.check_link()
        except Exception:  # noqa: BLE001
            return False

    def cancel(self) -> bool:
        if self._task is not None and not self._task.done():
            self._task.cancel()
            return True
        return False

    def start_transfer(self, size_bytes: int, estimated_seconds: float) -> None:
        if self.job is not None:
            self.job.phase = "transferring"
            self.job.size_bytes = size_bytes
            self.job.estimated_seconds = estimated_seconds
            self.job.transfer_started_at = time.time()

    def report_progress(self, done: int, total: int) -> None:
        if self.job is not None:
            self.job.done = done
            self.job.total = total

    async def disconnect(self) -> None:
        self.cancel()
        async with self.lock:
            if self.client is not None:
                try:
                    await self.client.disconnect()
                except Exception:  # noqa: BLE001
                    log.exception("disconnect failed")
            self.client = None
            self.transport = None

    async def reconfigure(self, config: Config) -> None:
        await self.disconnect()
        self.store.save(config)
        self._bridge_cache = (0.0, {})

    async def bridge_status(self) -> dict:
        """The status of the bridge itself, also when no display is connected (cached for a few seconds)."""
        if self.connected:
            return {**self.transport.status, "reachable": True}
        cached_at, cached = self._bridge_cache
        if time.monotonic() - cached_at < 5:
            return cached
        status: dict = {"reachable": False}
        if self.config.esp_host:
            try:
                async with asyncio.timeout(3):
                    async with websockets.connect(self.bridge_url) as ws:
                        status = json.loads(await ws.recv())
                        status["reachable"] = True
            except Exception as e:  # noqa: BLE001
                status["error"] = str(e) or type(e).__name__
        self._bridge_cache = (time.monotonic(), status)
        return status

    async def status(self) -> dict:
        bridge = await self.bridge_status()
        transport_status = self.transport.status if self.connected else {}
        return {
            "config": asdict(self.config),
            "bridge": {
                "reachable": bridge.get("reachable", False),
                "fw": bridge.get("fw"),
                "host": bridge.get("host"),
                "ip": bridge.get("ip"),
                "wifi_rssi": bridge.get("wifi_rssi"),
                "uptime_s": bridge.get("uptime_s"),
                "error": bridge.get("error"),
            },
            "display": {
                "connected": self.connected,
                "name": transport_status.get("name"),
                "address": transport_status.get("addr"),
                "mtu": transport_status.get("mtu"),
                "interval_ms": transport_status.get("interval_ms"),
            },
            "job": asdict(self.job) if self.job else None,
            "now_showing": self.now_showing,
            "last_error": self.last_error,
            "server_time": time.time(),
        }
