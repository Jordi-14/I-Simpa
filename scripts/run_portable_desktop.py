#!/usr/bin/env python3
"""Launch the accepted web interface in the Windows/Linux desktop host."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/workbench'))
from isimpa_workbench.portable_desktop import main
raise SystemExit(main())
