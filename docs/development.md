# Development

## Local run

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
DATA_DIR=./data MEDIA_DIR=./media ESP_HOST=192.168.1.50 \
  .venv/bin/uvicorn app.main:app --reload --port 8080
```

Python 3.12 or newer (the library requires it); the image uses 3.13. Dependencies are pinned in
[requirements.txt](../requirements.txt).

## Project layout

```
app/
  main.py            REST API, media library, static files
  display.py         DisplayService, Job, config/state persistence
  esp_transport.py   Transport over the ESP32 bridge
  static/            index.html, app.css, app.js
docs/                this documentation
Dockerfile, docker-compose.yml, .env.example
```

## Testing

There are no automated tests yet. A change is checked against real hardware:

1. `docker compose up -d --build`, open the UI, the bridge chip must turn green.
2. Connect; the side column shows the display name, MTU 517 and a 15 ms interval.
3. Show a picture, a GIF, the clock, a text, a color and an effect, and check the display.
4. Send a large GIF (200 KB or more): the transfer sheet must show packets, percentage and time left, and Cancel
   must stop it with a "cancelled" toast. The next action must still work.
5. Copy a file into `./media`: it must appear in the library within 15 s.

The display caches GIFs: sending the same GIF again finishes after the first packet. Use a modified file to test
transfer progress.

Without the UI, the transport can be driven directly:

```python
import asyncio
from idotmatrix import IDotMatrixClient, ScreenSize
from app.esp_transport import EspTransport

async def main():
    client = IDotMatrixClient(
        screen_size=ScreenSize.SIZE_64x64, mac_address="auto", install_signal_handlers=False,
        transport_factory=lambda _addr, on_lost: EspTransport("ws://192.168.1.50:81", None, on_lost))
    await client.connect()
    await client.clock.show(style=3, color=(0, 200, 255))
    await client.disconnect()

asyncio.run(main())
```

## Conventions

- Everything in English: UI, messages, comments, docs.
- Display commands belong in idotmatrix-api-client; this app only orchestrates them.
- Every display action goes through `DisplayService.run()`, so actions never interleave.
- Long media actions convert first, then call `display.start_transfer()` and pass `display.report_progress`.
- Keep the bridge protocol in sync with [esp32-ble-bridge](https://github.com/keschyfoo/esp32-ble-bridge/blob/main/docs/protocol.md).
