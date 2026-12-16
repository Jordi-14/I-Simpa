"""Exercise the shared interface inside a real, isolated WKWebView host.

Run serially after host_driver.open-file, never against a user's session.
Synthetic routing is not physical-device acceptance or a GPU benchmark.
"""
from host_driver import command,js,wait,click,text,fill,state,FOLDER
from pathlib import Path
import json,time,hashlib,subprocess,sys
OUT=FOLDER.parent
proof={'checks':[],'limitations':['Synthetic native routing; physical gesture feel and monitor unplug require human acceptance.','Frame timings measure UI cadence, not scientific or GPU convergence.']}
def record(name,value=True):
    proof['checks'].append({'name':name,'value':value})
    (OUT/'host-checks.json').write_text(json.dumps(proof,indent=2))
    print(name,value,flush=True)
def snapshot(label):
    before=set(FOLDER.glob('*.png'));command('snapshot');files=set(FOLDER.glob('*.png'))-before
    target=OUT/(label+'.png');target.write_bytes(next(iter(files)).read_bytes());return target.name
def panel():
    deadline=time.monotonic()+120
    while time.monotonic()<deadline:
        if any(w['title']=='Save' and w['visible'] for w in command('info')['windows']):return
        time.sleep(.15)
    raise TimeoutError('Native save panel')
def finish():
    click('[data-native-workspace="results"]');wait("!!document.querySelector('[aria-label=\"Native captured run\"]')");proof['resultsScreenshot']=snapshot('02-native-results');record('Captured Results workspace after native Save')
    record('Offscreen native window recovery',command('recover-window'))
    info=command('info');proof['residentMemoryKiB']=subprocess.check_output(['ps','-o','pid=,rss=','-p',str(info['hostPID'])+','+str(info['backendPID'])],text=True).strip()
    proof['savedFile']=str(OUT/'Laboratori qualified Ω.isimpa');proof.pop('error',None);proof['passed']=True
if '--finish' in sys.argv:
    proof=json.loads((OUT/'host-checks.json').read_text());finish();(OUT/'host-checks.json').write_text(json.dumps(proof,indent=2));sys.exit()
try:
    wait('!!document.querySelector("canvas[data-isimpa-navigation=true]")',timeout=300)
    command('activate')
    before=state();p=before['project'];info=command('info');proof['processes']={k:info[k]for k in ('hostPID','backendPID')}
    proof['modelScreenshot']=snapshot('01-laboratori-model')
    xy=js('const r=document.querySelector("canvas[data-isimpa-navigation=true]").getBoundingClientRect();return {x:r.x+r.width*.45,y:r.y+r.height*.5}')
    for device,precise,shift,expected in [('automatic',True,False,'pan'),('automatic',False,False,'zoom'),('trackpad',False,False,'pan'),('mouse',True,False,'zoom'),('mouse',False,True,'pan')]:
        result=command('navigation',**xy,dx=3,dy=8,device=device,precise=precise,shift=shift)
        assert result['mode']==expected and result['handled'],result
        record(f'Native routing {device}, precise={precise}, shift={shift}',expected)
    assert not command('navigation',x=3,y=3,dx=3,dy=8)['handled']
    record('Scroll outside model stays with ordinary UI')
    cadence=js('''const c=document.querySelector('canvas[data-isimpa-navigation=true]'),r=c.getBoundingClientRect(),at={clientX:r.x+r.width*.45,clientY:r.y+r.height*.5};const frames=[];let prior=performance.now();await new Promise(resolve=>{let i=0;function frame(now){frames.push(now-prior);prior=now;window.__isimpaNativeScroll({...at,deltaX:i%2?-.7:.7,deltaY:.4,mode:'pan'});if(++i<120)requestAnimationFrame(frame);else resolve(null)}requestAnimationFrame(frame)});const sorted=frames.slice(2).sort((a,b)=>a-b);return {samples:sorted.length,medianMs:sorted[Math.floor(sorted.length*.5)],p95Ms:sorted[Math.floor(sorted.length*.95)],maxMs:Math.max(...sorted),visibility:document.visibilityState}''')
    record('Visible UI cadence during synthetic pan',cadence)
    source=next(e for e in p['entities'] if e['ref']['kind']=='source');eid=source['ref']['entityId'];x=next(v['value']for v in source['properties']if v['spec']['key']=='position.x')
    fill('[aria-label="Find native object"]',source['label']);click('[data-native-entity="'+eid+'"]');wait('!!document.querySelector(\'[aria-label="Native edit position.x"]\')');fill('[aria-label="Find native object"]','');fill('[aria-label="Native edit position.x"]',x+.001)
    command('close',replies=[0]);assert command('alerts')[-1]['title']=='Finish the current edit';record('Native close preserves unapplied field edit')
    text('.native-properties .native-editor-actions button','Apply changes');wait('window.__isimpaDesktopState().dirty&&!window.__isimpaDesktopState().busy')
    command('close',replies=[2]);assert command('alerts')[-1]['title']=='Save changes?';record('Cancel closing keeps dirty document open')
    command('menu',action='saveas');panel();command('panel-cancel');wait('!window.__isimpaDesktopState().busy');assert state()['project']['dirty'];record('Native Save As cancellation preserves dirty state')
    js('window.__qaTicks=[];window.__qaLast=performance.now();window.__qaTimer=setInterval(()=>{const n=performance.now();window.__qaTicks.push(n-window.__qaLast);window.__qaLast=n},25);return true')
    dest=OUT/'Laboratori qualified Ω.isimpa';t=time.perf_counter();command('menu',action='saveas');panel();command('panel-save',path=str(dest));wait('!window.__isimpaDesktopState().busy&&!window.__isimpaDesktopState().dirty',timeout=300);elapsed=time.perf_counter()-t
    ticks=js('clearInterval(window.__qaTimer);const v=window.__qaTicks.sort((a,b)=>a-b);return {samples:v.length,p95Ms:v[Math.floor(v.length*.95)],maxMs:Math.max(...v)}');assert dest.exists();record('Native Unicode Save As and responsive event loop',{'seconds':elapsed,'uiTimer':ticks,'bytes':dest.stat().st_size})
    current=state()['project'];assert not current['dirty'];proof['entityIds']=sorted(e['ref']['entityId']for e in current['entities']);proof['sourceId']=eid;proof['sourceX']=x+.001
    record('Applied source value reaches shared model',next(v['value']for e in current['entities']if e['ref']['entityId']==eid for v in e['properties']if v['spec']['key']=='position.x')==x+.001)
    finish()
except Exception as error:
    proof['passed']=False;proof['error']=str(error);raise
finally:
    (OUT/'host-checks.json').write_text(json.dumps(proof,indent=2));print(json.dumps({k:v for k,v in proof.items()if k not in ('entityIds','checks')},indent=2))
