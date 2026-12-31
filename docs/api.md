# REST API

Base URL `http://<host>:8080`. Interactive OpenAPI docs: `/docs`. All bodies are JSON unless noted. Colors are
`#rrggbb`.

Every display action connects first if needed (about 5.5 s the first time), and actions run one at a time: a
second request waits until the first one is done.

## Errors

| Status | Meaning |
|--------|---------|
| 404 | Media file not found |
| 409 | The job was cancelled (`POST /api/cancel`) |
| 413 | Upload too large (`MAX_UPLOAD_MB`) |
| 415 | Upload type not supported |
| 422 | Invalid request body |
| 502 | The bridge or the display failed; `detail` says why |

Error body: `{"detail": "Clock: bridge ws://192.168.1.50:81 not reachable: ..."}`.

## Status

### `GET /api/status`

```json
{
  "config": {"esp_host": "192.168.1.50", "esp_port": 81, "display_address": "", "screen_size": 64},
  "bridge": {"reachable": true, "fw": "0.8.0", "host": "pixelbridge-1c08", "ip": "192.168.1.50",
             "wifi_rssi": -38, "uptime_s": 1234, "error": null},
  "display": {"connected": true, "name": "IDM-5A31D4", "address": "c8:2e:47:5a:31:d4", "mtu": 517,
              "interval_ms": 15},
  "job": {"label": "GIF", "media": "cat.gif", "phase": "transferring", "done": 12, "total": 54,
          "size_bytes": 220566, "estimated_seconds": 29.7, "started_at": 1797161669.1,
          "transfer_started_at": 1797161670.4},
  "now_showing": {"kind": "gif", "title": "cat.gif", "media": "cat.gif", "since": 1797161600.0},
  "last_error": null,
  "server_time": 1797161675.2
}
```

- `job` is `null` when idle. `phase`: `connecting`, `preparing` (converting), `transferring`.
  `done`/`total` count 4 KB packets.
- `now_showing.kind`: `clock`, `text`, `color`, `effect`, `gif`, `image`.
- `server_time` lets clients compute elapsed times without clock skew.

### `GET /api/options`

Names of the clock styles, text modes, text color modes, effect styles and resize modes, in index order. The
indexes are what the other endpoints expect.

## Connection

| Endpoint | Body | Effect |
|----------|------|--------|
| `POST /api/config` | `{"esp_host","esp_port","display_address","screen_size"}` | Saves the settings, disconnects; returns the status |
| `POST /api/connect` | – | Connects to the display |
| `POST /api/disconnect` | – | Cancels a running job and disconnects |
| `POST /api/cancel` | – | Cancels the running job: `{"cancelled": true}` |

## Display

| Endpoint | Body |
|----------|------|
| `POST /api/power` | `{"on": true}` |
| `POST /api/brightness` | `{"percent": 5..100}` |
| `POST /api/sync-time` | – (sets the display clock to the container time) |
| `POST /api/clock` | `{"style": 0..7, "color": "#00c8ff", "show_date": true, "hour24": true}` |
| `POST /api/text` | `{"text": "…", "mode": 0..8, "speed": 5..100, "color_mode": 0..5, "color": "#ffffff", "bg_color": null, "font_size": 8..32}` |
| `POST /api/color` | `{"color": "#ff0000"}` |
| `POST /api/effect` | `{"style": 0..6, "colors": ["#ff0000", "#00ff00"]}` (2–7 colors) |

Text `color` only applies with `color_mode` 1 (RGB).

## Media

| Endpoint | Effect |
|----------|--------|
| `GET /api/media` | `[{"name","type":"gif"/"image","size","modified"}]`, newest first |
| `POST /api/media` | multipart field `file`; returns `{"name"}` |
| `GET /media/{name}` | The file itself |
| `DELETE /api/media/{name}` | Deletes the file |
| `POST /api/media/{name}/show` | `{"resize": "fit"/"fill"/"stretch", "pixel_art": false}`; returns when the display has it |

`pixel_art` reduces the colors of pictures (GIFs are always palettized).

## Online gallery

| Endpoint | Effect |
|----------|--------|
| `GET /api/gallery` | `{"enabled", "url", "images": [{"id","title","tags","author","format":"gif"/"png"}]}`; the list is cached for an hour |
| `GET /api/gallery/{id}/file` | The picture, passed through by the server |
| `POST /api/gallery/{id}/import` | Copies the picture into the media folder; returns `{"name", "created"}`. `created` is false if the same picture is already there |

Importing does not show the picture; call `POST /api/media/{name}/show` with the returned name. Errors of the gallery
return 502, an unknown id 404.

## Examples

```bash
curl -F file=@cat.gif localhost:8080/api/media
curl -X POST localhost:8080/api/media/cat.gif/show -H 'Content-Type: application/json' -d '{"resize":"fill"}'
curl -X POST localhost:8080/api/text -H 'Content-Type: application/json' \
     -d '{"text":"Hello","mode":1,"color_mode":1,"color":"#ffaa00","speed":80}'
curl -s localhost:8080/api/status | jq .job
```
