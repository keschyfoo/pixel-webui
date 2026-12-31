# Architecture

```mermaid
flowchart LR
    B[Browser<br/>app/static] -- "REST + polling" --> A[FastAPI<br/>app/main.py]
    A --> S[DisplayService<br/>app/display.py]
    S --> L[idotmatrix-api-client<br/>IDotMatrixClient]
    L --> T[EspTransport<br/>app/esp_transport.py]
    T -- "WebSocket :81" --> E[ESP32 bridge]
    E -- BLE --> D[Display]
    A <--> M[(/media)]
    S <--> C[(/data)]
```

## Modules

| File | Role |
|------|------|
| [app/main.py](../app/main.py) | FastAPI app: REST endpoints, media library, static UI, request validation (pydantic) |
| [app/display.py](../app/display.py) | `DisplayService`: one connection, one job at a time, progress, cancel, config and state persistence |
| [app/esp_transport.py](../app/esp_transport.py) | `EspTransport`: the library's `Transport` interface over the bridge WebSocket |
| [app/gallery.py](../app/gallery.py) | `Gallery`: client for the Pixel Frames API, caches the list (1 h) and up to 200 pictures in memory |
| [app/static/](../app/static) | UI: `index.html`, `app.css`, `app.js`, no build step |

## The display protocol is not ours

All iDotMatrix commands (clock, text, GIF upload, …) come from
[idotmatrix-api-client](https://github.com/markusressel/idotmatrix-api-client). Its `IDotMatrixClient` accepts a
`transport_factory`; we pass one that creates an `EspTransport`. The address given to the client is the placeholder
`"auto"`: the bridge chooses the display.

The library is GPL-3.0, so this project is GPL-3.0 as well.

## EspTransport

Implements `idotmatrix.transport.Transport`:

| Method | Bridge message |
|--------|----------------|
| `connect()` | open WebSocket, read `hello`, send `connect`, wait for `connected` (30 s) |
| `disconnect()` | `flush()`, send `disconnect`, close the socket |
| `write(data, response)` | binary frame `[0x01/0x02][seq][data]`, pipelined |
| `read()` / `read_device_name()` | `read` with `what=data/name` |
| `start_notify(cb)` | `subscribe`; binary `0x80` frames are passed to `cb` |
| `max_write_without_response_size()` | MTU − 3 from the `connected` reply |

A background task (`_read_loop`) dispatches incoming frames: acks resolve the future of their sequence number,
`read` replies resolve by `id`, other events resolve the pending control operation (`_control`, one at a time).
When the socket closes, every pending future fails and the library's disconnect callback runs.

### Pipelining

`write()` does not wait for its ack. Up to `WRITE_WINDOW = 16` writes are in flight; only when the window is full
does it wait for the oldest. `flush()` waits for all of them and runs before reads, subscriptions and disconnects.
A failed write raises `BridgeError` on the next `write()` or `flush()`.

### Lost display link

The link to the display can die in three ways, and all of them end in `_link_lost()`, which marks the transport as
disconnected and runs the library's disconnect callback:

| Sign | Where it is noticed |
|------|---------------------|
| The bridge sends `{"ev":"disconnected"}` | `_handle_text()` |
| An `ack` with `"ok": false` (the bridge gave up on a write) | `_handle_text()`, as soon as it arrives, not when the pipelined write is awaited |
| The WebSocket closes | `_read_loop()` |

A failed ack counts as a lost link even without a `disconnected` event: on a weak signal the bridge can lose the
link without reporting it. Queued writes behind a failed one are dropped, so the next action starts clean.

`DisplayService` builds on this. When the link is lost while an action runs, it cancels the action (the library
first finishes the packet in flight, which can take up to 5 s). When an action fails for another reason, it asks the
bridge (`check_link()`, a `status` op) whether the link is still up. Either way it connects again and runs the action
once more, so a dropout costs one retry instead of a failed click.

Why: the ESP32 must keep WiFi power saving on while Bluetooth runs, so each WiFi round trip costs 15–100 ms.
Waiting for every ack made a 220 KB GIF take 50 s; pipelining brought it to about 30 s. The library still waits
for the display's own acknowledgement after every 4 KB packet, so at most one packet is in flight.

## DisplayService

- **One client, kept open.** `_ensure_connected()` creates the `IDotMatrixClient` on first use, connects, and sets
  the display's clock to the container time (`TZ`).
- **One job at a time.** `run(label, action, showing, media)` takes an `asyncio.Lock`, records a `Job`, runs the
  action as a task (so it can be cancelled) and stores `now_showing` on success.
- **Progress.** Media transfers first convert the file (`convert_gif_file` / `convert_image_file`, in a thread),
  call `start_transfer(size, estimate)`, then upload with `progress=report_progress`. The job moves through
  `connecting → preparing → transferring`, with `done/total` packets.
- **Cancel.** `cancel()` cancels the task. The library finishes the 4 KB packet in flight, so the display is left
  in a clean state. The request then fails with HTTP 409.
- **Persistence.** `ConfigStore` keeps settings in `/data/config.json` (environment variables are only defaults).
  `now_showing` is stored in `/data/state.json`.
- **Bridge status.** While no display is connected, `bridge_status()` opens a short WebSocket to read `hello`,
  cached for 5 s.

## Frontend

See [frontend.md](frontend.md).

## Media library

Files live in `MEDIA_DIR` (`/media`, a bind mount). The library is the directory listing: files copied in from the
host appear after the next refresh (the UI reloads it every 15 s). Uploads keep the original name (made safe) and
add `-2`, `-3`, … on collisions. `media_path()` rejects anything outside the folder or with another extension.
