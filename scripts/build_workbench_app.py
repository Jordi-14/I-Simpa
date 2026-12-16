#!/usr/bin/env python3
"""Build a local macOS launcher; release dependency bundling is a separate gate."""
from __future__ import annotations

import argparse
from pathlib import Path
import plistlib
import shlex
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", type=Path, default=ROOT / "build/workbench-venv/bin/python")
    parser.add_argument("--output", type=Path, default=ROOT / "build/I-Simpa Workbench.app")
    args = parser.parse_args()
    interpreter = args.python.expanduser().absolute()
    if not interpreter.is_file():
        parser.error(f"Python environment is unavailable: {interpreter}")
    probe = subprocess.run([str(interpreter), "-c", "from PySide6.QtWidgets import QApplication"],
                           capture_output=True, text=True)
    if probe.returncode:
        parser.error("The selected Python environment requires PySide6-Essentials")
    output = args.output.expanduser().absolute()
    plist = output / "Contents/Info.plist"
    identifier = "org.isimpa.workbench.alpha"
    if output.exists():
        try:
            previous = plistlib.loads(plist.read_bytes())
        except (OSError, ValueError):
            parser.error("Output already exists and is not an I-Simpa workbench launcher")
        if previous.get("CFBundleIdentifier") != identifier:
            parser.error("Output belongs to a different application")
    executable = output / "Contents/MacOS/isimpa-workbench"
    resources = output / "Contents/Resources"
    executable.parent.mkdir(parents=True, exist_ok=True)
    resources.mkdir(parents=True, exist_ok=True)
    executable.write_text("#!/bin/sh\nexec " + shlex.quote(str(interpreter)) + " " +
                          shlex.quote(str(ROOT / "scripts/run_workbench.py")) + ' "$@"\n', encoding="utf-8")
    executable.chmod(0o755)
    shutil.copyfile(ROOT / "src/isimpa/resources/isimpa.icns", resources / "isimpa.icns")
    plist.write_bytes(plistlib.dumps({
        "CFBundleIdentifier": identifier, "CFBundleName": "I-Simpa Workbench",
        "CFBundleDisplayName": "I-Simpa Workbench — Internal Alpha",
        "CFBundleExecutable": executable.name, "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": "1.4.0", "CFBundleVersion": "1.4.0a0",
        "CFBundleIconFile": "isimpa.icns", "NSHighResolutionCapable": True,
    }))
    (resources / "DEVELOPMENT-LAUNCHER.txt").write_text(
        "Local integration alpha. Requires this source checkout and Python environment.\n"
        "Native dependencies are not bundled. This is not a release-candidate package.\n", encoding="utf-8")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
