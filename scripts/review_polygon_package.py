#!/usr/bin/env python3
"""One packaged service and one browser, closed before returning."""
from pathlib import Path
import os,subprocess,time,json,re,urllib.request,signal
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build/polygon-sampling-20261215';RES=ROOT/'build/desktop-polygon-alpha/I-Simpa Alpha.app/Contents/Resources';NODE='/Applications/ChatGPT.app/Contents/Resources/cua_node/bin/node'
env={**os.environ,'PYTHONHOME':str(RES/'runtime/Python.framework/Versions/3.14'),'PYTHONPATH':str(RES/'service')+':'+str(RES/'python-deps'),'PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1'};env.pop('ISIMPA_DESKTOP_TOKEN',None)
server=subprocess.Popen([str(RES/'runtime/Python.framework/Versions/3.14/bin/python3.14'),str(RES/'run_server.py'),'--port','0','--storage',str(OUT/'browser-packaged-session'),'--engine',str(RES/'engines/spps/spps'),'--mesher',str(RES/'engines/tetgen/tetgen'),'--frontend',str(RES/'frontend/index.html')],env=env,stdout=(OUT/'browser-packaged-server.log').open('w'),stderr=subprocess.STDOUT)
profile=OUT/'chrome-packaged';chrome=subprocess.Popen(['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','--headless=new','--remote-debugging-port=0','--user-data-dir='+str(profile),'--renderer-process-limit=1','--no-first-run','--disable-background-networking','--enable-unsafe-swiftshader','--use-angle=swiftshader','about:blank'],stdout=(OUT/'chrome-packaged.log').open('w'),stderr=subprocess.STDOUT)
try:
 for _ in range(300):
  match=re.search(r'(http://127.0.0.1:\d+)',(OUT/'browser-packaged-server.log').read_text())
  if match and(profile/'DevToolsActivePort').exists():break
  time.sleep(.1)
 else:raise RuntimeError('Packaged browser startup timeout')
 record={'pid':server.pid,'chromePid':chrome.pid,'base':match.group(1),'cdpPort':int((profile/'DevToolsActivePort').read_text().splitlines()[0]),'packaged':True};(OUT/'browser-process.json').write_text(json.dumps(record,indent=2))
 with(OUT/'browser-packaged-checks.log').open('w')as log:subprocess.run([NODE,'qa/polygon-sampling-browser.mjs'],cwd=ROOT.parent/'web-prototype-v2',stdout=log,stderr=subprocess.STDOUT,check=True)
 script="""import fs from'node:fs/promises';import{browser}from'./qa/browser.mjs';const c=JSON.parse(await fs.readFile('../I-Simpa/build/polygon-sampling-20261215/browser-process.json'));process.env.ISIMPA_QA_CDP_PORT=String(c.cdpPort);const host='http://127.0.0.1:'+c.cdpPort;for(const t of await(await fetch(host+'/json/list')).json())if(t.type==='page'&&t.url.includes(c.base))await fetch(host+'/json/close/'+t.id);const file=process.env.ISIMPA_LAB_REPORT;const t=await(await fetch(host+'/json/new?'+file,{method:'PUT'})).json();const b=await browser(t.id);await b.send('Emulation.setDeviceMetricsOverride',{width:1450,height:1100,deviceScaleFactor:1,mobile:false});await b.until('!!document.querySelector(\"svg\")');await b.evaluate('[...document.querySelectorAll(\"h2\")].find(e=>e.textContent===\"Captured level maps\").scrollIntoView({block:\"start\"})');const image=await b.send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile('../I-Simpa/build/polygon-sampling-20261215/laboratori-comparison.png',Buffer.from(image.data,'base64'));b.close();"""
 env_node={**os.environ,'ISIMPA_LAB_REPORT':(OUT/'laboratori-comparison.html').as_uri()};subprocess.run([NODE,'--input-type=module','-'],input=script,text=True,cwd=ROOT.parent/'web-prototype-v2',env=env_node,check=True)
 print('Packaged UI and static Laboratori report review passed')
finally:
 for p in (chrome,server):
  if p.poll()is None:
   p.terminate()
   try:p.wait(timeout=10)
   except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
