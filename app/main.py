"""Web UI for iDotMatrix pixel displays, driven through the ESP32 BLE bridge."""
import asyncio
import logging
import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, File, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from idotmatrix.modules.clock import ClockStyle
from idotmatrix.modules.effect import EffectStyle
from idotmatrix.modules.text import TextColorMode, TextMode
from idotmatrix.util.image_utils import ResizeMode
from pydantic import BaseModel, Field

from .display import Config, ConfigStore, DisplayService, JobCancelled
from .gallery import Gallery, GalleryError

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s: %(message)s")

DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
# GIFs and pictures; usually a bind mount, so files can be dropped in from the host as well
MEDIA_DIR = Path(os.environ.get("MEDIA_DIR", DATA_DIR / "media"))
MEDIA_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR = Path(__file__).parent / "static"
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}
MEDIA_EXTENSIONS = IMAGE_EXTENSIONS | {".gif"}
MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_MB", "20")) * 1024 * 1024
EXAMPLES_DIR = Path(__file__).parent.parent / "examples"
log = logging.getLogger("pixel")


def seed_examples() -> None:
    """Copies the example GIFs into an empty media folder, once. Deleted examples do not come back."""
    marker = DATA_DIR / ".examples-seeded"
    if os.environ.get("SEED_EXAMPLES", "true").lower() in ("0", "false", "no") or marker.exists():
        return
    has_media = any(p.suffix.lower() in MEDIA_EXTENSIONS for p in MEDIA_DIR.iterdir() if p.is_file())
    try:
        if not has_media and EXAMPLES_DIR.is_dir():
            for gif in sorted(EXAMPLES_DIR.glob("*.gif")):
                shutil.copyfile(gif, MEDIA_DIR / gif.name)
                log.info("added example %s", gif.name)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        marker.touch()
    except OSError as e:
        log.warning("could not add the example GIFs: %s", e)


def not_writable_hint(path) -> str:
    return (f"{path} is not writable for the user the app runs as ({os.getuid()}:{os.getgid()}). "
            f"Give the host folder to that user (PUID/PGID), e.g. `chown -R {os.getuid()}:{os.getgid()} <folder>`.")


def check_writable() -> None:
    for folder in (DATA_DIR, MEDIA_DIR):
        if not os.access(folder, os.W_OK):
            log.error(not_writable_hint(folder))


seed_examples()
check_writable()

store = ConfigStore(DATA_DIR / "config.json", Config(
    esp_host=os.environ.get("ESP_HOST", ""),
    esp_port=int(os.environ.get("ESP_PORT", "81")),
    display_address=os.environ.get("DISPLAY_ADDRESS", ""),
    screen_size=int(os.environ.get("SCREEN_SIZE", "64")),
))
display = DisplayService(store, DATA_DIR / "state.json")
gallery = Gallery(os.environ.get("GALLERY_URL", "https://pixelart.foofoo.foo"))
app = FastAPI(title="Pixel Display", version="0.9.0")


@app.exception_handler(PermissionError)
async def permission_error(_request, e: PermissionError):
    # a folder mounted from the host belongs to another user: say so instead of "Internal Server Error"
    log.error("permission denied: %s", e)
    path = Path(e.filename) if e.filename else None
    folder = path if path is None or path.is_dir() else path.parent
    return JSONResponse(status_code=500, content={"detail": f"Permission denied: {not_writable_hint(folder or 'a folder')}"})


@app.middleware("http")
async def revalidate_ui_files(request, call_next):
    """The UI files are small: let browsers revalidate them (ETag), so an update shows up right away."""
    response = await call_next(request)
    if not request.url.path.startswith(("/api/", "/media/")):
        response.headers["Cache-Control"] = "no-cache"
    return response


async def run(label: str, action, showing: Optional[dict] = None, media: Optional[str] = None):
    try:
        await display.run(label, action, showing=showing, media=media)
    except JobCancelled as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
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
    if path.parent != MEDIA_DIR.resolve() or not path.is_file() or path.suffix.lower() not in MEDIA_EXTENSIONS:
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
    return await run("Connecting", lambda _client: asyncio.sleep(0))


@app.post("/api/disconnect")
async def disconnect():
    await display.disconnect()
    return {"ok": True}


@app.post("/api/cancel")
async def cancel():
    return {"cancelled": display.cancel()}


# -- basics ----------------------------------------------------------------------------------------

class PowerIn(BaseModel):
    on: bool


class BrightnessIn(BaseModel):
    percent: int = Field(ge=5, le=100)


@app.post("/api/power")
async def power(body: PowerIn):
    return await run("Turning on" if body.on else "Turning off",
                     lambda c: c.turn_on() if body.on else c.turn_off())


@app.post("/api/brightness")
async def brightness(body: BrightnessIn):
    return await run("Brightness", lambda c: c.set_brightness(body.percent))


@app.post("/api/sync-time")
async def sync_time():
    return await run("Setting the time", lambda c: c.common.set_time(datetime.now()))


# -- clock, text, color, effect --------------------------------------------------------------------

@app.get("/api/options")
async def options():
    return {
        "clock_styles": [s.name for s in ClockStyle],
        "text_modes": [m.name for m in TextMode],
        "text_color_modes": [m.name for m in TextColorMode],
        "effect_styles": [s.name for s in EffectStyle],
        "resize_modes": [m.value for m in ResizeMode],
        "gallery": gallery.enabled,
    }


