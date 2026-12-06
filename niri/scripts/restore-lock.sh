#!/bin/sh
set -eu

caelestia shell -d
# IPC can appear after the command returns; do not silently lose the lock request.
attempt=0
while [ "$attempt" -lt 50 ]; do
    if qs -c caelestia ipc call lock lock >/dev/null 2>&1; then
        exit 0
    fi
    attempt=$((attempt + 1))
    sleep 0.1
done
printf 'Caelestia: lock IPC did not become available.\n' >&2
exit 1
