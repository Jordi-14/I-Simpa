#!/usr/bin/env python3
"""Audit a committed macOS bundle and verify its read-only installer runtime."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]


def run(*args,**kwargs):
    return subprocess.check_output(list(map(str,args)),stderr=subprocess.STDOUT,text=True,**kwargs)


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def audit(app):
    app=app.resolve()
    run('codesign','--verify','--deep','--strict',app)
    res=app/'Contents/Resources';manifest=json.loads((res/'bundle-manifest.json').read_text())
    if not manifest['sourceClean']:raise RuntimeError('Distribution requires committed source')
    external=[]
    for relative,digest in manifest['files'].items():
        path=app/relative
        if not path.resolve().is_relative_to(app):raise RuntimeError('Native object escapes bundle')
        if sha(path)!=digest:raise RuntimeError('Native manifest mismatch: '+relative)
        for line in run('otool','-L',path).splitlines()[1:]:
            dependency=line.strip().split(' (')[0]
            if dependency.startswith('/') and not dependency.startswith(('/System/Library/','/usr/lib/')):external.append(dependency)
    if external:raise RuntimeError('Unbundled native dependencies: '+repr(external))
    if b'ISIMPA_DESKTOP_QA' in (app/'Contents/MacOS/I-Simpa').read_bytes():raise RuntimeError('Shipping bundle contains the QA channel')
    if sha(res/'frontend/index.html')!=manifest['frontendSha256']:raise RuntimeError('Frontend manifest mismatch')
    for path in app.rglob('*'):
        if path.is_symlink() and (not path.exists() or not path.resolve().is_relative_to(app)):raise RuntimeError('External or dangling bundle link: '+str(path))
    files={str(p.relative_to(app)):sha(p) for p in app.rglob('*') if p.is_file() and not p.is_symlink()}
    return manifest,files


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();app=args.app.resolve();out=args.output.resolve()
    if sys.platform!='darwin':p.error('macOS installer recipe; use build_portable_desktop.py for Windows/Linux')
    out.mkdir(parents=True,exist_ok=True)
    if any((out/name).exists() for name in ('installer-root','I-Simpa-Beta.dmg','package.json')):raise RuntimeError('Choose a fresh output directory; existing evidence is preserved')
    manifest,files=audit(app);info=plistlib.loads((app/'Contents/Info.plist').read_bytes())
    stage=out/'installer-root';stage.mkdir()
    installed=stage/'I-Simpa Beta.app';shutil.copytree(app,installed,symlinks=True)
    (stage/'Applications').symlink_to('/Applications')
    (stage/'Read me.txt').write_text(f'''I-Simpa Beta {info['CFBundleVersion']}

Drag the complete app to Applications. Quit an older I-Simpa before launching it.
Requires macOS {info['LSMinimumSystemVersion']} on {manifest['architecture']}.
Python, geometry libraries and native calculation engines are included.
Open .proj or .isimpa with File > Open. Save a separate .isimpa copy of old projects.

This beta has a local ad-hoc signature; Developer-ID signing/notarization and
clean-machine acceptance are pending. Do not disable system security settings.
Source: {manifest['sourceCommit']}
''')
    shutil.copy2(ROOT/'Docs/redesign/acceptance/distributable-beta.md',stage/'Testing.md')
    image=out/'I-Simpa-Beta.dmg'
    run('hdiutil','create','-volname','I-Simpa Beta','-srcfolder',stage,'-format','UDZO',image)
    run('hdiutil','verify',image)
    mount=Path(tempfile.mkdtemp(prefix='isimpa-beta-install-')).resolve();attached=False
    try:
        run('hdiutil','attach','-nobrowse','-readonly','-mountpoint',mount,image);attached=True
        mounted=mount/'I-Simpa Beta.app';audit(mounted)
        run(sys.executable,ROOT/'scripts/check_packaged_workbench.py','--app',mounted,'--output',out/'installed-runtime',timeout=240)
        runtime=json.loads((out/'installed-runtime/verification.json').read_text())
        if not runtime['passed']:raise RuntimeError('Mounted runtime check failed')
        # A standalone libsimpa utility must load from the included runtime too.
        res=mounted/'Contents/Resources';pythonhome=res/'runtime/Python.framework/Versions/3.14'
        env={**os.environ,'PYTHONHOME':str(pythonhome),'PYTHONPATH':os.pathsep.join([str(res/'service'),str(res/'python-deps')]),'PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1'}
        utility=run(pythonhome/'bin/python3.14','-B','-c',"import libsimpa; p=libsimpa.vec3(1,2,3); assert abs(p.length()-14**.5)<1e-5; print(libsimpa.__file__)",env=env,timeout=30).strip()
        if not Path(utility).is_relative_to(res):raise RuntimeError('libsimpa came from outside the installer')
    finally:
        if attached:run('hdiutil','detach',mount)
        mount.rmdir()
    report=dict(passed=True,build=info['CFBundleVersion'],sourceCommit=manifest['sourceCommit'],architecture=manifest['architecture'],minimumMacOS=info['LSMinimumSystemVersion'],app=str(app),installer=str(image),installerSha256=sha(image),installerBytes=image.stat().st_size,shippingQAChannel=False,strictSignatureVerified=True,signing=manifest['signing'],auditedNativeObjects=len(manifest['files']),bundledFileHashes=files,readOnlyInstallerRuntime=runtime,bundledLibsimpaUtility=True,cleanMachineTested=False,physicalDevicesTested=False,otherPlatformsTested=False)
    (out/'package.json').write_text(json.dumps(report,indent=2)+'\n')
    (out/'SHA256SUMS').write_text(sha(image)+'  '+image.name+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('bundledFileHashes','readOnlyInstallerRuntime')},indent=2))


if __name__=='__main__':main()
