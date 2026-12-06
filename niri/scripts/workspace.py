#!/usr/bin/env python3
"""Open the system monitor only if its named workspace has no windows."""

import argparse
import json
import subprocess


def query(subject: str) -> list:
    return json.loads(subprocess.check_output(["niri", "msg", "--json", subject], text=True))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", choices=["sysmon"])
    name = parser.parse_args().workspace
    workspace = next((ws for ws in query("workspaces") if ws.get("name") == name), None)
    if workspace is None:
        raise RuntimeError(f"Named workspace {name!r} is not configured")
    occupied = any(window.get("workspace_id") == workspace["id"] for window in query("windows"))
    subprocess.run(["niri", "msg", "action", "focus-workspace", name], check=True)
    if not occupied:
        subprocess.Popen(["foot", "--app-id=btop", "btop"], start_new_session=True)


if __name__ == "__main__":
    main()
