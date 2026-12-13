# Deployment

## Requirements

- Docker with the Compose plugin
- An [esp32-ble-bridge](https://github.com/keschyfoo/esp32-ble-bridge) in the same network, within Bluetooth range of the display
- The container must reach the bridge on TCP port 81 (default bridge networking is fine)

## Docker Compose

```bash
cp .env.example .env
docker compose up -d --build
docker compose logs -f
```

Update after a `git pull`:

```bash
docker compose up -d --build
```

### `.env`

| Variable | Default | Meaning |
|----------|---------|---------|
| `ESP_HOST` | – | IP or hostname of the bridge |
| `ESP_PORT` | `81` | WebSocket port of the bridge |
| `DISPLAY_ADDRESS` | – | Bluetooth address of the display; empty picks the strongest `IDM-*` display |
| `SCREEN_SIZE` | `64` | 16, 32 or 64 |
| `PORT` | `8080` | Host port of the web UI |
| `MEDIA_PATH` | `./media` | Host folder with GIFs and pictures |
| `DATA_PATH` | `./data` | Host folder for settings and state |
| `PUID` / `PGID` | `1000` | User and group the container runs as |
| `TZ` | `Europe/Berlin` | Time zone for the display clock |
| `MAX_UPLOAD_MB` | `20` | Upload limit in MB |
| `LOG_LEVEL` | `INFO` | Python log level |
| `SEED_EXAMPLES` | `true` | On the first start, copy the [example GIFs](../examples/) into an empty media folder |

Settings saved in the UI (`/data/config.json`) take precedence over `ESP_*`, `DISPLAY_ADDRESS` and `SCREEN_SIZE`.
Delete that file to go back to the environment values.

### Folders and permissions

| Host | Container | Content |
|------|-----------|---------|
| `MEDIA_PATH` | `/media` | GIFs and pictures (`.gif .png .jpg .jpeg .bmp .webp`), flat, no subfolders |
| `DATA_PATH` | `/data` | `config.json`, `state.json` |

The container runs as `PUID:PGID`. On Linux set them to your user (`id -u`, `id -g`), otherwise uploads fail
with "permission denied" in a folder owned by someone else. Docker Desktop (macOS, Windows) maps permissions on
its own.

Media can be read-only (`- ./media:/media:ro`) if you do not want uploads and deletes from the UI.

## Without Compose

```bash
docker build -t pixel-webui .
docker run -d --name pixel-webui --restart unless-stopped -p 8080:8080 \
  -e ESP_HOST=192.168.1.50 -u "$(id -u):$(id -g)" \
  -v "$PWD/media:/media" -v "$PWD/data:/data" pixel-webui
```

## Reverse proxy

The UI uses plain HTTP requests and polling, no WebSockets towards the browser, so any reverse proxy works. Allow
long requests: showing a large GIF keeps its request open until the transfer is done (30 s or more), e.g. in nginx
`proxy_read_timeout 120s;`, and raise `client_max_body_size` to the upload limit.

There is no authentication. Do not expose the UI to the internet without one in front of it.

## Health check

The image has a `HEALTHCHECK` on `/api/options`. `docker compose ps` shows `healthy` once the server answers. It
does not check the bridge or the display; `GET /api/status` does.
