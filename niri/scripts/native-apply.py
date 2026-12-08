#!/usr/bin/env python3
"""Apply packaged dotfiles for the stock niri session, preserving personal KDL."""

import argparse
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from caelestia.utils.dots.manifest import Manifest


def copy_file(source: Path, destination: Path, overwrite: bool, backups: Path) -> str:
    exists = destination.exists() or destination.is_symlink()
    if destination.is_file() and source.read_bytes() == destination.read_bytes():
        return "unchanged"
    if exists:
        if not overwrite:
            return "kept"
        if destination.is_dir():
            raise ValueError(f"Refusing to replace a directory with a file: {destination}")
        backup = backups / (hashlib.sha256(str(destination).encode()).hexdigest()[:16] + "-" + destination.name)
        backup.parent.mkdir(parents=True, exist_ok=True)
        if destination.is_symlink():
            backup.symlink_to(os.readlink(destination))
        else:
            shutil.copy2(destination, backup)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=destination.parent, prefix=".caelestia-")
    os.close(fd)
    try:
        shutil.copy2(source, temporary)
        os.replace(temporary, destination)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return "written"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--components", help="comma-separated components; default: enabled manifest components")
    parser.add_argument("--overwrite", action="store_true", help="back up and replace changed templates/scripts; existing niri KDL is always kept")
    parser.add_argument("--init-theme", action="store_true", help="initialise the default palette only if no scheme exists")
    args = parser.parse_args()
    if os.geteuid() == 0:
        parser.error("run as the desktop user, without sudo")
    dots = Path(__file__).resolve().parents[2]
    manifest = Manifest.parse((dots / "manifest.toml").read_text())
    selected = args.components.split(",") if args.components is not None else None
    if selected is None:
        manifest.resolve_components()
    else:
        selected = [name.strip() for name in selected if name.strip()]
        manifest.resolve_components(enable=selected, disable=[name for name in manifest.components if name not in selected])
    state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    backups = state / "caelestia/config-backups" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    counts = {"written": 0, "kept": 0, "unchanged": 0}
    for name in manifest.enabled_components:
        for entry in manifest.components[name].entries:
            source = dots / entry.expanded_src()
            destinations = entry.expanded_dests()
            if not destinations:
                print(f"No matching application profile: {entry.dest}")
            for destination in destinations:
                files = [(p, destination / p.relative_to(source)) for p in source.rglob("*") if p.is_file()] if source.is_dir() else [(source, destination)]
                for src, dest in files:
                    # The stock session reads ~/.config/niri directly. Install
                    # missing defaults, but never replace personal compositor
                    # settings (including keyboard/output includes) on reapply.
                    personal_kdl = name == "niri" and src.suffix == ".kdl"
                    result = copy_file(src, dest, args.overwrite and not personal_kdl, backups)
                    counts[result] += 1
                    if result == "kept":
                        print(f"Kept existing file: {dest}")
    subprocess.run([sys.executable, str(dots / "niri/scripts/setup.py")],
                   env=dict(os.environ, CAELESTIA_NIRI_DIR=str(dots / "niri")), check=True)
    if "niri" in manifest.enabled_components:
        config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        subprocess.run(["niri", "validate", "-c", str(config / "niri/config.kdl")], check=True)
    if args.init_theme and not (state / "caelestia/scheme.json").exists():
        subprocess.run(["caelestia", "scheme", "set", "-n", "caelestia"], check=True)
    print(f"Configs: {counts}")
    if backups.exists():
        print(f"Previous versions: {backups}")


if __name__ == "__main__":
    main()
