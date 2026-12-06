#!/bin/sh
# Portal capture on niri. Repeating either bind stops this recording only.
set -eu

case "${1:-}" in
    ""|--sound) ;;
    *) printf 'Usage: record.sh [--sound]\n' >&2; exit 2 ;;
esac

unit=caelestia-niri-record.service
if systemctl --user is-active --quiet "$unit"; then
    # SIGINT lets the recorder finish writing the container.
    exec systemctl --user stop "$unit"
fi
if ! command -v gpu-screen-recorder >/dev/null 2>&1; then
    printf 'Caelestia: install the optional recording component first.\n' >&2
    exit 1
fi

fps=${CAELESTIA_RECORD_FPS:-30}
case "$fps" in
    ''|*[!0-9]*) printf 'CAELESTIA_RECORD_FPS must be 1..120.\n' >&2; exit 2 ;;
esac
if [ "$fps" -lt 1 ] || [ "$fps" -gt 120 ]; then
    printf 'CAELESTIA_RECORD_FPS must be 1..120.\n' >&2
    exit 2
fi

videos=${XDG_VIDEOS_DIR:-}
if [ -z "$videos" ] && command -v xdg-user-dir >/dev/null 2>&1; then
    videos=$(xdg-user-dir VIDEOS)
fi
dest=${CAELESTIA_RECORDINGS_DIR:-${videos:-$HOME/Videos}/Recordings}
mkdir -p "$dest"
output=$dest/recording_$(date +%Y-%m-%d_%H-%M-%S_%N).mp4
sound=${1:-}
set -- gpu-screen-recorder -w portal -restore-portal-session no -f "$fps" -c mp4 -o "$output"
if [ "$sound" = --sound ]; then
    set -- "$@" -a default_output
fi
systemd-run --user --quiet --collect --service-type=exec --unit="$unit" \
    --property=PartOf=graphical-session.target --property=KillSignal=SIGINT \
    --property=TimeoutStopSec=30 "$@"
printf 'Recording service started; choose a source in the portal. Output: %s\n' "$output"
printf 'Repeat the shortcut to stop. Errors: journalctl --user -u %s\n' "$unit"