class ClockIn(BaseModel):
    style: int = Field(default=0, ge=0, le=7)
    color: str = "#ffffff"
    show_date: bool = True
    hour24: bool = True


@app.post("/api/clock")
async def clock(body: ClockIn):
    return await run("Clock", lambda c: c.clock.show(
        style=body.style, show_date=body.show_date, hour24=body.hour24, color=rgb(body.color)),
        showing={"kind": "clock", "title": ClockStyle(body.style).name, "color": body.color})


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
        text_bg_color=rgb(body.bg_color) if body.bg_color else None),
        showing={"kind": "text", "title": body.text, "color": body.color})


class ColorIn(BaseModel):
    color: str


@app.post("/api/color")
async def color(body: ColorIn):
    return await run("Solid color", lambda c: c.color.show_color(rgb(body.color)),
                     showing={"kind": "color", "title": body.color, "color": body.color})


class EffectIn(BaseModel):
    style: int = Field(ge=0, le=6)
    colors: list[str] = Field(min_length=2, max_length=7)


@app.post("/api/effect")
async def effect(body: EffectIn):
    return await run("Effect", lambda c: c.effect.show(style=body.style, colors=[rgb(x) for x in body.colors]),
                     showing={"kind": "effect", "title": EffectStyle(body.style).name, "colors": body.colors})


# -- media library ---------------------------------------------------------------------------------

@app.get("/api/media")
async def list_media():
    files = [p for p in MEDIA_DIR.iterdir()
             if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in MEDIA_EXTENSIONS]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return [{"name": p.name, "type": "gif" if p.suffix.lower() == ".gif" else "image",
             "size": p.stat().st_size, "modified": p.stat().st_mtime} for p in files]


def unique_name(filename: str) -> str:
    """Keeps the original name (made safe), adds a counter if the file exists already."""
    path = Path(filename)
    stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", path.stem).strip("._")[:60] or "image"
    ext = path.suffix.lower()
    name, counter = f"{stem}{ext}", 2
    while (MEDIA_DIR / name).exists():
        name, counter = f"{stem}-{counter}{ext}", counter + 1
    return name


@app.post("/api/media")
async def upload_media(file: UploadFile = File(...)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in MEDIA_EXTENSIONS:
        raise HTTPException(status_code=415, detail="only PNG, JPG, BMP, WebP or GIF files")
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"file too large (max. {MAX_UPLOAD_BYTES // 1024 // 1024} MB)")
    name = unique_name(file.filename)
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
    is_gif = path.suffix.lower() == ".gif"

    async def send(client):
        # converting first tells the size of the transfer, so the UI can show a real progress and an estimate
        if is_gif:
            converted = await client.gif.convert_gif_file(path, resize_mode=resize, palletize=True)
        else:
            converted = await client.image.convert_image_file(path, resize_mode=resize, palletize=body.pixel_art)
        # measured through the bridge: about 7.5 KB/s, a bit slower than the library's estimate for local Bluetooth
        display.start_transfer(converted.size_bytes, max(converted.upload_seconds, 0.3 + converted.size_bytes / 7500))
        if is_gif:
            await client.gif.upload_gif_data(converted.data, progress=display.report_progress)
        else:
            await client.image.show_image_data(converted.data, progress=display.report_progress)

    return await run("GIF" if is_gif else "Image", send, media=name,
                     showing={"kind": "gif" if is_gif else "image", "title": name, "media": name})


# -- online gallery --------------------------------------------------------------------------------

@app.exception_handler(GalleryError)
async def gallery_error(_request, e: GalleryError):
    log.warning("%s", e)
    return JSONResponse(status_code=502, content={"detail": str(e)})


async def gallery_image(image_id: str) -> dict:
    image = (await gallery.images()).get(image_id) if gallery.enabled else None
    if image is None:
        raise HTTPException(status_code=404, detail="not in the gallery")
    return image


@app.get("/api/gallery")
async def list_gallery():
    """`enabled` is false if GALLERY_URL is empty."""
    images = (await gallery.images()).values() if gallery.enabled else ()
    return {"enabled": gallery.enabled, "url": gallery.url,
            "images": [{k: v for k, v in image.items() if k != "url"} for image in images]}


@app.get("/api/gallery/{image_id}/file")
async def get_gallery_file(image_id: str):
    image = await gallery_image(image_id)
    return Response(await gallery.file(image), media_type=f"image/{image['format']}",
                    headers={"Cache-Control": "max-age=86400"})


@app.post("/api/gallery/{image_id}/import")
async def import_gallery_image(image_id: str):
    """Copies the picture into the media folder. Importing it again returns the copy that is already there."""
    image = await gallery_image(image_id)
    data = await gallery.file(image)
    suffix = f".{image['format']}"
    for path in MEDIA_DIR.glob(f"{image_id}*{suffix}"):
        if path.is_file() and path.stat().st_size == len(data) and path.read_bytes() == data:
            return {"name": path.name, "created": False}
    name = unique_name(f"{image_id}{suffix}")
    (MEDIA_DIR / name).write_bytes(data)
    return {"name": name, "created": True}


# -- UI --------------------------------------------------------------------------------------------

app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
