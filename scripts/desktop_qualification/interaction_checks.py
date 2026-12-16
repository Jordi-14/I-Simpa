"""Fresh-workspace startup and synthetic selection/result switching in WKWebView."""
from host_driver import command,js,wait,click,text,fill,state,FOLDER
from pathlib import Path
import os,subprocess,time,json,sys
OUT=FOLDER.parent;ROOT=OUT.parents[1];proof={}
def select(selector,value):
    js('const e=document.querySelector('+json.dumps(selector)+');e.value='+json.dumps(value)+';e.dispatchEvent(new Event("change",{bubbles:true}));return true')
def canvas_click(x,y):
    js('const e=document.querySelector("canvas[data-isimpa-navigation=true]"),r=e.getBoundingClientRect();for(const type of ["pointerdown","pointerup"])e.dispatchEvent(new PointerEvent(type,{bubbles:true,clientX:r.x+r.width*'+str(x)+',clientY:r.y+r.height*'+str(y)+',button:0,pointerId:1,pointerType:"mouse",buttons:type==="pointerdown"?1:0}));return true')
def result_checks():
    # Original tutorial reports live in the legacy catalog. Use a modern capture
    # for the typed run selector, rather than inventing results for an old file.
    command('open-file',path=str(OUT/'final-corpus/laboratori/Study Ω.isimpa'));wait('!window.__isimpaDesktopState().busy',timeout=300)
    click('[data-native-workspace="results"]');wait("!!document.querySelector('[aria-label=\"Native captured run\"]')");wait('document.querySelector(\'[aria-label="Result selection"]\')?.getAttribute("aria-busy")==="false"')
    options=js('return Array.from(document.querySelector(\'[aria-label="Native captured run"]\').options).filter(e=>!e.disabled).map(e=>e.value)');assert len(options)>1
    timings=[]
    for identifier in options[:3]:
        t=time.perf_counter();select('[aria-label="Native captured run"]',identifier);wait('document.querySelector(\'[aria-label="Result selection"]\')?.getAttribute("aria-busy")==="false"');timings.append(time.perf_counter()-t)
    proof['capturedRunSwitchSeconds']=timings
    proof['visibleOutputs']=js('return Array.from(document.querySelectorAll("[data-native-output]")).map(e=>e.textContent.trim())');assert proof['visibleOutputs'];proof.pop('error',None);proof['passed']=True
if '--finish' in sys.argv:
    proof=json.loads((OUT/'interaction-checks.json').read_text());result_checks();pid=command('info')['hostPID'];command('close',replies=[1]);proof['normalCloseRequested']=True;(OUT/'interaction-checks.json').write_text(json.dumps(proof,indent=2));sys.exit()
try:
    env={**os.environ,'ISIMPA_DESKTOP_QA':str(FOLDER),'ISIMPA_DESKTOP_STORAGE':str(OUT/'interaction-session')};app=OUT/'I-Simpa Qualification.app/Contents/MacOS/I-Simpa';p=subprocess.Popen([str(app)],env=env,stdout=(OUT/'interaction-host.log').open('w'),stderr=subprocess.STDOUT,start_new_session=True)
    wait('document.readyState==="complete"&&!!window.__isimpaDesktopState',timeout=120)
    deadline=time.monotonic()+120
    while time.monotonic()<deadline:
        info=command('info')
        if info['ready']:break
        time.sleep(.1)
    assert info['firstReadySeconds']>0;proof['freshWorkspaceReadySeconds']=info['firstReadySeconds'];proof['startupScope']='One local fresh workspace; OS caches warm, not a clean-machine test.'
    source=ROOT/'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj';t=time.perf_counter();command('open-file',path=str(source));wait('!!document.querySelector("canvas[data-isimpa-navigation=true]")');wait('!window.__isimpaDesktopState().busy');proof['legacyOpenToModelSeconds']=time.perf_counter()-t
    command('activate');click('[title="Zoom Extents"]');time.sleep(.4);s=state();proof['initialEntities']=len(s['project']['entities'])
    found=False
    for x,y in [(0.5,.5),(.45,.55),(.55,.55),(.5,.6)]:
        canvas_click(x,y);wait('!window.__isimpaDesktopState().busy')
        if state()['project']['selection']:found=True;break
    assert found,'No model surface selected';proof['canvasPicking']=True
    canvas_click(.05,.95);wait('!window.__isimpaDesktopState().busy');assert not state()['project']['selection'];proof['emptyCanvasDeselect']=True
    result_checks()
    command('close',replies=[1]);p.wait(timeout=30);proof['normalClose']=p.returncode==0;proof['passed']=True
except Exception as error:proof['passed']=False;proof['error']=str(error);raise
finally:(OUT/'interaction-checks.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2))
