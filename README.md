# pixel-webui

A web UI in Docker for iDotMatrix pixel displays. It does not talk Bluetooth itself: it drives the display
through the ESP32 bridge [esp32-ble-bridge](../esp32-ble-bridge).

```
Browser ──HTTP──> pixel-webui (Docker) ──WebSocket/WiFi──> ESP32 ──BLE──> display
```

The display protocol comes from [idotmatrix-api-client](https://github.com/markusressel/idotmatrix-api-client).
This app only plugs its own `Transport` into it ([app/esp_transport.py](app/esp_transport.py)).

## Features

- **Library**: GIFs and pictures from a mounted folder, plus uploads by drag & drop. One click shows a file on
  the display, scaled to fit, fill or stretch, with an optional color reduction for pixel art.
- **Transfer progress**: while a GIF or picture is being sent, a panel shows the phase (connect, prepare,
  transfer), the percentage, bytes and packets, the time left and a cancel button. The tile and the browser tab
  title show the progress as well.
- **Clock**: 8 styles, color, date, 12/24 h. The time is set automatically when the display is connected.
- **Text**: scrolling text with 9 animations, color modes and speed.
- **Color & effects**: solid color, 7 effects with 2–7 colors.
- **Display**: on/off, brightness, and a "now showing" preview.
- Dark and light theme (follows the system), usable on phones.

## Getting started

```bash
cp .env.example .env      # set ESP_HOST, and PUID/PGID on Linux (`id -u`, `id -g`)
docker compose up -d --build
```

Open `http://<host>:8080`. If `ESP_HOST` is empty, the UI opens the settings, where the address of the bridge
can be entered.

### Folders

| Host (default) | Container | Content |
|----------------|-----------|---------|
| `./media` | `/media` | GIFs and pictures. Files you copy here show up in the library; uploads land here too. |
| `./data`  | `/data`  | Settings saved in the UI (`config.json`) and the last shown item (`state.json`). |

The container runs as `PUID:PGID` so that files in these folders stay owned by you.

### Configuration

Environment variables (in `.env`). Values saved in the UI take precedence over `ESP_*`, `DISPLAY_ADDRESS` and
`SCREEN_SIZE`.

| Variable | Default | Meaning |
|----------|---------|---------|
| `ESP_HOST` | – | IP or hostname of the ESP32 bridge |
| `ESP_PORT` | `81` | WebSocket port of the bridge |
| `DISPLAY_ADDRESS` | – | Bluetooth address of the display; empty picks the `IDM-*` display with the strongest signal |
| `SCREEN_SIZE` | `64` | 16, 32 or 64 |
| `PORT` | `8080` | Port of the web UI on the host |
| `MEDIA_PATH` | `./media` | Host folder for GIFs and pictures |
| `DATA_PATH` | `./data` | Host folder for settings |
| `PUID` / `PGID` | `1000` | User and group the container runs as |
| `TZ` | `Europe/Berlin` | Time zone of the clock |
| `MAX_UPLOAD_MB` | `20` | Largest file accepted by the upload |

## Transfer speed

Through the bridge, about 7–8 KB/s reach the display: a small 64×64 GIF takes a few seconds, a 220 KB GIF about
30 s. Most of the time goes to the display itself, which answers every 512-byte write with an acknowledgement.

## API

The UI uses a small REST API; the interactive docs are at `/docs`.

```bash
curl -X POST localhost:8080/api/clock -H 'Content-Type: application/json' -d '{"style":3,"color":"#00c8ff"}'
curl -X POST localhost:8080/api/text  -H 'Content-Type: application/json' -d '{"text":"Hello"}'
curl -F file=@cat.gif localhost:8080/api/media
curl -X POST localhost:8080/api/media/cat.gif/show -H 'Content-Type: application/json' -d '{"resize":"fit"}'
curl localhost:8080/api/status
```

## Development

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
DATA_DIR=./data MEDIA_DIR=./media ESP_HOST=192.168.1.50 .venv/bin/uvicorn app.main:app --reload --port 8080
```

The UI is plain HTML, CSS and JavaScript in [app/static](app/static), without a build step.

## License

GPL-3.0, like the idotmatrix-api-client library it uses (see [LICENSE](LICENSE)).
