#!/usr/bin/env python3
"""Install the locked environment and build native workbench engines from source."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import venv
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--environment',type=Path,default=ROOT/'build/workbench-env')
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--skip-native',action='store_true')
    a=p.parse_args()
    if a.jobs<1:p.error('--jobs must be positive')
    env=a.environment.resolve()
    if not env.exists():venv.EnvBuilder(with_pip=True).create(env)
    python=env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    def run(*cmd):subprocess.run(list(map(str,cmd)),check=True,cwd=ROOT)
    run(python,'-m','pip','install','--require-hashes','--only-binary=:all:','-r',ROOT/'requirements/workbench.txt')
    run(python,'-m','pip','install','--no-deps','--no-build-isolation','-e',ROOT/'src/workbench')
    if not a.skip_native:
        run('cmake','-S',ROOT,'-B',ROOT/'build/legacy','-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
            '-DSKIPISIMPA=ON','-DBUILD_TESTING=ON','-DISIMPA_PIN_BOOST=ON',f'-DPython3_EXECUTABLE={python}')
        run('cmake','--build',ROOT/'build/legacy','--target','spps','tetgen','classicalTheory','libsimpa','TEST_spps','TEST_lib_interface','TEST_io_lib_interface','--parallel',a.jobs)
        if sys.platform=='darwin':
            # Match the packaged runtime: copied unsigned Intel Mach-O tools can
            # repeatedly stall in macOS validation during sustained job tests.
            for name in ('spps/spps','tetgen/tetgen','ctr/classicalTheory','python_bindings/_libsimpa.so','spps/TEST_spps','lib_interface/TEST_lib_interface','lib_interface/TEST_io_lib_interface'):
                artifact=ROOT/'build/legacy/src'/name
                run('codesign','--force','--sign','-',artifact)
                run('codesign','--verify','--strict',artifact)
    print('Environment:',python)
    print('Frontend: cd src/workbench-web && npm ci && npm run build')
    print('Preview:',python,'scripts/run_native_web.py')
if __name__=='__main__':main()
