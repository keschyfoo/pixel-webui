# Troubleshooting

## "Bridge offline" / "not reachable: Connection refused"

- Check the address in Settings, and `curl http://<bridge>/` from the Docker host.
- The bridge restarts when a serial monitor is opened on it; wait a few seconds.
- From the container: `docker exec pixel-webui python -c "import socket; socket.create_connection(('192.168.1.50', 81), 3)"`.

## "connect: no iDotMatrix display found"

The bridge did not see the display: it is off, out of range, or connected to something else (the iDotMatrix app,
Home Assistant, a second bridge). Close the other connection, or power-cycle the display.

## "connect: connection failed" or actions fail now and then

The Bluetooth signal between the bridge and the display is weak. The bridge's `/` status page and the bridge
scan show the RSSI; below about −80 dBm the link drops easily. Move the ESP32 closer to the display. After a
dropout the next action connects again on its own and retries once.

## The first action takes several seconds

Connecting includes a 5 s Bluetooth scan on the bridge. The connection stays open afterwards.

## A GIF transfer is slow

About 7–8 KB/s is normal: a 220 KB GIF takes about 30 s. Smaller GIFs (fewer frames, fewer colors) are much
faster. The time left is shown in the transfer sheet.

## A GIF finishes instantly but the display shows something else

The display caches GIFs and reports "finished" when it already has the data. If it shows the wrong thing, send
another item and then the GIF again.

## Uploads fail with "permission denied"

The app (`PUID:PGID`) cannot write to `MEDIA_PATH` or `DATA_PATH`; the error and the startup log name the folder.
Since 0.8.3 the container fixes the owner itself on start. It cannot when it runs with `user:` / `--user` (older
compose files had that line) or when the folder is mounted read-only. Remove the `user:` line and recreate the
container (`docker compose up -d --build`), or give the folder to the user yourself: `chown -R 1000:1000 media data`.

## Files copied into the media folder do not appear

- Only `.gif .png .jpg .jpeg .bmp .webp` in the top level of the folder are listed; hidden files are ignored.
- The library refreshes every 15 s, or on reload.

## The UI looks outdated after an update

Reload the page. UI files are revalidated on every load, so one reload is enough.

## The clock shows the wrong time

The display gets the container time on every connect. Set `TZ` in `.env`, recreate the container, then use
"Sync time".
