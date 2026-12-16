#!/usr/bin/env python3
"""Fetch byte-pinned official examples for the native web integration review."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((ROOT / 'Docs/redesign/research/native-reference-projects.json').read_text())
    destination = ROOT / 'build/native-web/public-projects'
    destination.mkdir(parents=True, exist_ok=True)
    for entry in manifest['projects']:
        path = destination / entry['filename']
        if path.exists():
            data = path.read_bytes()
        else:
            data = subprocess.run([
                'curl', '--fail', '--location', '--silent', '--show-error',
                '--proto', '=https', '--tlsv1.2', '--max-time', '90', entry['url'],
            ], check=True, capture_output=True).stdout
        if len(data) != entry['bytes'] or hashlib.sha256(data).hexdigest() != entry['sha256']:
            raise SystemExit(f"Reference bytes changed: {entry['filename']}; review upstream before updating the manifest")
        if not path.exists():
            path.write_bytes(data)
        print(f"Verified {entry['filename']} · {len(data):,} bytes")


if __name__ == '__main__':
    main()
