#!/usr/bin/env python3
"""Package the shared frontend, native Qt host and a separate CPython authority."""
import argparse
import hashlib
from importlib import metadata, util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = [('numpy', 'numpy', '2.3.2'), ('shapely', 'shapely', '2.1.2'),
            ('ezdxf', 'ezdxf', '1.4.5'), ('fonttools', 'fontTools', '4.69.1'),
            ('pyparsing', 'pyparsing', '3.3.4'), ('typing_extensions', 'typing_extensions', '4.16.0'),
            ('certifi', 'certifi', '2026.11.20')]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-build', type=Path, default=ROOT / 'build/legacy')
    parser.add_argument('--output', type=Path, default=ROOT / 'build/portable-desktop')
    parser.add_argument('--allow-dirty', action='store_true')
    args = parser.parse_args()
    if sys.version_info[:3] != (3, 14, 4) or sys.platform not in ('win32', 'linux'):
        raise RuntimeError('Build with CPython 3.14.4 on the target Windows or Linux host. macOS uses the AppKit recipe.')
    dirty = bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True).strip())
    if dirty and not args.allow_dirty:
        raise RuntimeError('Commit the source before building a release package')
    frontend = ROOT / 'src/workbench-web/dist/index.html'
    if not frontend.is_file():
        raise RuntimeError('Build the shared frontend before packaging')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--windowed', '--name', 'I-Simpa',
                    '--distpath', str(output / 'dist'), '--workpath', str(output / 'work'),
                    '--specpath', str(output), '--paths', str(ROOT / 'src/workbench'),
                    str(ROOT / 'scripts/run_portable_desktop.py')], check=True, cwd=ROOT)
    app = output / 'dist/I-Simpa'
    resources = app / 'resources'
    resources.mkdir()
    runtime = resources / 'runtime'
    prefix = Path(sys.base_prefix)
    if os.name == 'nt':
        shutil.copytree(prefix, runtime, ignore=shutil.ignore_patterns('site-packages', 'Scripts', 'Doc', 'include', 'libs', '__pycache__', 'test', 'tests'))
    else:
        (runtime / 'bin').mkdir(parents=True)
        shutil.copy2(prefix / 'bin/python3.14', runtime / 'bin/python3.14')
        shutil.copytree(prefix / 'lib', runtime / 'lib', symlinks=False,
                        ignore=shutil.ignore_patterns('site-packages', '__pycache__', 'test', 'tests', 'tkinter', 'idlelib'))
    service = resources / 'service/isimpa_workbench'
    shutil.copytree(ROOT / 'src/workbench/isimpa_workbench', service, ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(ROOT / 'src/isimpa/resources', resources / 'isimpa/resources')
    dependencies = resources / 'python-deps'
    dependencies.mkdir()
    for name, module, expected in PACKAGES:
        distribution = metadata.distribution(name)
        if distribution.version != expected:
            raise RuntimeError(name + ' must be installed from requirements/workbench.txt')
        spec = util.find_spec(module)
        source = Path(spec.origin).parent if spec.submodule_search_locations else Path(spec.origin)
        if source.is_dir():
            shutil.copytree(source, dependencies / source.name, ignore=shutil.ignore_patterns('__pycache__', 'tests'))
        else:
            shutil.copy2(source, dependencies / source.name)
        for extra in source.parent.glob(module + '.libs'):
            shutil.copytree(extra, dependencies / extra.name)
        info = next(file.parent for file in distribution.files if file.name == 'METADATA')
        shutil.copytree(distribution.locate_file(info), dependencies / info.name)
    suffix = '.exe' if os.name == 'nt' else ''
    for directory, name in [('spps', 'spps'), ('tetgen', 'tetgen'), ('ctr', 'classicalTheory')]:
        source = args.native_build / 'src' / directory / (name + suffix)
        destination = resources / 'engines' / directory / source.name
        destination.parent.mkdir(parents=True)
        shutil.copy2(source, destination)
    binding = args.native_build / 'src/python_bindings'
    shutil.copy2(binding / 'libsimpa.py', dependencies / 'libsimpa.py')
    extension = next(binding.glob('_libsimpa*.pyd' if os.name == 'nt' else '_libsimpa*.so'))
    shutil.copy2(extension, dependencies / extension.name)
    libraries = resources / 'engines/lib'
    libraries.mkdir()
    for pattern in ('*.dll', '*.so', '*.so.*'):
        for source in args.native_build.rglob(pattern):
            if source.is_file() and source.name != extension.name:
                destination = libraries / source.name
                if not destination.exists():
                    shutil.copy2(source, destination)
    (resources / 'frontend').mkdir()
    shutil.copy2(frontend, resources / 'frontend/index.html')
    (resources / 'run_server.py').write_text('from pathlib import Path\nfrom isimpa_workbench.native_http import main\nmain(Path(__file__).parent)\n')
    shutil.copy2(ROOT / 'LICENSE.md', resources / 'COPYING.md')
    (resources / 'third-party').mkdir()
    shutil.copy2(ROOT / 'src/tetgen/LICENSE', resources / 'third-party/TetGen-LICENSE')
    manifest = {'sourceCommit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                'sourceClean': not dirty, 'platform': sys.platform, 'architecture': platform.machine(),
                'pythonVersion': platform.python_version(),
                'pythonPackages': {name: metadata.version(name) for name, _, _ in PACKAGES},
                'desktopPackages': {name: metadata.version(name) for name in ('PySide6', 'PyInstaller')},
                'frontendSha256': hashlib.sha256(frontend.read_bytes()).hexdigest(),
                'qualification': 'See the platform evidence record for executed checks and hardware scope'}
    (resources / 'bundle-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(app)


if __name__ == '__main__':
    main()
