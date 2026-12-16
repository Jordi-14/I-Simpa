"""Seal and audit the completed local build, then create its review installer."""
from pathlib import Path
import json,shutil,hashlib,subprocess,plistlib
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'build/desktop-qualification-20261214';APP=ROOT/'build/desktop-qualified/I-Simpa Alpha.app'
def run(*args):return subprocess.check_output(list(map(str,args)),stderr=subprocess.STDOUT,text=True)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
processes=run('ps','-axo','command=')
assert not any(str(APP)+'/Contents/' in line for line in processes.splitlines()),'Bundle still in use'
# The corpus interpreter may have written bytecode before its harness disabled it.
# No generated cache belongs in the distributable or its resource seals.
caches=list(APP.rglob('__pycache__'))
for path in caches:shutil.rmtree(path)
run('codesign','--force','--deep','--sign','-',APP)
manifest_path=APP/'Contents/Resources/bundle-manifest.json';manifest=json.loads(manifest_path.read_text())
objects=[APP/relative for relative in manifest['files']]
external=[]
for path in objects:
    for line in run('otool','-L',path).splitlines()[1:]:
        dependency=line.strip().split(' (')[0]
        if dependency.startswith('/') and not dependency.startswith(('/System/Library/','/usr/lib/')):external.append(dependency)
assert not external,external
manifest['files']={str(path.relative_to(APP)):digest(path) for path in objects};manifest_path.write_text(json.dumps(manifest,indent=2))
# Only the root seal changed; keep the already audited nested signatures intact.
run('codesign','--force','--sign','-',APP);run('codesign','--verify','--deep','--strict',APP)
assert all(digest(APP/name)==sha for name,sha in manifest['files'].items())
assert b'ISIMPA_DESKTOP_QA' not in (APP/'Contents/MacOS/I-Simpa').read_bytes()
info=plistlib.loads((APP/'Contents/Info.plist').read_bytes());assert info['CFBundleVersion']=='20261214.2'
stage=ROOT/'build/desktop-qualified/installer-root'
if stage.exists():shutil.rmtree(stage)
stage.mkdir();shutil.copytree(APP,stage/APP.name,symlinks=True);(stage/'Applications').symlink_to('/Applications')
(stage/'Read me.txt').write_text('I-Simpa Intel desktop alpha — build 20261214.2\n\nDrag I-Simpa Alpha to Applications or keep the complete app together.\nQuit an earlier running alpha before opening this build.\nRequires macOS 26 on Intel. The runtime and engines are bundled.\nLocal ad-hoc signature; not notarized or production qualified.\nPhysical-device and clean-machine acceptance remain pending.\n')
dmg=ROOT/'build/I-Simpa-Alpha-Intel-qualified.dmg'
run('hdiutil','create','-volname','I-Simpa Alpha','-srcfolder',stage,'-ov','-format','UDZO',dmg);run('hdiutil','verify',dmg)
shortcut=ROOT.parent/'I-Simpa Alpha.app';assert not shortcut.exists() or shortcut.is_symlink(),'Refusing to replace another application'
shortcut.unlink(missing_ok=True);shortcut.symlink_to(APP,target_is_directory=True)
report={'passed':True,'build':info['CFBundleVersion'],'app':str(APP),'installer':str(dmg),'installerBytes':dmg.stat().st_size,'installerSha256':digest(dmg),'signing':'ad-hoc; strict deep verification passed; not notarized','nativeObjectsAudited':len(objects),'externalNativeDependencies':external,'shippingQAChannel':False,'frontendSha256':manifest['frontendSha256'],'removedGeneratedCacheDirectories':len(caches),'manifestSha256':digest(manifest_path)}
(OUT/'package.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
