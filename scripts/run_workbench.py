#!/usr/bin/env python3
"""Run the native candidate from a source checkout with no editable install."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/workbench"))
from isimpa_workbench.__main__ import main

raise SystemExit(main())
