#!/usr/bin/env python3
"""Copy a colour selected with niri's native picker to the clipboard."""

import json
import math
import subprocess


def main() -> None:
    result = subprocess.run(["niri", "msg", "--json", "pick-color"], capture_output=True, text=True, check=True)
    colour = json.loads(result.stdout)
    if colour is None:  # User cancelled; keep the clipboard intact.
        return
    rgb = colour["rgb"]
    if len(rgb) != 3 or any(not isinstance(v, (int, float)) or not math.isfinite(v) for v in rgb):
        raise ValueError("Invalid RGB response from niri")
    value = "#" + "".join(f"{math.floor(max(0, min(1, v)) * 255 + 0.5):02x}" for v in rgb)
    subprocess.run(["wl-copy", "--type", "text/plain", value], check=True)
    print(value)


if __name__ == "__main__":
    main()
