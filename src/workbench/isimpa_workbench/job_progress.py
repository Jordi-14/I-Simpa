"""Read SPPS's reported aggregate percentage, never an elapsed-time estimate."""
import math
from pathlib import Path
import re


def native_progress(directory: Path, previous=None):
    value = previous
    for path in sorted((directory / 'logs').glob('*-running.stdout.log')):
        try:
            with path.open('rb') as stream:
                stream.seek(0, 2)
                size = stream.tell()
                start = max(0, size - 65536)
                stream.seek(start)
                data = stream.read().decode('ascii', errors='replace')
            if start:
                data = data.partition('\n')[2]
            # A partially written last line must not become a false percentage.
            for match in re.finditer(r'(?m)^#(\d+(?:\.\d+)?)\r?\n', data):
                number = float(match[1]) / 100
                if math.isfinite(number) and 0 <= number <= 1:
                    value = max(value if value is not None else 0, min(number, .9999))
        except OSError:
            continue
    return value
