#!/usr/bin/env python3
"""Serve the accepted web frontend and bounded native Python/SPPS adapter locally."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src/workbench'))
from isimpa_workbench.native_http import main
if __name__=='__main__':main(ROOT)
