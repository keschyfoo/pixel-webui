"""Web UI for iDotMatrix pixel displays, driven through the ESP32 BLE bridge."""
import asyncio
import logging
import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from idotmatrix.modules.clock import ClockStyle
from idotmatrix.modules.effect import EffectStyle
from idotmatrix.modules.text import TextColorMode, TextMode
from idotmatrix.util.image_utils import ResizeMode
from pydantic import BaseModel, Field

from .display import Config, ConfigStore, DisplayService

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s: %(message)s")

DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
MEDIA_DIR = DATA_DIR / "media"
MEDIA_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR = Path(__file__).parent / "static"
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}
MAX_UPLOAD_BYTES = 20 * 1024 * 1024

store = ConfigStore(DATA_DIR / "config.json", Config(
    esp_host=os.environ.get("ESP_HOST", ""),
    esp_port=int(os.environ.get("ESP_PORT", "81")),
    display_address=os.environ.get("DISPLAY_ADDRESS", ""),
    screen_size=int(os.environ.get("SCREEN_SIZE", "64")),
))
display = DisplayService(store)
app = FastAPI(title="Pixel Web UI")


async def run(label: str, action):
    try:
        await display.run(label, action)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"{label}: {e}") from e
    return {"ok": True}


def rgb(hex_color: str) -> tuple[int, int, int]:
    value = hex_color.lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", value):
        raise HTTPException(status_code=422, detail=f"invalid color {hex_color}")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def media_path(name: str) -> Path:
    path = (MEDIA_DIR / name).resolve()
    if path.parent != MEDIA_DIR.resolve() or not path.is_file():
        raise HTTPException(status_code=404, detail="not found")
    return path


# -- status & connection ---------------------------------------------------------------------------

class ConfigIn(BaseModel):
    esp_host: str = Field(max_length=253)
    esp_port: int = Field(default=81, ge=1, le=65535)
    display_address: str = Field(default="", max_length=17)
    screen_size: Literal[16, 32, 64] = 64


@app.get("/api/status")
async def get_status():
    return await display.status()


@app.post("/api/config")
async def set_config(body: ConfigIn):
    await display.reconfigure(Config(**body.model_dump()))
    return await display.status()


@app.post("/api/connect")
async def connect():
    # `run` connects first, there is nothing else to do
    return await run("Verbinden", lambda _client: asyncio.sleep(0))


@app.post("/api/disconnect")
async def disconnect():
    await display.disconnect()
    return {"ok": True}


# -- basics ----------------------------------------------------------------------------------------

class PowerIn(BaseModel):
    on: bool


class BrightnessIn(BaseModel):
    percent: int = Field(ge=5, le=100)


@app.post("/api/power")
async def power(body: PowerIn):
    return await run("Einschalten" if body.on else "Ausschalten",
                     lambda c: c.turn_on() if body.on else c.turn_off())


@app.post("/api/brightness")
async def brightness(body: BrightnessIn):
    return await run("Helligkeit", lambda c: c.set_brightness(body.percent))


@app.post("/api/sync-time")
async def sync_time():
    return await run("Uhrzeit stellen", lambda c: c.common.set_time(datetime.now()))


# -- clock, text, color, effect --------------------------------------------------------------------

class ClockIn(BaseModel):
    style: int = Field(default=0, ge=0, le=7)
    color: str = "#ffffff"
    show_date: bool = True
    hour24: bool = True


@app.get("/api/options")
async def options():
    return {
        "clock_styles": [s.name for s in ClockStyle],
        "text_modes": [m.name for m in TextMode],
        "text_color_modes": [m.name for m in TextColorMode],
        "effect_styles": [s.name for s in EffectStyle],
        "resize_modes": [m.value for m in ResizeMode],
    }


@app.post("/api/clock")
async def clock(body: ClockIn):
    return await run("Uhr", lambda c: c.clock.show(
        style=body.style, show_date=body.show_date, hour24=body.hour24, color=rgb(body.color)))


class TextIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    mode: int = Field(default=1, ge=0, le=8)
    speed: int = Field(default=80, ge=5, le=100)
    color_mode: int = Field(default=1, ge=0, le=5)
    color: str = "#ffffff"
    bg_color: Optional[str] = None
    font_size: int = Field(default=16, ge=8, le=32)


@app.post("/api/text")
async def text(body: TextIn):
    return await run("Text", lambda c: c.text.show_text(
        body.text, font_size=body.font_size, text_mode=body.mode, speed=body.speed,
        text_color_mode=body.color_mode, text_color=rgb(body.color),
        text_bg_color=rgb(body.bg_color) if body.bg_color else None))


class ColorIn(BaseModel):
    color: str


@app.post("/api/color")
async def color(body: ColorIn):
    return await run("Farbe", lambda c: c.color.show_color(rgb(body.color)))


class EffectIn(BaseModel):
    style: int = Field(ge=0, le=6)
    colors: list[str] = Field(min_length=2, max_length=7)


@app.post("/api/effect")
async def effect(body: EffectIn):
    return await run("Effekt", lambda c: c.effect.show(style=body.style, colors=[rgb(x) for x in body.colors]))


# -- media library ---------------------------------------------------------------------------------

@app.get("/api/media")
async def list_media():
    files = sorted(MEDIA_DIR.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
    return [{"name": p.name, "type": "gif" if p.suffix.lower() == ".gif" else "image", "size": p.stat().st_size}
            for p in files if p.is_file()]


@app.post("/api/media")
async def upload_media(file: UploadFile = File(...)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in IMAGE_EXTENSIONS | {".gif"}:
        raise HTTPException(status_code=415, detail="nur PNG, JPG, BMP, WebP oder GIF")
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Datei zu groß (max. 20 MB)")
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(file.filename).stem)[:40] or "bild"
    name = f"{stem}-{uuid.uuid4().hex[:6]}{ext}"
    (MEDIA_DIR / name).write_bytes(data)
    return {"name": name}


@app.get("/media/{name}")
async def get_media(name: str):
    return FileResponse(media_path(name))


@app.delete("/api/media/{name}")
async def delete_media(name: str):
    media_path(name).unlink()
    return {"ok": True}


class ShowIn(BaseModel):
    resize: Literal["fit", "fill", "stretch"] = "fit"
    pixel_art: bool = False


@app.post("/api/media/{name}/show")
async def show_media(name: str, body: ShowIn):
    path = media_path(name)
    resize = ResizeMode(body.resize)
    if path.suffix.lower() == ".gif":
        return await run("GIF", lambda c: c.gif.upload_gif_file(
            path, resize_mode=resize, palletize=True, progress=display.report_progress))
    return await run("Bild", lambda c: c.image.show_image_file(
        path, resize_mode=resize, palletize=body.pixel_art, progress=display.report_progress))


# -- UI --------------------------------------------------------------------------------------------

app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
