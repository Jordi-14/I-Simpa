#!/usr/bin/env python3
"""Required clean-checkout backend/frontend verification (serial, bounded jobs)."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import unittest
ROOT=Path(__file__).resolve().parents[1]
CONTRACTS=['example-project','menu','band','geometry','source','mapping-polygon','mapping-coverage','fitting','frequency-capability','frequency-selection','result-group','result-discovery','reflection','native-wire','native-baseline','native-viewport','native-picking','calculation-jobs','calculation-plan','calculation-study','response-report','section','normals']

class ImmediateResult(unittest.TextTestResult):
    def addError(self,test,error):
        super().addError(test,error)
        self.stream.writeln(self.errors[-1][1])
    def addFailure(self,test,error):
        super().addFailure(test,error)
        self.stream.writeln(self.failures[-1][1])

def backend(require_native=True):
    if require_native:
        for path in ('spps/spps','tetgen/tetgen','ctr/classicalTheory','python_bindings/_libsimpa.so'):
            if not (ROOT/'build/legacy/src'/path).is_file():raise RuntimeError('Build native targets first: '+path)
    fixtures=ROOT/'tests/workbench/fixtures/projects'
    for name,value in json.loads((fixtures/'manifest.json').read_text()).items():
        data=(fixtures/name).read_bytes()
        if len(data)!=value['bytes'] or hashlib.sha256(data).hexdigest()!=value['sha256']:raise RuntimeError('Frozen fixture bytes changed: '+name)
    sys.path[:0]=[str(ROOT/'src/workbench'),str(ROOT/'tests/workbench')]
    suite=unittest.TestSuite()
    for module in sorted((ROOT/'tests/workbench').glob('test_*.py')):
        if module.name=='test_ui.py':continue # Historical optional Qt prototype, not the AppKit/React product.
        suite.addTests(unittest.defaultTestLoader.loadTestsFromName(module.stem))
    result=unittest.TextTestRunner(verbosity=2,resultclass=ImmediateResult).run(suite)
    if not result.wasSuccessful():raise SystemExit(1)
    return {'tests':result.testsRun,'skipped':[{'test':str(t),'reason':r} for t,r in result.skipped]}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--backend-only',action='store_true');p.add_argument('--frontend-only',action='store_true');p.add_argument('--allow-missing-native',action='store_true');a=p.parse_args()
    if a.backend_only and a.frontend_only:p.error('Choose one verification scope')
    started=time.time();report={}
    if not a.frontend_only:
        subprocess.run([sys.executable,str(ROOT/'scripts/generate_wire_contracts.py'),'--check'],check=True,cwd=ROOT)
        report['backend']=backend(not a.allow_missing_native)
    if not a.backend_only:
        directory=ROOT/'src/workbench-web'
        for cmd in (['npm','run','build'],*(['node','qa/'+name+'-contracts.mjs'] for name in CONTRACTS)):
            subprocess.run(cmd,check=True,cwd=directory,timeout=180)
        report['frontend']={'contracts':CONTRACTS,'typescriptAndBuild':True}
    report.update(passed=True,elapsedSeconds=round(time.time()-started,2),commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())
    destination=ROOT/'build/workbench-verification.json';destination.parent.mkdir(exist_ok=True);destination.write_text(json.dumps(report,indent=2)+'\n');print(destination)
if __name__=='__main__':main()
