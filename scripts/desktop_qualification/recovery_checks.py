"""Kill only our test host during a real run, then verify its recovery session."""
from host_driver import command,js,wait,click,text,fill,state,FOLDER
from pathlib import Path
import os,subprocess,time,json,signal,hashlib
OUT=FOLDER.parent;APP=OUT/'I-Simpa Qualification.app/Contents/MacOS/I-Simpa'
proof={}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
try:
    saved=OUT/'Laboratori qualified Ω.isimpa';before_hash=sha(saved);baseline=json.loads((OUT/'host-checks.json').read_text());source_id=baseline['sourceId'];value=baseline['sourceX']+.001
    before=state();ids=sorted(e['ref']['entityId']for e in before['project']['entities']);runs={j['jobId']for j in before['jobs']}
    click('[data-native-workspace="model"]');source=next(e for e in before['project']['entities']if e['ref']['entityId']==source_id)
    fill('[aria-label="Find native object"]',source['label']);click('[data-native-entity="'+source_id+'"]');fill('[aria-label="Find native object"]','');fill('[aria-label="Native edit position.x"]',value);text('.native-properties .native-editor-actions button','Apply changes');wait('window.__isimpaDesktopState().dirty&&!window.__isimpaDesktopState().busy')
    click('[data-native-workspace="calculate"]');wait('!!document.querySelector("#calculate-settings")');text('#calculate-settings button','Clear');click('[aria-label="Native band 1000"]')
    fill('[aria-label="Native setting nbparticules"]',1000000);fill('[aria-label="Native setting duree_simulation"]',2);fill('[aria-label="Native setting pasdetemps"]',.005)
    text('#calculate-review button','Run selected outputs');wait('window.__isimpaDesktopState().activeJobs>0&&!window.__isimpaDesktopState().busy')
    s=state();job=next(j for j in s['jobs']if j['jobId']not in runs);proof['jobId']=job['jobId'];proof['stateBeforeHostLoss']=job['state'];assert job['state']not in ('succeeded','failed','cancelled','interrupted')
    pngs=set(FOLDER.glob('*.png'));command('snapshot');(OUT/'03-active-calculation.png').write_bytes(next(iter(set(FOLDER.glob('*.png'))-pngs)).read_bytes())
    info=command('info');host_pid=info['hostPID'];backend_pid=info['backendPID'];observed=subprocess.check_output(['ps','-o','command=','-p',str(host_pid)],text=True).strip();assert str(APP)in observed,'Refusing to kill any other app'
    os.kill(host_pid,signal.SIGKILL);deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        r=subprocess.run(['ps','-o','stat=','-p',str(backend_pid)],capture_output=True,text=True)
        if not r.stdout.strip() or r.stdout.strip().startswith('Z'):break
        time.sleep(.2)
    else:raise RuntimeError('Owned backend survived host EOF')
    proof['ownerEOFCleanup']=True
    env={**os.environ,'ISIMPA_DESKTOP_QA':str(FOLDER),'ISIMPA_DESKTOP_STORAGE':str(OUT/'native-session')};t=time.perf_counter();p=subprocess.Popen([str(APP)],env=env,stdout=(OUT/'recovery-host.log').open('w'),stderr=subprocess.STDOUT,start_new_session=True)
    wait('!!document.querySelector("canvas[data-isimpa-navigation=true]")',timeout=300);proof['recoveryToModelSeconds']=time.perf_counter()-t
    after=state();assert ids==sorted(e['ref']['entityId']for e in after['project']['entities']);assert runs<={j['jobId']for j in after['jobs']};restored=next(v['value']for e in after['project']['entities']if e['ref']['entityId']==source_id for v in e['properties']if v['spec']['key']=='position.x');assert abs(restored-value)<1e-8;assert after['project']['dirty'];assert sha(saved)==before_hash
    terminal=next(j for j in after['jobs']if j['jobId']==job['jobId']);assert terminal['state']in ('cancelled','interrupted'),terminal['state'];proof.update(recoveredState=terminal['state'],appliedUnsavedInputRecovered=True,allEntityIdsRetained=True,priorRunsRetained=len(runs),savedFileUnchanged=True,passed=True)
    command('close',replies=[1]);p.wait(timeout=30);proof['normalCloseAfterRecovery']=p.returncode==0
except Exception as error:proof['passed']=False;proof['error']=str(error);raise
finally:
    (OUT/'recovery-checks.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2))
