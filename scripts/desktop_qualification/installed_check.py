"""Run the procedural pipeline directly from a read-only mounted installer."""
from pathlib import Path
import os,subprocess,json,sys,tempfile
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'build/desktop-qualification-20261214';DMG=ROOT/'build/I-Simpa-Alpha-Intel-qualified.dmg'
mount=Path(tempfile.mkdtemp(prefix='isimpa-qualified-install-'));attached=False
try:
    subprocess.run(['hdiutil','attach','-nobrowse','-readonly','-mountpoint',str(mount),str(DMG)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE);attached=True
    app=mount/'I-Simpa Alpha.app';res=app/'Contents/Resources';runtime=res/'runtime/Python.framework/Versions/3.14'
    subprocess.run(['codesign','--verify','--deep','--strict',str(app)],check=True,capture_output=True)
    env={**os.environ,'PYTHONHOME':str(runtime),'PYTHONPATH':str(res/'service')+':'+str(res/'python-deps'),'PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1'}
    command=[str(runtime/'bin/python3.14'),str(ROOT/'scripts/desktop_qualification/corpus.py'),str(res),str(ROOT),str(OUT/'mounted-installer'),'--procedural']
    with (OUT/'installed-runtime.log').open('w')as log:subprocess.run(command,env=env,check=True,stdout=log,stderr=subprocess.STDOUT)
    report=json.loads((OUT/'mounted-installer/corpus.json').read_text());assert all(c['passed']for c in report['cases'])
    (OUT/'installed-check.json').write_text(json.dumps({'passed':True,'layoutContainsAppAndApplicationsLink':app.exists()and(mount/'Applications').is_symlink(),'readOnlyMountedInstaller':True,'signatureVerifiedOnMountedCopy':True,'bundledRuntimeFreshMeshSPPSAndSaveReopen':True,'case':report['cases'][0]},indent=2));print('Mounted installer workflow passed')
finally:
    if attached:subprocess.run(['hdiutil','detach',str(mount)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    mount.rmdir()
