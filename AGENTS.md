# AGENTS.md: pixel-webui

Instructions for coding agents working on this repository.

## What this is

A FastAPI web UI, shipped as a Docker image, for iDotMatrix pixel displays. It controls the display through the
ESP32 bridge from the sibling project `esp32-ble-bridge` over a WebSocket. The iDotMatrix protocol itself comes from
the library `idotmatrix-api-client`; this app plugs a custom `Transport` into it.

```
Browser -> FastAPI (app/main.py) -> DisplayService (app/display.py) -> IDotMatrixClient
        -> EspTransport (app/esp_transport.py) -> ESP32 bridge -> BLE -> display
```

Read [docs/architecture.md](docs/architecture.md) first. API: [docs/api.md](docs/api.md), UI:
[docs/frontend.md](docs/frontend.md).

## Commands

```bash
# local development
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
DATA_DIR=./data MEDIA_DIR=./media ESP_HOST=<bridge-ip> .venv/bin/uvicorn app.main:app --reload --port 8080

# container
docker compose up -d --build
docker compose logs -f

# quick checks
.venv/bin/python -c "import app.main"          # import/syntax check (set DATA_DIR/MEDIA_DIR to local dirs)
node --check app/static/app.js                 # JS syntax check
docker compose config --quiet                  # compose file check
```

## Rules

- **English everywhere**: UI text, API error messages, comments, docs.
- **Every display action goes through `DisplayService.run()`.** It serializes commands, tracks the job, handles
  cancel and records `now_showing`. Never call the client outside of it.
- **Long media actions report progress:** convert first (`convert_gif_file` / `convert_image_file`), call
  `display.start_transfer(size, estimate)`, then upload with `progress=display.report_progress`.
- **Keep `EspTransport` pipelined.** `write()` must not wait for each ack (WiFi round trips through the ESP32 cost
  15–100 ms). Call `flush()` before anything that depends on earlier writes having landed.
- **Do not reimplement iDotMatrix commands.** Use or extend `idotmatrix-api-client`.
- **The bridge protocol is a contract** with `../esp32-ble-bridge` ([protocol](https://github.com/keschyfoo/esp32-ble-bridge/blob/main/docs/protocol.md)).
  Change both sides together.
- **Media files**: always resolve names through `media_path()` (path traversal and extension checks).
- **Frontend**: plain HTML/CSS/JS, no build step, no CDN or external requests. Escape user content with
  `escapeHtml()`. Keep the `[hidden]` CSS rule.
- **License**: GPL-3.0 because of the library. Do not add dependencies with incompatible licenses.

## Verifying a change

There are no automated tests. With a bridge and display available, follow the checklist in
[docs/development.md](docs/development.md#testing): connect, show each content type, send a large GIF and cancel
it, drop a file into `./media`. Note that the display caches GIFs: resending the same file finishes instantly.

Without hardware, at least run the quick checks above and load the UI (`/`, `/api/status`, `/docs`).

## Files you should not commit

`.env`, `data/`, `media/` (all in `.gitignore`). No IPs, credentials or tokens in code or docs; use placeholders
such as `192.168.1.50`.
