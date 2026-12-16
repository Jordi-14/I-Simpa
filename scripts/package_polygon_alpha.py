#!/usr/bin/env python3
"""Audit the polygon alpha and create its local Intel installer."""
from pathlib import Path
import json,shutil,hashlib,subprocess,plistlib
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build/polygon-sampling-20261215';APP=ROOT/'build/desktop-polygon-alpha/I-Simpa Alpha.app'
def run(*args):return subprocess.check_output(list(map(str,args)),stderr=subprocess.STDOUT,text=True)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
run('codesign','--verify','--deep','--strict',APP)
manifest=APP/'Contents/Resources/bundle-manifest.json';m=json.loads(manifest.read_text());external=[]
for name,digest in m['files'].items():
 path=APP/name;assert sha(path)==digest,name
 for line in run('otool','-L',path).splitlines()[1:]:
  dep=line.strip().split(' (')[0]
  if dep.startswith('/')and not dep.startswith(('/usr/lib/','/System/Library/')):external.append(dep)
assert not external,external
assert b'ISIMPA_DESKTOP_QA'not in(APP/'Contents/MacOS/I-Simpa').read_bytes()
info=plistlib.loads((APP/'Contents/Info.plist').read_bytes());assert info['CFBundleVersion']=='20261215.1'
smoke=json.loads((OUT/'runtime-smoke/packaged-check.json').read_text());assert smoke['passed']
stage=ROOT/'build/desktop-polygon-alpha/installer-root'
if stage.exists():shutil.rmtree(stage)
stage.mkdir();shutil.copytree(APP,stage/APP.name,symlinks=True);(stage/'Applications').symlink_to('/Applications');(stage/'Read me.txt').write_text('I-Simpa Intel alpha 20261215.1\n\nQuit an earlier running alpha before opening this build.\nThe full app includes Python, scientific dependencies and engines.\nRequires macOS 26 on Intel. Local ad-hoc signature; not notarized.\nNew receiving polygons use polygon-aware SPPS sampling v1.\nExisting studies retain their estimator until an explicit upgrade.\nFull scientific, human and other-platform qualification remains separate.\n')
dmg=ROOT/'build/I-Simpa-Alpha-Intel-polygon.dmg';run('hdiutil','create','-volname','I-Simpa Alpha','-srcfolder',stage,'-ov','-format','UDZO',dmg);run('hdiutil','verify',dmg)
proof={'passed':True,'build':info['CFBundleVersion'],'app':str(APP),'installer':str(dmg),'installerSha256':sha(dmg),'signing':'Ad-hoc; strict deep verification passed; not notarized','nativeObjectsAudited':len(m['files']),'externalNativeDependencies':external,'shippingQAChannel':False,'frontendSha256':m['frontendSha256'],'packagedEngineSha256':sha(APP/'Contents/Resources/engines/spps/spps'),'manifestSha256':sha(manifest)};(OUT/'package.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2))
