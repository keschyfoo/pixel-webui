# pixel-webui

A web UI in Docker for iDotMatrix pixel displays. It drives the display through the ESP32 bridge
[esp32-ble-bridge](https://github.com/keschyfoo/esp32-ble-bridge), so the Docker host needs no Bluetooth.

![Library with the "now showing" preview](docs/images/library.webp)

![A 64×64 iDotMatrix display showing a GIF, the clock and an animation](docs/images/display-photos.jpg)

```
Browser ──HTTP──> pixel-webui (Docker) ──WebSocket/WiFi──> ESP32 ──BLE──> display
```

The display protocol comes from [idotmatrix-api-client](https://github.com/markusressel/idotmatrix-api-client).

## Features

- **Library** of GIFs and pictures from a mounted folder, plus drag & drop uploads. One click shows a file on the
  display (fit, fill or stretch; optional pixel-art color reduction). Comes with five [example GIFs](examples/).
- **Gallery**: browse, search and import the free 64×64 pictures and GIFs of
  [Pixel Frames](https://pixelart.foofoo.foo) with one click.
- **Transfer progress**: phase, percentage, bytes, packets, time left and Cancel while a GIF is sent. The library
  tile and the browser tab title show the progress too.
- **Clock** (8 styles, color, date, 12/24 h; the time is set automatically), **scrolling text** (9 animations,
  color modes, speed), **solid color** and **effects**.
- Power, brightness and a "now showing" preview.
- Dark and light theme, works on phones.
- REST API with OpenAPI docs at `/docs`.

## Screenshots

**Sending a GIF:** phase, progress, time left and Cancel.

![Transfer progress while a GIF is sent](docs/images/transfer.webp)

| Clock | Scrolling text |
|-------|----------------|
| ![Clock styles, colors and options](docs/images/clock.webp) | ![Text with animations, color modes and speed](docs/images/text.webp) |

| Color & effects | Phone, light theme |
|-----------------|--------------------|
| ![Solid colors and effects](docs/images/effects.webp) | <img src="docs/images/mobile-light.webp" alt="The UI on a phone in light theme" width="260"> |

## Quick start

You need an ESP32 running the bridge firmware. The easiest way is the
[web installer](https://keschyfoo.github.io/esp32-ble-bridge/) (Chrome or Edge, USB cable): it flashes the board,
sets up WiFi and shows the bridge IP address for `ESP_HOST`.

```bash
git clone https://github.com/keschyfoo/pixel-webui.git
cd pixel-webui
cp .env.example .env      # set ESP_HOST; on Linux also PUID/PGID (`id -u`, `id -g`)
docker compose up -d --build
```

Open `http://<host>:8080`. Without `ESP_HOST`, the UI opens the settings to enter the bridge address.

| Host folder | Container | Content |
|-------------|-----------|---------|
| `./media` | `/media` | GIFs and pictures. Copy files here; uploads land here too. |
| `./data` | `/data` | Settings saved in the UI and the last shown item |

All options are listed in [docs/deployment.md](docs/deployment.md).

## Speed

About 7–8 KB/s reach the display: a small 64×64 GIF takes a few seconds, a 220 KB GIF about 30 s.

## Documentation

| Document | Content |
|----------|---------|
| [docs/deployment.md](docs/deployment.md) | Compose, environment variables, folders and permissions, reverse proxy |
| [docs/api.md](docs/api.md) | REST API |
| [docs/architecture.md](docs/architecture.md) | Components, transport and pipelining, job handling |
| [docs/frontend.md](docs/frontend.md) | UI structure, polling, transfer sheet |
| [docs/development.md](docs/development.md) | Local run, testing against hardware, conventions |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Common problems and fixes |
| [AGENTS.md](AGENTS.md) | Instructions for coding agents |

## License

GPL-3.0, like the idotmatrix-api-client library it uses (see [LICENSE](LICENSE)).
