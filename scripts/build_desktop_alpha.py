#!/usr/bin/env python3
"""Reproducible local Intel macOS bundle; no checkout/interpreter needed at run time."""
from pathlib import Path
import argparse,hashlib,json,os,plistlib,shutil,subprocess,sys,platform
from importlib import metadata, util
ROOT=Path(__file__).resolve().parents[1]
def run(*args):
 result=subprocess.run(list(map(str,args)),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 if result.returncode:
  sys.stderr.write(result.stdout.decode(errors='replace')+result.stderr.decode(errors='replace'))
  result.check_returncode()
def macho(p):
 if p.suffix in ('.o','.a'):return False
 try:return p.open('rb').read(4) in (b'\xcf\xfa\xed\xfe',b'\xfe\xed\xfa\xcf',b'\xca\xfe\xba\xbe',b'\xbe\xba\xfe\xca')
 except OSError:return False
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=ROOT/'build/desktop-alpha/I-Simpa Alpha.app');p.add_argument('--frontend',type=Path,default=ROOT/'src/workbench-web/dist/index.html');p.add_argument('--build-number',required=True);p.add_argument('--channel',choices=['alpha','beta'],default='alpha');p.add_argument('--native-build',type=Path,default=ROOT/'build/legacy');p.add_argument('--allow-dirty',action='store_true',help='Development builds only; release builds require committed source');a=p.parse_args();out=a.output.absolute();identifier='org.isimpa.workbench.desktop-alpha'
 if sys.version_info[:3] != (3,14,4) or sys.platform != 'darwin' or platform.machine() not in ('x86_64','arm64'):
  raise RuntimeError('The macOS release recipe requires CPython 3.14.4 on Intel or Apple Silicon')
 commit=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
 dirty=bool(subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain'],text=True).strip())
 if dirty and not a.allow_dirty:raise RuntimeError('Commit the source first, or use --allow-dirty for an explicitly unqualified development build')
 if not a.frontend.is_file():raise RuntimeError('Build src/workbench-web before packaging')
 package_inputs={}
 for name,module,expected in [('numpy','numpy','2.3.2'),('shapely','shapely','2.1.2'),('ezdxf','ezdxf','1.4.5'),('fonttools','fontTools','4.69.1'),('pyparsing','pyparsing','3.3.4'),('typing_extensions','typing_extensions','4.16.0'),('certifi','certifi','2026.11.20')]:
  distribution=metadata.distribution(name)
  if distribution.version != expected:raise RuntimeError(f'{name} must be {expected}; install requirements/workbench.txt in an isolated environment')
  spec=util.find_spec(module)
  package=Path(spec.origin).parent if spec.submodule_search_locations else Path(spec.origin)
  metadata_file=next(f for f in distribution.files if f.name=='METADATA' and f.parent.name.endswith('.dist-info'))
  package_inputs[name]=(package,Path(distribution.locate_file(metadata_file.parent)))
 if out.exists():
  processes=subprocess.check_output(['ps','-axo','command='],text=True)
  if any(str(out)+'/Contents/' in line for line in processes.splitlines()):raise RuntimeError('This bundle is in use. Choose a separate build output or quit its processes before replacing it.')
  if not (out/'.desktop-build-in-progress').exists() and plistlib.loads((out/'Contents/Info.plist').read_bytes()).get('CFBundleIdentifier')!=identifier:raise ValueError('Refusing to replace another application')
  shutil.rmtree(out)
 res=out/'Contents/Resources';exe=out/'Contents/MacOS';exe.mkdir(parents=True);res.mkdir();(out/'.desktop-build-in-progress').write_text(identifier)
 run('xcrun','swiftc','-swift-version','5','-target',platform.machine()+'-apple-macosx15.0',ROOT/'src/desktop/macos/Main.swift','-o',exe/'I-Simpa','-framework','Cocoa','-framework','WebKit')
 version=Path(sys.base_prefix).resolve();runtime=res/'runtime/Python.framework/Versions/3.14'
 shutil.copytree(version,runtime,symlinks=True,ignore=shutil.ignore_patterns('__pycache__','site-packages','test','tests','idlelib','Headers','Frameworks','_CodeSignature','*.o','*.a','_tkinter*','_test*'))
 # Replace the installer's optional site-packages link with the pinned CA data.
 import certifi
 destination=runtime/'etc/openssl/cert.pem';destination.parent.mkdir(parents=True,exist_ok=True)
 destination.unlink(missing_ok=True);shutil.copyfile(certifi.where(),destination)
 (runtime/'lib/python3.14/site-packages').mkdir(exist_ok=True)
 (res/'runtime/Python.framework/Versions/Current').symlink_to('3.14')
 for name in ['Python','Resources']:(res/'runtime/Python.framework'/name).symlink_to('Versions/Current/'+name)
 shutil.copytree(ROOT/'src/workbench/isimpa_workbench',res/'service/isimpa_workbench',ignore=shutil.ignore_patterns('__pycache__'))
 shutil.copytree(ROOT/'src/isimpa/resources',res/'isimpa/resources',ignore=shutil.ignore_patterns('__pycache__'))
 for name in ['teaching-room.proj','elmia-hall.proj','clarity-1000m3.proj']:
  src=ROOT/'build/native-web/public-projects'/name
  if src.exists():
   dest=res/'build/native-web/public-projects'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
 (res/'third-party').mkdir()
 shutil.copy2(ROOT/'src/tetgen/LICENSE',res/'third-party/TetGen-LICENSE')
 deps=res/'python-deps';deps.mkdir()
 for package,dist_info in package_inputs.values():
  for directory in (package,dist_info):
   if directory.is_dir():shutil.copytree(directory,deps/directory.name,symlinks=True,ignore=shutil.ignore_patterns('__pycache__','tests'))
   else:shutil.copy2(directory,deps/directory.name)
 for name in ['_libsimpa.so','libsimpa.py']:shutil.copy2(a.native_build/'src/python_bindings'/name,deps/name)
 for folder,name in [('spps','spps'),('tetgen','tetgen'),('ctr','classicalTheory')]:
  target=res/'engines'/folder/name;target.parent.mkdir(parents=True);shutil.copy2(a.native_build/'src'/folder/name,target)
 (res/'frontend').mkdir();shutil.copy2(a.frontend,res/'frontend/index.html')
 (res/'run_server.py').write_text("from pathlib import Path\nfrom isimpa_workbench.native_http import main\nmain(Path(__file__).parent)\n")
 shutil.copy2(ROOT/'src/isimpa/resources/isimpa.icns',res/'isimpa.icns')
 (out/'Contents/Info.plist').write_bytes(plistlib.dumps({'CFBundleIdentifier':identifier,'CFBundleName':'I-Simpa '+a.channel.title(),'CFBundleDisplayName':'I-Simpa '+a.channel.title(),'CFBundleExecutable':'I-Simpa','CFBundlePackageType':'APPL','CFBundleShortVersionString':'1.4.0','CFBundleVersion':a.build_number,'CFBundleIconFile':'isimpa.icns','LSMinimumSystemVersion':'26.0','NSHighResolutionCapable':True,'NSSupportsAutomaticGraphicsSwitching':True,'NSAppTransportSecurity':{'NSAllowsLocalNetworking':True},'UTExportedTypeDeclarations':[{'UTTypeIdentifier':'org.isimpa.study','UTTypeDescription':'I-Simpa acoustic study','UTTypeConformsTo':['public.zip-archive'],'UTTypeTagSpecification':{'public.filename-extension':['isimpa'],'public.mime-type':['application/x-isimpa']}}],'CFBundleDocumentTypes':[{'CFBundleTypeName':'I-Simpa study','CFBundleTypeRole':'Editor','LSHandlerRank':'Owner','LSItemContentTypes':['org.isimpa.study'],'CFBundleTypeExtensions':['isimpa']},{'CFBundleTypeName':'Legacy I-Simpa project','CFBundleTypeRole':'Editor','LSHandlerRank':'Alternate','CFBundleTypeExtensions':['proj']}]}))
 (out/'.desktop-build-in-progress').unlink(missing_ok=True)
 # Rewrite every non-system absolute Mach-O dependency to a bundled relative path.
 files=[f for f in out.rglob('*') if f.is_file() and not f.is_symlink() and macho(f)];done=set()
 while files:
  f=files.pop()
  if f in done:continue
  done.add(f)
  ids=subprocess.check_output(['otool','-D',str(f)],text=True).splitlines()[1:]
  own_id=ids[0].strip() if ids else None
  if own_id:run('install_name_tool','-id','@rpath/'+f.name,f)
  for line in subprocess.check_output(['otool','-L',str(f)],text=True).splitlines()[1:]:
   dep=line.strip().split(' (')[0]
   if dep==own_id:continue
   if not dep.startswith('/') or dep.startswith(('/usr/lib/','/System/Library/')):continue
   if dep==str(version/'Python'):target=runtime/'Python'
   else:
    src=Path(dep)
    if not src.is_file():
     candidates=[v for v in res.rglob(src.name) if v.is_file()]
     if not candidates:raise RuntimeError('Unbundled native dependency '+dep)
     src=candidates[0]
    target=res/'engines/lib'/src.name;target.parent.mkdir(exist_ok=True)
    if not target.exists():shutil.copy2(src,target);files.append(target)
   relative='@loader_path/'+os.path.relpath(target,f.parent)
   run('install_name_tool','-change',dep,relative,f)
  # Python's own framework ID is harmless but must not claim the source install.
  if f.name=='Python':run('install_name_tool','-id','@rpath/Python',f)
  run('codesign','--force','--sign','-',f)
 for bundle in sorted(runtime.rglob('*.app'),key=lambda p:len(p.parts),reverse=True):
  run('codesign','--force','--deep','--sign','-',bundle)
 run('codesign','--force','--deep','--sign','-',res/'runtime/Python.framework')
 run('codesign','--force','--deep','--sign','-',out)
 manifest={'sourceCommit':commit,'sourceClean':not dirty,'pythonVersion':platform.python_version(),'pythonPackages':{n:metadata.version(n) for n in package_inputs},'requirementsSha256':hashlib.sha256((ROOT/'requirements/workbench.txt').read_bytes()).hexdigest(),'architecture':platform.machine(),'testedTarget':'Built on macOS '+platform.machine()+'; see the qualification record for tested hosts','signing':'ad-hoc; not notarized','runtimeCertificateSha256':hashlib.sha256((runtime/'etc/openssl/cert.pem').read_bytes()).hexdigest() if (runtime/'etc/openssl/cert.pem').is_file() else None,'frontendSha256':hashlib.sha256((res/'frontend/index.html').read_bytes()).hexdigest(),'files':{str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(done) if f.parent!=exe}}
 (res/'bundle-manifest.json').write_text(json.dumps(manifest,indent=2));shutil.copy2(ROOT/'LICENSE.md',res/'COPYING.md')
 for f in [version/'LICENSE.txt',version/'Resources/English.lproj/License.rtf']:
  if f.exists():shutil.copy2(f,res/f.name)
 (out/'.desktop-build-in-progress').unlink(missing_ok=True)
 run('codesign','--force','--deep','--sign','-',out)
 broken=[str(p.relative_to(out))+' -> '+str(p.readlink()) for p in out.rglob('*') if p.is_symlink() and not p.exists()]
 if broken:raise RuntimeError('Dangling bundle symlinks: '+json.dumps(broken))
 try:run('codesign','--verify','--deep','--strict','--verbose=4',out)
 except subprocess.CalledProcessError:
  for bundle in [*runtime.rglob('*.app'),res/'runtime/Python.framework']:
   result=subprocess.run(['codesign','--verify','--strict','--verbose=4',str(bundle)],capture_output=True,text=True)
   sys.stderr.write(str(bundle)+'\n'+result.stdout+result.stderr)
  raise
 print(out)
if __name__=='__main__':main()
