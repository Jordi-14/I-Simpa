"""Serial test driver for the compile-time-only AppKit QA channel."""
import json,os,time,uuid,fcntl
from pathlib import Path

FOLDER=Path(os.environ.get('ISIMPA_QA_CHANNEL',Path(__file__).resolve().parents[2]/'build/desktop-qualification-20261214/controls'))
FOLDER.mkdir(parents=True,exist_ok=True)

def command(op,timeout=300,**args):
    with (FOLDER/'.channel.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('Another native QA request is active; use this channel serially')
        return _command(op,timeout,**args)

def _command(op,timeout,**args):
    identifier=uuid.uuid4().hex
    target=FOLDER/(identifier+'.json')
    request=FOLDER/'request.tmp'
    request.write_text(json.dumps({'id':identifier,'op':op,**args}))
    request.replace(FOLDER/'request.json')
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if target.exists():
            reply=json.loads(target.read_text())
            if not reply.get('ok'):raise RuntimeError(reply)
            return reply.get('value',reply)
        time.sleep(.05)
    raise TimeoutError(op)

def js(script,**kwargs):return command('eval',script=script,**kwargs)

def wait(expression,timeout=180):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if js('return '+expression):return
        time.sleep(.15)
    raise TimeoutError(expression)

def press(expression):
    wait('(()=>{const e='+expression+';return !!e&&!e.matches(":disabled")})()')
    return js('const e='+expression+';e.scrollIntoView({block:"center"});const r=e.getBoundingClientRect(),h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);if(!(e===h||e.contains(h)))throw Error("Covered control");e.click();return true')

def click(selector):return press('document.querySelector('+json.dumps(selector)+')')
def text(selector,label):return press('Array.from(document.querySelectorAll('+json.dumps(selector)+')).find(e=>e.textContent.trim()==='+json.dumps(label)+')')
def fill(selector,value):return js('const e=document.querySelector('+json.dumps(selector)+');Object.getOwnPropertyDescriptor(e.tagName==="TEXTAREA"?HTMLTextAreaElement.prototype:HTMLInputElement.prototype,"value").set.call(e,'+json.dumps(str(value))+');e.dispatchEvent(new Event("input",{bubbles:true}));return true')
def state():return js("const s=await(await fetch('/api/v1/session')).json();return await(await fetch('/api/v1/state',{headers:{Authorization:'Bearer '+s.token}})).json()")

if __name__=='__main__':
    import sys
    print(json.dumps(command(sys.argv[1] if len(sys.argv)>1 else 'info',**(json.loads(sys.argv[2]) if len(sys.argv)>2 else {})),indent=2))
