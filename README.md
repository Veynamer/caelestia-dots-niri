# Caelestia dotfiles for niri

Application themes and a niri session configuration for the niri-capable
Caelestia Shell. Requires **niri 26.04 or newer**, a systemd user session and
an adapted Caelestia Shell build.

The compositor configuration is KDL. This repository contains no Hyprland
configuration or compatibility session. Application themes remain independent
of the compositor.

## Installation

### Native Arch packages

The separate [caelestia-niri-meta](https://github.com/Veynamer/caelestia-niri-meta/blob/main/README.md) repository
builds `caelestia-shell-niri`, `caelestia-configs-niri` and the `caelestia-niri`
metapackage. The configs package owns the niri defaults and application templates
under `/usr/share/caelestia-niri`, portal routing, and the Firefox native host.

After installing those packages with pacman, run as the desktop user:

```sh
caelestia-niri-apply --overwrite --init-theme
```

This backs up replaced application templates and scripts. Existing niri KDL
files (including `config.kdl`, keyboard and output settings) are always kept,
even with `--overwrite`; missing defaults are installed into `~/.config/niri`.
Omit `--overwrite` to keep existing templates/scripts too.

Select the standard **Niri** entry at login, or run `niri-session` from a TTY.
The package supplies no separate login entry or compositor launcher. Niri reads
its normal `$XDG_CONFIG_HOME/niri/config.kdl`; no alternate state-directory
profile or `NIRI_CONFIG` override is generated.

Caelestia starts from a single `spawn-sh-at-startup` entry in niri's config.
For an existing personal config, add this entry if it does not already start
Caelestia:

```kdl
spawn-sh-at-startup "exec sh \"${XDG_CONFIG_HOME:-$HOME/.config}/niri/scripts/session.sh\""
```

The apply helper validates the niri config without starting/reloading the
compositor. It prepares theme hooks at apply time; nothing wraps `niri-session`.
Personal configs are not automatically extended with startup/theme/bind includes;
use [niri/config.kdl](niri/config.kdl) as a reference. When upgrading from the old
packages, select **Niri** instead of **Caelestia (niri)**; pacman removes the old
package-owned login entry and launcher on upgrade.
For a native installation, use pacman for updates rather than CLI install/update.
See the meta repository README for locked source versions, local builds, and
the full installation procedure.

### Manual or CLI deployment

Install the adapted shell separately. The manifest deliberately does not install
the upstream `caelestia-shell` package over an existing niri build.

On Arch Linux, install the session dependencies:

```sh
sudo pacman -S --needed niri xwayland-satellite xdg-desktop-portal \
    xdg-desktop-portal-gnome xdg-desktop-portal-gtk python matugen \
    ttf-jetbrains-mono-nerd gnome-keyring polkit-gnome wl-clipboard cliphist fuzzel
```

Install `caelestia-cli` using your AUR helper. See [manifest.toml](manifest.toml)
for the application components and remaining packages. Defaults use foot,
Firefox, Thunar and pwvucontrol. The editor bind uses `codium`: enable the
optional `vscodium` component or override the bind.

To deploy the session files from **this checkout**, run these commands from the
repository root. They replace the managed files under `niri/`; keep personal
settings in `caelestia/niri-user.kdl`.

```sh
config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
mkdir -p "$config_home/niri" "$config_home/xdg-desktop-portal"
cp -r niri/. "$config_home/niri/"
cp xdg-desktop-portal/niri-portals.conf "$config_home/xdg-desktop-portal/"
python3 "$config_home/niri/scripts/setup.py"
niri validate -c "$config_home/niri/config.kdl"
```

Copy other enabled components to the destinations in the manifest. The CLI
installer can use the manifest too, but **its dotfiles source must be your niri
fork**. Set `dots.url` and `dots.branch` in `caelestia/cli.json` before using
`caelestia install` or `caelestia update`. An upstream update will not install
this uncommitted local checkout.

Select **Niri** in the display manager, or run `niri-session` from a TTY.
Do not start another compositor inside the current desktop to switch sessions.
Caelestia starts through `niri/scripts/session.sh` after niri creates its display
and IPC socket. Install/update hooks do not restart the current shell.

The optional `uwsm` component provides `uwsm/env` and `uwsm/env-niri`. Use one
session manager; the normal Niri desktop entry works without UWSM.

## Configuration

| Managed file | Settings |
| --- | --- |
| `niri/config.kdl` | Includes, startup and screenshot path |
| `niri/environment.kdl` | Toolkit environment and cursor |
| `niri/input.kdl` | Keyboard, touchpad and gestures |
| `niri/layout.kdl` | Scrolling layout, gaps, borders, shadows and tabs |
| `niri/animations.kdl` | Native animations |
| `niri/workspaces.kdl` | Named workspaces |
| `niri/rules.kdl` | Floating dialogs and application placement |
| `niri/binds.kdl` | Hotkeys |
| `niri/theme.kdl` | Fallback colours |

Put personal settings in `$XDG_CONFIG_HOME/caelestia/niri-user.kdl` (normally
`~/.config/caelestia/niri-user.kdl`). It is included last and is never replaced
by setup. Settings and binds there override the defaults. For example:

```kdl
input {
    keyboard {
        xkb {
            layout "us,ru"
            options "grp:alt_shift_toggle"
        }
    }
}
output "eDP-1" {
    scale 1.0
}
binds {
    Super+C repeat=false { spawn "code"; }
}
```

Use `niri msg outputs` to find output names and `niri validate` after editing.
Niri reloads the main file and included files automatically.

### Colours and shell settings

`setup.py` merges a niri colour hook into `caelestia/cli.json`, preserving other
settings and any existing theme post-hook. It sets the existing CLI option
`theme.enableHypr` to `false` so unused compositor files are not generated.
Invalid JSON is reported instead of overwritten.

The hook writes `caelestia/niri-theme.kdl` after a Caelestia theme change. Setup
also generates it from `XDG_STATE_HOME/caelestia/scheme.json`, or uses the default
palette if no scheme exists. Personal overrides load afterwards. No background
watcher is needed.

Shell preferences, including shader quality, remain in `caelestia/shell.json`.
This file is not replaced. Wallpaper rendering remains at native quality in
the adapted shell.

### Session services and portals

Startup imports the display, niri socket and selected toolkit variables into
the activation environment. Clipboard watchers, the authentication agent and
Bluetooth media proxy use user services tied to `graphical-session.target`.
An existing keyring is reused. The shell starts with `caelestia shell -d`.

The portal configuration uses GNOME for screen sharing/screenshots and GTK for
file pickers, without requiring Nautilus. Do not set `GDK_BACKEND` globally.
Niri starts xwayland-satellite on demand: do not hard-code `DISPLAY` or start
another satellite.

The optional `night-light` component installs gammastep and geoclue. Their
startup is skipped when the programs are absent.

## Default keybinds

| Keys | Action |
| --- | --- |
| `Super+Space` | Launcher |
| `Super+O` / `Super+I` | niri overview / Nexus settings |
| `Super+N` / `Super+K` | Sidebar / toggle all shell panels |
| `Ctrl+Alt+Delete` / `Ctrl+Alt+C` | Power menu / clear notifications |
| `Super+L` | Lock |
| `Super+Alt+L` | Start shell if needed, retry lock request |
| `Super+Shift+L` | Suspend then hibernate |
| `Super+T/W/C/E` | Terminal / browser / editor / file manager |
| `Ctrl+Alt+V` | Audio settings |
| `Super+1…9,0` | Named workspace `1…10` |
| `Super+Alt+1…9,0` | Move window and follow |
| `Super+Shift+1…9,0` | Move window without following |
| `Super+Page_Up/Page_Down`, `Super+wheel`, `Ctrl+Super+Left/Right` | Previous/next workspace |
| `Super+Alt+Page_Up/Page_Down`, `Super+Alt+wheel`, `Ctrl+Super+Shift+Left/Right` | Move window to previous/next workspace |
| `Super+arrows` / `Super+Shift+arrows` | Focus / move column or window |
| `Ctrl+Super+Alt+arrows` | Move window to another monitor |
| `Alt+Tab` | Previously focused window |
| `Super+Comma` / `Super+U` | Toggle tabbed column / expel window |
| `Super+BracketLeft/BracketRight` | Consume/expel window left/right |
| `Super+Minus/Equal`, `Super+Alt+Left/Right` | Adjust width |
| `Super+Shift+Minus/Equal`, `Super+Alt+Up/Down` | Adjust height |
| `Super+Backslash` / `Ctrl+Super+Backslash` | Width preset / centre window |
| `Super+F` / `Super+Alt+F` | Fullscreen / maximise column |
| `Super+Alt+Space` / `Super+Q` | Toggle floating / close window |
| `Super+LMB/RMB drag` | Native interactive move/resize |
| `Super+Escape` | Toggle shortcut inhibition, even when inhibited |
| `Super+S` / `Super+Alt+S` | Focus / move to named `special` workspace |
| `Ctrl+Super+Shift+Up/Down` | Move to `special` / return window to `1` |
| `Ctrl+Shift+Escape` | Focus `sysmon`; launch btop there if empty |
| `Super+M/D/R` | Focus `music` / `communication` / `todo` |
| `Print` / `Alt+Print` | Screenshot focused monitor / window |
| `Super+Shift+S`, `Super+Shift+Alt+S` | Native screenshot selection UI |
| `Super+Shift+C` | Native colour picker; copy hex value |
| `Ctrl+Alt+R` / `Super+Alt+R` | Toggle portal recording / recording with sound |
| `Super+V` / `Super+Alt+V` | Clipboard / delete from history |
| `Ctrl+Shift+Alt+V` | Type latest clipboard entry; requires working ydotool daemon |
| `Super+Period` | Emoji picker |
| `Ctrl+Super+Space/Equal/Minus/BackSpace` | Play/pause / next / previous / stop |
| `Super+Shift+M` | Mute output |
| Brightness, volume and media keys | Device and shell media controls |
| `Ctrl+Super+Alt+R` / `Ctrl+Super+Shift+R` | Restart / stop shell |
| `Super+Shift+Slash` | Hotkey help |

### Behaviour differences

- Niri 26.04 does not provide bare modifier-release binds; use `Super+Space`.
- Workspaces are named workspaces, not hidden overlays. Focusing the current
  workspace returns to the previous one. Names `1…10` remain stable across
  reordering and are not per-monitor numeric indices.
- Music/chat/todo binds focus their workspace; they do not invoke the CLI's
  compositor-specific toggles or automatically launch applications.
- Window groups use native tabbed columns. Group locking, workspace groups,
  all-workspace pinning and compositor blur have no equivalent configured here.
  Picture-in-picture floats in the lower-right corner and is not pinned across
  workspaces. Caelestia handles its own shell effects and animations.
- Both region screenshot binds open niri's selection UI. Capture does not use
  the CLI's monitor queries or grim.
- Recording uses the ScreenCast portal, which prompts for an output or window.
  The old direct region-recording bind is omitted. Install the optional
  `recording` component if the CLI package does not already supply the recorder.
  Default: 30 FPS. Override `CAELESTIA_RECORD_FPS` (1–120) in the niri environment
  to change it. Files go to `CAELESTIA_RECORDINGS_DIR` or
  `$(xdg-user-dir VIDEOS)/Recordings`. Repeat either bind to stop only this
  recording with SIGINT and finish the video container. Capture/encoding
  performance and GPU support still need checking on the machine.

## Wallpaper palette with matugen

Selecting a wallpaper in the adapted shell generates a dynamic Material palette
using matugen, then applies it through Caelestia's usual `scheme.json` and theme
pipeline. The niri theme hook updates borders/tab accents; other enabled CLI
theme backends update application colours. Previews, dark/light mode and Material
variants use the same generator. Choosing a new wallpaper selects the dynamic
scheme; named schemes can still be selected separately.

Native package command:

```sh
caelestia-matugen wallpaper -f /path/to/wallpaper.jpg
caelestia-matugen scheme set -m dark
```

For a manual deployment, use
`python3 ~/.config/niri/scripts/matugen-cli.py wallpaper -f /path/to/wallpaper.jpg`.
The niri session also puts `niri/scripts/bin/caelestia` first on the shell's PATH.
An existing terminal session may still resolve `caelestia` to the upstream CLI;
use the explicit command above in that case.

The adapter uses its own `niri/scripts/matugen.toml` and JSON export, without
running user matugen templates or replacing `~/.config/matugen/config.toml`.
Palette caches live under `$XDG_CACHE_HOME/caelestia/schemes/matugen` and are
separate from upstream CLI caches. Only palette extraction uses a thumbnail;
the displayed wallpaper and its transitions keep their original quality.
Random selection skips the upstream Hyprland monitor-size filter.

## Nexus niri preferences

The shell's **Wallpaper & style → Niri preferences** page writes appearance
settings to `caelestia/niri-preferences.kdl`. This profile includes that file
before `niri-user.kdl`, preserving the priority of personal overrides. It is
optional until settings are applied. The separate JSON file stores edited keys
and the overview wallpaper/blur options; palette regeneration does not touch it.
Window borders/opacity/rounding, native blur and animation speed reload after
validation. Native blur requires OpenGL 3.0 or newer; the overview wallpaper's
optional shell blur is independent. The compositor root config and keyboard
configuration are retained.

## Reference

- [niri configuration](https://niri-wm.github.io/niri/Configuration:-Introduction.html)
- [Session integration](https://niri-wm.github.io/niri/Integrating-niri.html)
- [Desktop services and portals](https://niri-wm.github.io/niri/Important-Software.html)
- [Caelestia Shell upstream](https://github.com/caelestia-dots/shell)
- [Caelestia CLI upstream](https://github.com/caelestia-dots/cli)
