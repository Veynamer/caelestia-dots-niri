#!/bin/sh
# Run once from niri, after its display and IPC socket exist.
set -eu

export XDG_CURRENT_DESKTOP=niri XDG_SESSION_DESKTOP=niri XDG_SESSION_TYPE=wayland
export QT_QPA_PLATFORMTHEME="${QT_QPA_PLATFORMTHEME:-qtengine}"
export QT_WAYLAND_DISABLE_WINDOWDECORATION=1
managed_dir=${CAELESTIA_NIRI_DIR:-${XDG_CONFIG_HOME:-$HOME/.config}/niri}
# The shell and its child CLI processes share the same matugen provider.
export PATH="$managed_dir/scripts/bin:$PATH"
unset GDK_BACKEND QT_AUTO_SCREEN_SCALE_FACTOR

if [ -z "${NIRI_SOCKET:-}" ] || [ -z "${WAYLAND_DISPLAY:-}" ]; then
    printf 'Caelestia: session.sh must run inside niri.\n' >&2
    exit 1
fi

# Import only known desktop variables, never the complete interactive environment.
set -- XDG_CURRENT_DESKTOP XDG_SESSION_DESKTOP XDG_SESSION_TYPE WAYLAND_DISPLAY NIRI_SOCKET
for name in DISPLAY QT_QPA_PLATFORMTHEME QT_WAYLAND_DISABLE_WINDOWDECORATION QT_QPA_PLATFORM SDL_VIDEODRIVER ELECTRON_OZONE_PLATFORM_HINT _JAVA_AWT_WM_NONREPARENTING XCURSOR_THEME XCURSOR_SIZE XDG_CONFIG_HOME XDG_DATA_HOME XDG_STATE_HOME XDG_CACHE_HOME CAELESTIA_NIRI_DIR; do
    if printenv "$name" >/dev/null; then
        set -- "$@" "$name"
    fi
done
systemctl --user unset-environment GDK_BACKEND QT_AUTO_SCREEN_SCALE_FACTOR
dbus-update-activation-environment --systemd "$@"

start_service() {
    unit=$1
    shift
    if ! command -v "$1" >/dev/null 2>&1; then
        return
    fi
    if systemctl --user is-active --quiet "$unit.service"; then
        return
    fi
    systemd-run --user --quiet --collect --unit="$unit" \
        --property=PartOf=graphical-session.target "$@" || \
        printf 'Caelestia: unable to start %s\n' "$unit" >&2
}

start_service caelestia-clipboard-text wl-paste --type text --watch cliphist store
start_service caelestia-clipboard-image wl-paste --type image --watch cliphist store

# --start reuses the keyring daemon when the session already started it.
if command -v gnome-keyring-daemon >/dev/null 2>&1; then
    gnome-keyring-daemon --start --components=secrets >/dev/null
fi
if ! pgrep -u "$(id -u)" -f '(^|/)polkit-gnome-authentication-agent-1([[:space:]]|$)' >/dev/null; then
    start_service caelestia-polkit /usr/lib/polkit-gnome/polkit-gnome-authentication-agent-1
fi
start_service caelestia-mpris-proxy mpris-proxy

# Optional night-light packages; do not install or enable them behind the user's back.
start_service caelestia-geoclue /usr/lib/geoclue-2.0/demos/agent
start_service caelestia-night-light gammastep

exec caelestia shell -d
