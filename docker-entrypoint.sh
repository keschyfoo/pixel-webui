#!/bin/sh
# Started as root (the default): hand the mounted folders to PUID:PGID, then drop to that user.
# Docker creates missing bind-mount folders as root, and folders filled by hand on the host often belong to root
# too; without this the app could not save uploads or settings.
# Started with `user:` / `--user` instead: nothing to fix, just run.
set -e

if [ "$(id -u)" = "0" ]; then
  PUID="${PUID:-1000}"
  PGID="${PGID:-1000}"
  for dir in "$DATA_DIR" "$MEDIA_DIR"; do
    mkdir -p "$dir"
    if [ "$(stat -c %u:%g "$dir")" != "$PUID:$PGID" ]; then
      echo "entrypoint: giving $dir to $PUID:$PGID"
      chown -R "$PUID:$PGID" "$dir"
    fi
  done
  exec setpriv --reuid="$PUID" --regid="$PGID" --clear-groups -- "$@"
fi

exec "$@"
