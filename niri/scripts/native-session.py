#!/usr/bin/env python3
"""Validate the user's niri config (or package fallback), then start niri-session."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from theme import atomic_write


def prepare(managed: Path, config: Path, state: Path) -> Path:
    env = dict(os.environ, CAELESTIA_NIRI_DIR=str(managed))
    subprocess.run([sys.executable, str(managed / "scripts/setup.py")], env=env, check=True)
    personal = config / "niri/config.kdl"
    if personal.exists() or personal.is_symlink():
        # Let niri resolve every personal include normally. An invalid existing
        # config must fail visibly instead of silently selecting other settings.
        subprocess.run(["niri", "validate", "-c", str(personal)], check=True)
        return personal
    lines = []
    for line in (managed / "config.kdl").read_text().splitlines():
        match = re.fullmatch(r'include( optional=true)? "([^"]+)"', line)
        if match:
            relative = Path(match[2])
            if relative.parts[:2] == ("..", "caelestia"):
                target = config / "caelestia" / relative.name
            else:
                target = managed / relative
                # Keyboard settings edited by niri-settings/the user must also
                # be read on the first login, not only after load-config-file.
                if relative == Path("input.kdl") and (config / "niri/input.kdl").is_file():
                    target = config / "niri/input.kdl"
            line = f'include{match[1] or ""} {json.dumps(str(target), ensure_ascii=False)}'
        lines.append(line)
    output = state / "caelestia/niri/config.kdl"
    atomic_write(output, "// Package profile. Personal settings: caelestia/niri-user.kdl.\n" + "\n".join(lines) + "\n")
    subprocess.run(["niri", "validate", "-c", str(output)], check=True)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true", help="prepare and validate without starting a session")
    args = parser.parse_args()
    if not args.prepare and (os.environ.get("WAYLAND_DISPLAY") or os.environ.get("NIRI_SOCKET")):
        parser.error("start this session from a display manager or a TTY, not inside the current desktop")
    managed = Path(__file__).resolve().parents[1]
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    override = config / "quickshell/caelestia"
    if not args.prepare and override.exists() and override.resolve() != Path("/etc/xdg/quickshell/caelestia"):
        parser.error(f"{override} shadows the packaged shell; move that override before selecting the package session")
    output = prepare(managed, config, state)
    print(output, flush=True)
    if args.prepare:
        return
    env = dict(os.environ, NIRI_CONFIG=str(output), CAELESTIA_NIRI_DIR=str(managed))
    # Use installed modules rather than a developer build exported by a login shell.
    env["QML_IMPORT_PATH"] = "/usr/lib/qt6/qml"
    env.pop("QML2_IMPORT_PATH", None)
    os.execvpe("niri-session", ["niri-session"], env)


if __name__ == "__main__":
    main()
