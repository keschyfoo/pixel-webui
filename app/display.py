"""Keeps one connection to the display (through the ESP32 bridge) and serializes all commands to it."""
import asyncio
import json
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass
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


class DisplayService:
    def __init__(self, store: ConfigStore) -> None:
        self.store = store
        self.client: Optional[IDotMatrixClient] = None
        self.transport: Optional[EspTransport] = None
        self.lock = asyncio.Lock()
        self.busy: Optional[str] = None
        self.progress: Optional[tuple[int, int]] = None
        self.last_error: Optional[str] = None
        self.last_ok: Optional[str] = None
        self._bridge_cache: tuple[float, dict] = (0.0, {})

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
            self.transport = EspTransport(self.bridge_url, self.config.display_address or None, on_disconnected)
            return self.transport

        return IDotMatrixClient(
            screen_size=SCREEN_SIZES.get(self.config.screen_size, ScreenSize.SIZE_64x64),
            mac_address="auto",
            transport_factory=factory,
            install_signal_handlers=False,
        )

    async def _ensure_connected(self) -> IDotMatrixClient:
        if not self.config.esp_host:
            raise RuntimeError("Keine ESP32-Adresse eingetragen")
        if self.client is None:
            self.client = self._make_client()
        if not self.connected:
            await self.client.connect()
            # the display has no clock source of its own
            await self.client.common.set_time(datetime.now())
        return self.client

    async def run(self, label: str, action: Callable[[IDotMatrixClient], Awaitable[Any]]) -> Any:
        async with self.lock:
            self.busy = label
            self.progress = None
            try:
                client = await self._ensure_connected()
                result = await action(client)
                self.last_error = None
                self.last_ok = label
                return result
            except Exception as e:
                log.exception("%s failed", label)
                self.last_error = f"{label}: {e}"
                raise
            finally:
                self.busy = None
                self.progress = None

    def report_progress(self, done: int, total: int) -> None:
        self.progress = (done, total)

    async def disconnect(self) -> None:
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
        if self.transport is not None and self.transport.is_connected:
            return self.transport.status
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
                "reachable": bridge.get("reachable", self.connected),
                "fw": bridge.get("fw"),
                "host": bridge.get("host"),
                "wifi_rssi": bridge.get("wifi_rssi"),
                "error": bridge.get("error"),
            },
            "display": {
                "connected": self.connected,
                "name": transport_status.get("name"),
                "address": transport_status.get("addr"),
                "mtu": transport_status.get("mtu"),
            },
            "busy": self.busy,
            "progress": self.progress,
            "last_error": self.last_error,
            "last_ok": self.last_ok,
        }
