"""
Client for the Pixel Frames gallery (https://pixelart.foofoo.foo, free JSON API, no key).

The server talks to the gallery, not the browser: the UI makes no external requests, and the image list is cached
as the API asks for.
"""
import asyncio
import json
import logging
import re
import time
import urllib.request
from collections import OrderedDict
from typing import Optional
from urllib.parse import urlsplit

LIST_TTL_SECONDS = 3600
RETRY_SECONDS = 30  # after a failed refresh, keep using the old list for this long
TIMEOUT_SECONDS = 15
MAX_LIST_BYTES = 10 * 1024 * 1024
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_CACHED_IMAGES = 200
SIGNATURES = {"gif": (b"GIF87a", b"GIF89a"), "png": (b"\x89PNG\r\n\x1a\n",)}

log = logging.getLogger(__name__)


class GalleryError(RuntimeError):
    pass


class Gallery:
    def __init__(self, url: str) -> None:
        self.url = url.strip().rstrip("/")
        self._images: dict[str, dict] = {}
        self._refresh_at = 0.0
        self._list_lock = asyncio.Lock()
        self._files: OrderedDict[str, bytes] = OrderedDict()
        self._downloads = asyncio.Semaphore(6)

    @property
    def enabled(self) -> bool:
        return bool(self.url)

    async def images(self) -> dict[str, dict]:
        """All images by id, in the order of the gallery. An outdated list is better than none."""
        async with self._list_lock:
            if not self._images or time.monotonic() >= self._refresh_at:
                try:
                    raw = await asyncio.to_thread(self._get, f"{self.url}/api/v1/images.json", MAX_LIST_BYTES)
                    images = self._parse(raw)
                except Exception as e:  # noqa: BLE001
                    if not self._images:
                        raise GalleryError(f"gallery not reachable: {e}") from e
                    log.warning("could not refresh the gallery list: %s", e)
                    self._refresh_at = time.monotonic() + RETRY_SECONDS
                else:
                    self._images = images
                    self._files.clear()  # pictures may have changed as well
                    self._refresh_at = time.monotonic() + LIST_TTL_SECONDS
            return self._images

    async def file(self, image: dict) -> bytes:
        """The original file of an entry of `images()`."""
        key = image["id"]
        if key in self._files:
            self._files.move_to_end(key)
            return self._files[key]
        async with self._downloads:
            try:
                data = await asyncio.to_thread(self._get, image["url"], MAX_IMAGE_BYTES)
            except Exception as e:  # noqa: BLE001
                raise GalleryError(f"could not download {image['title']}: {e}") from e
        if not data.startswith(SIGNATURES[image["format"]]):
            raise GalleryError(f"{image['title']} is not a {image['format'].upper()} file")
        self._files[key] = data
        while len(self._files) > MAX_CACHED_IMAGES:
            self._files.popitem(last=False)
        return data

    def _parse(self, raw: bytes) -> dict[str, dict]:
        images = {}
        for entry in json.loads(raw)["images"]:
            image_id, fmt, url = entry.get("id"), entry.get("format"), entry.get("url")
            # the id becomes a file name and the server fetches the url, so take nothing unexpected
            if not (isinstance(image_id, str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,59}", image_id)
                    and fmt in SIGNATURES and isinstance(url, str) and self._same_origin(url)):
                log.warning("skipping unexpected gallery entry %r", image_id)
                continue
            images[image_id] = {
                "id": image_id,
                "title": str(entry.get("title") or image_id),
                "tags": [str(tag) for tag in entry.get("tags") or []],
                "author": str(entry.get("author") or ""),
                "format": fmt,
                "url": url,
            }
        return images

    def _same_origin(self, url: str) -> bool:
        return urlsplit(url)[:2] == urlsplit(self.url)[:2]

    def _get(self, url: str, limit: int) -> bytes:
        # many sites block the default user agent of urllib
        request = urllib.request.Request(url, headers={"User-Agent": "gallery-client/1.0"})
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            if not self._same_origin(response.url):
                raise GalleryError("unexpected redirect to another site")
            data = response.read(limit + 1)
        if len(data) > limit:
            raise GalleryError("the answer is too large")
        return data
