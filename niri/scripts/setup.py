#!/usr/bin/env python3
"""Prepare user overrides and merge the niri hook into CLI configuration."""

import json
import os
from pathlib import Path
import shlex

from theme import atomic_write, update


def main() -> None:
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "caelestia"
    path = config / "cli.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    if not isinstance(data, dict):
        raise ValueError("cli.json must contain an object")
    theme = data.setdefault("theme", {})
    if not isinstance(theme, dict):
        raise ValueError("cli.json: theme must be an object")
    old_hook = theme.get("postHook", "")
    if not isinstance(old_hook, str):
        raise ValueError("cli.json: theme.postHook must be a string")

    # Compatibility switch in the existing CLI, not a compositor config.
    theme["enableHypr"] = False
    default_hook = 'python3 "${XDG_CONFIG_HOME:-$HOME/.config}/niri/scripts/theme.py"'
    managed = os.environ.get("CAELESTIA_NIRI_DIR")
    hook = f"python3 {shlex.quote(str(Path(managed) / 'scripts/theme.py'))}" if managed else default_hook
    if managed and default_hook in old_hook:
        old_hook = old_hook.replace(default_hook, hook)
        theme["postHook"] = old_hook
    if hook not in old_hook:
        theme["postHook"] = f"(\n{old_hook}\n)\n{hook}" if old_hook.strip() else hook

    # Validate/render before writing cli.json; malformed schemes fail visibly.
    update()
    atomic_write(path, json.dumps(data, indent=2) + "\n")
    user = config / "niri-user.kdl"
    try:
        with user.open("x") as handle:
            handle.write("// Personal niri overrides. This file is never replaced by updates.\n")
    except FileExistsError:
        pass


if __name__ == "__main__":
    main()
