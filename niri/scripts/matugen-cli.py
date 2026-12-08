#!/usr/bin/env python3
"""Run Caelestia's CLI with matugen as its dynamic palette provider."""

import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys


TYPES = {"tonalspot": "tonal-spot", "fruitsalad": "fruit-salad"}


def generate(image=None, scheme=None):
    from caelestia.utils.paths import wallpaper_thumbnail_path, scheme_cache_dir, compute_hash, atomic_dump
    from caelestia.utils.scheme import get_scheme
    if scheme is None:
        scheme = get_scheme()
    image = Path(image or wallpaper_thumbnail_path).resolve(strict=True)
    variant = TYPES.get(scheme.variant, scheme.variant)
    allowed = {"tonal-spot", "fruit-salad", "content", "expressive", "fidelity", "monochrome", "neutral", "rainbow", "vibrant"}
    if variant not in allowed or scheme.mode not in {"light", "dark"}:
        raise ValueError("Unsupported matugen scheme mode or variant")
    version = subprocess.check_output(["matugen", "--version"], text=True).strip()
    cache = scheme_cache_dir / "matugen" / compute_hash(image) / version.replace(" ", "-") / f"{variant}-{scheme.flavour}-{scheme.mode}.json"
    try:
        return json.loads(cache.read_text())
    except (OSError, json.JSONDecodeError):
        pass
    try:
        os.nice(max(0, 10 - os.nice(0)))
    except OSError:
        pass
    result = subprocess.run(["matugen", "image", str(image), "--config", str(Path(__file__).with_name("matugen.toml")),
                             "--dry-run", "--source-color-index", "0", "--json", "hex",
                             "--mode", scheme.mode, "--type", "scheme-" + variant],
                            text=True, capture_output=True, check=True, timeout=60)
    data = json.loads(result.stdout)
    raw = data["colors"]
    # matugen >=4 uses role -> mode -> {color}; older JSON uses mode -> role.
    roles = raw[scheme.mode] if scheme.mode in raw else {key: value[scheme.mode] for key, value in raw.items()}
    def hex_value(value):
        if isinstance(value, dict):
            value = value.get("color", value.get("hex"))
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError(f"Invalid matugen colour: {value!r}")
        return value[1:].lower()
    mapped = {}
    for key, value in roles.items():
        words = key.split("_")
        mapped[words[0] + "".join(word.capitalize() for word in words[1:])] = hex_value(value)
    # Keep Caelestia's extended semantic/terminal roles, harmonised to matugen's seed.
    from caelestia.utils.material.generator import gen_scheme, hex_to_hct
    seed = mapped.get("sourceColor", mapped["primary"])
    colours = gen_scheme(scheme, hex_to_hct(seed))
    colours.update(mapped)
    for required in ["primary", "surface", "onSurface", "surfaceContainer", "outline"]:
        if required not in colours:
            raise ValueError(f"Missing matugen role: {required}")
    if any(not re.fullmatch(r"[0-9a-fA-F]{6}", value) for value in colours.values()):
        raise ValueError("Invalid extended palette")
    atomic_dump(cache, colours)
    return colours


def main():
    import caelestia.utils.material as material
    import caelestia.utils.wallpaper as wallpaper
    material.get_colours_for_image = generate
    wallpaper.get_colours_for_image = generate
    # The upstream random selector queries Hyprland to filter by monitor size.
    # Niri selection keeps the images in their original resolution.
    if len(sys.argv) > 1 and sys.argv[1] == "wallpaper" and any(arg in sys.argv[2:] for arg in ["-r", "--random"]):
        sys.argv.append("--no-filter")
    # Selecting a wallpaper opts into wallpaper-derived colours, including the first one.
    if len(sys.argv) > 1 and sys.argv[1] == "wallpaper" and any(arg in sys.argv[2:] for arg in ["-f", "--file", "-r", "--random", "-p", "--print"]):
        from caelestia.utils.scheme import get_scheme
        scheme = get_scheme()
        if not any(arg in sys.argv[2:] for arg in ["-p", "--print"]):
            scheme._name = "dynamic"
        if scheme.flavour not in {"default", "hard"}:
            scheme._flavour = "default"
    runpy.run_module("caelestia", run_name="__main__")


if __name__ == "__main__":
    main()
