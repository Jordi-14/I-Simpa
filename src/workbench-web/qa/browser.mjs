import fs from 'node:fs/promises';
export const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
export async function browser(tabId){
 const tabs=await(await fetch('http://127.0.0.1:'+(process.env.ISIMPA_QA_CDP_PORT||'9318')+'/json/list',{signal:AbortSignal.timeout(10000)})).json();const ws=new WebSocket((tabs.find(t=>t.type==='page'&&(tabId?t.id===tabId:!t.url.startsWith('about:')&&!t.url.startsWith('chrome:')))||tabs.find(t=>t.type==='page')).webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true})});let seq=0;const pending=new Map(),errors=[];
 const listeners=new Set();
 ws.addEventListener('message',event=>{const message=JSON.parse(event.data);if(message.id){const job=pending.get(message.id);if(!job)return;pending.delete(message.id);clearTimeout(job.timer);message.error?job.reject(message.error):job.resolve(message.result)}else{if(message.method==='Runtime.exceptionThrown')errors.push(message.params.exceptionDetails.exception?.description||message.params.exceptionDetails.text);for(const listener of listeners)listener(message)}});
 const send=(method,params={})=>new Promise((resolve,reject)=>{const id=++seq;const timer=setTimeout(()=>{pending.delete(id);reject(Error('CDP timeout: '+method))},30000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}))});
 const evaluate=async expression=>{const result=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true,userGesture:true});if(result.exceptionDetails)throw Error(result.exceptionDetails.exception?.description||result.exceptionDetails.text);return result.result.value};
 const until=async(expression,timeout=12000)=>{const end=Date.now()+timeout;while(Date.now()<end){try{if(await evaluate(expression))return}catch{}await sleep(100)}throw Error('Timed out: '+expression)};
 const screenshot=async name=>{const result=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile('qa/'+name+'.png',Buffer.from(result.data,'base64'))};
 const click=async selector=>{await evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});if(typeof e.click==='function')e.click();else e.dispatchEvent(new MouseEvent('click',{bubbles:true}))})()`);await sleep(80)};
 const fill=async(selector,value)=>{await evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});e.focus();Object.getOwnPropertyDescriptor(e.tagName==='TEXTAREA'?HTMLTextAreaElement.prototype:HTMLInputElement.prototype,'value').set.call(e,${JSON.stringify(String(value))});e.dispatchEvent(new Event('input',{bubbles:true}));})()`);await sleep(60)};
 const select=async(selector,value)=>{await evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});e.value=${JSON.stringify(value)};e.dispatchEvent(new Event('change',{bubbles:true}));})()`);await sleep(90)};
 const key=async(key,code=key,modifiers=0)=>{await send('Input.dispatchKeyEvent',{type:'keyDown',key,code,modifiers,windowsVirtualKeyCode:key==='Enter'?13:key==='Escape'?27:undefined,nativeVirtualKeyCode:key==='Enter'?36:undefined,text:key==='Enter'?'\r':undefined,unmodifiedText:key==='Enter'?'\r':undefined});await send('Input.dispatchKeyEvent',{type:'keyUp',key,code,modifiers});await sleep(80)};
 const mouse=async(x,y,button='left',modifiers=0)=>{await send('Input.dispatchMouseEvent',{type:'mouseMoved',x,y});await send('Input.dispatchMouseEvent',{type:'mousePressed',x,y,button,clickCount:1,modifiers});await send('Input.dispatchMouseEvent',{type:'mouseReleased',x,y,button,clickCount:1,modifiers});await sleep(120)};
 let reloading=false;
 // Page.reload can reply before the native beforeunload prompt opens. Handling
 // that prompt immediately after the reply races it and leaves the page paused.
 const reload=async({acceptBeforeUnload=false,timeout=30000}={})=>{
  if(reloading)throw Error('A page reload is already pending');
  reloading=true;let listener,timer;
  try{
   const {frameTree}=await send('Page.getFrameTree');let navigated=false;
   const complete=new Promise((resolve,reject)=>{
    timer=setTimeout(()=>reject(Error('Timed out waiting for page reload')),timeout);
    listener=message=>{
     if(message.method==='Page.javascriptDialogOpening'&&message.params.type==='beforeunload'&&acceptBeforeUnload)
      void send('Page.handleJavaScriptDialog',{accept:true}).catch(reject);
     if(message.method==='Page.frameNavigated'&&!message.params.frame.parentId&&message.params.frame.loaderId!==frameTree.frame.loaderId)navigated=true;
     if(message.method==='Page.loadEventFired'&&navigated)resolve();
    };
    listeners.add(listener);
   });
   complete.catch(()=>{});
   await send('Page.reload',{ignoreCache:true});await complete;
  }finally{clearTimeout(timer);listeners.delete(listener);reloading=false}
 };
 await send('Runtime.enable');await send('Page.enable');await send('Network.setCacheDisabled',{cacheDisabled:true});return {send,evaluate,until,screenshot,click,fill,select,key,mouse,reload,errors,close:()=>ws.close()};
}
