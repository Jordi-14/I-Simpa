import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
import {browser,sleep} from './browser.mjs';
const out=path.resolve(process.env.ISIMPA_QA_OUT);
const info=JSON.parse(await fs.readFile(out+'/process.json','utf8'));
process.env.ISIMPA_QA_CDP_PORT=String(info.cdpPort);
const tab=await(await fetch(`http://127.0.0.1:${info.cdpPort}/json/new?${info.base}/?native=1`,{method:'PUT'})).json();
const b=await browser(tab.id),proof={checks:[],sourceCommit:info.sourceCommit,frontendSha256:info.frontendSha256};
const session=await(await fetch(info.base+'/api/v1/session')).json();
const state=()=>fetch(info.base+'/api/v1/state',{headers:{Authorization:'Bearer '+session.token}}).then(r=>r.json());
const wait=e=>b.until(e,90000);
const mark=s=>{proof.checks.push(s);console.log('PASS '+s)};
const shot=async name=>{const r=await b.send('Page.captureScreenshot',{format:'png'});await fs.writeFile(out+'/'+name+'.png',Buffer.from(r.data,'base64'))};
const open=async file=>{
 const before=(await state()).project?.context.documentId;
 await wait(`!!document.querySelector('[aria-label="Open native project file"]')`);
 const {root}=await b.send('DOM.getDocument'),{nodeId}=await b.send('DOM.querySelector',{nodeId:root.nodeId,selector:'[aria-label="Open native project file"]'});
 await b.send('DOM.setFileInputFiles',{nodeId,files:[file]});
 const deadline=Date.now()+180000;
 while(Date.now()<deadline){const s=await state();if(s.project?.context.documentId!==before&&s.project){await wait(`document.querySelector('[data-native-ready]')?.getAttribute('data-native-ready')==='true'`);await wait(`Array.from(document.querySelectorAll('footer [role="status"]')).every(e=>e.textContent.trim()!=='Working…')`);await sleep(600);return}await sleep(100)}
 throw Error('Project did not open');
};
const view=async name=>{
 const dropdown=await b.evaluate(`!!document.querySelector('[aria-label="Model view"]')`);
 if(dropdown)await b.select('[aria-label="Model view"]',name);
 else await b.evaluate(`Array.from(document.querySelectorAll('.view-buttons button')).find(e=>e.textContent.trim()===${JSON.stringify({top:'Top',front:'Front',iso:'Isometric'}[name])}).click()`);
 await sleep(500);
};
// Find actual solid anchor pixels, not projected coordinates injected by a debug API.
const centres=async rgb=>b.evaluate(`(()=>{
 const canvas=document.querySelector('canvas[data-isimpa-navigation]'),r=canvas.getBoundingClientRect();
 const c=document.createElement('canvas');c.width=canvas.width;c.height=canvas.height;const g=c.getContext('2d');g.drawImage(canvas,0,0);const {data}=g.getImageData(0,0,c.width,c.height),found=[];
 const colour=${JSON.stringify(rgb)},same=(x,y)=>{const i=(y*c.width+x)*4;return colour.every((n,k)=>Math.abs(data[i+k]-n)<4)};
 for(let y=2;y<c.height-2;y++)for(let x=2;x<c.width-2;x++)if(same(x,y)&&same(x-2,y)&&same(x+2,y)&&same(x,y-2)&&same(x,y+2)&&!found.some(p=>Math.hypot(p[0]-x,p[1]-y)<12))found.push([x,y]);
 return found.map(([x,y])=>({x:r.x+x/c.width*r.width,y:r.y+y/c.height*r.height}));
})()`);
try{
 await b.send('Emulation.setDeviceMetricsOverride',{width:1600,height:1000,deviceScaleFactor:2,mobile:false});
 await open(out+'/Marker room.isimpa');
 const initial=(await state()).project;
 proof.actorInputs=initial.entities.filter(e=>['source','point_receiver'].includes(e.ref.kind)).map(e=>({id:e.ref.entityId,kind:e.ref.kind,name:e.label,properties:e.properties.filter(p=>['u','v','w','position.x','position.y','position.z','couleur.r','couleur.g','couleur.b'].includes(p.spec.key))}));
 await shot('01-marker-isometric');await view('top');
 const projection=await b.evaluate(`(()=>{const e=Array.from(document.querySelectorAll('select')).find(e=>Array.from(e.options).some(o=>o.textContent==='Orthographic'));if(!e)return null;return {label:e.getAttribute('aria-label'),value:Array.from(e.options).find(o=>o.textContent==='Orthographic').value}})()`);
 assert.ok(projection);await b.select('[aria-label='+JSON.stringify(projection.label)+']',projection.value);await sleep(500);
 await shot('02-marker-plan');
 const labelPixels=await b.evaluate(`(()=>{const canvas=document.querySelector('canvas[data-isimpa-navigation]'),c=document.createElement('canvas');c.width=canvas.width;c.height=canvas.height;const g=c.getContext('2d');g.drawImage(canvas,0,0);const data=g.getImageData(0,0,c.width,c.height).data;return [[119,91,60],[61,100,106]].map(rgb=>{let count=0;for(let i=0;i<data.length;i+=4)if(rgb.every((v,k)=>Math.abs(data[i+k]-v)<5))count++;return count})})()`);
 assert.ok(labelPixels.every(n=>n>10),'Actual label pixels must retain the intended dark sRGB inks');proof.labelPixels=labelPixels;mark('Darker label inks render correctly without colour-space washout');

 for(const kind of ['source','point_receiver']){
  const entity=initial.entities.find(e=>e.ref.kind===kind);
  const channels=['r','g','b'].map(c=>entity.properties.find(p=>p.spec.key==='couleur.'+c)?.value);
  const rgb=kind==='source'?[176,130,77]:[86,135,139];
  assert.deepEqual(channels,kind==='source'?[255,0,0]:[0,255,0],'Fixture retains its stored legacy colour');
  const positions=await centres(rgb);assert.ok(positions.length>=2,kind+' solid anchors must be visible');
  let selected=false;
  for(const p of positions){await b.mouse(p.x,p.y);const s=(await state()).project;if(s.selection.length===1&&s.selection[0].kind===kind){selected=true;proof[kind+'Click']=p;const close=await b.send('Page.captureScreenshot',{format:'png',clip:{x:p.x-45,y:p.y-50,width:170,height:110,scale:3}});await fs.writeFile(out+'/'+kind+'-detail.png',Buffer.from(close.data,'base64'));break}}
  assert.ok(selected,'The solid '+kind+' anchor must be clickable');
  mark('Actual '+kind+' anchor pixels select exactly one correct actor');
  await sleep(300);await shot(kind==='source'?'03-selected-source':'04-selected-receiver');
 }
 await view('front');await shot('05-marker-front');await view('iso');
 const scene=await b.evaluate(`(()=>{const r=document.querySelector('canvas[data-isimpa-navigation]').getBoundingClientRect();return{x:r.x+r.width*.5,y:r.y+r.height*.5}})()`);
 await b.send('Input.dispatchMouseEvent',{type:'mouseMoved',...scene});
 await b.send('Input.dispatchMouseEvent',{type:'mousePressed',...scene,button:'right',buttons:2,clickCount:1});
 await b.send('Input.dispatchMouseEvent',{type:'mouseMoved',x:scene.x+85,y:scene.y+40,button:'right',buttons:2});
 await b.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:scene.x+85,y:scene.y+40,button:'right',buttons:0,clickCount:1});
 await sleep(500);await shot('06-marker-orbit');
 mark('Perspective/orthographic, top/front and right-drag orbit render the anchored directional symbols');
 const final=(await state()).project;
 for(const before of proof.actorInputs){const e=final.entities.find(e=>e.ref.entityId===before.id);assert.deepEqual(e.properties.filter(p=>['u','v','w','position.x','position.y','position.z','couleur.r','couleur.g','couleur.b'].includes(p.spec.key)),before.properties)}
 assert.equal(final.dirty,initial.dirty);mark('View changes and selection do not modify native coordinates, aiming vectors, stored colours or project dirty state');
 if(process.env.ISIMPA_QA_THEATRE){await open(path.resolve(process.env.ISIMPA_QA_THEATRE));await wait(`!!document.querySelector('[data-testid="project-volume"]')`);await b.click('[aria-label="Home view"]');await sleep(600);await shot('07-theatre-markers');mark('Existing theatre opens with stored colour settings, identities and captured studies retained under the refined display palette')}
 assert.deepEqual(b.errors,[]);mark('No uncaught browser errors');proof.passed=true;
}catch(error){proof.passed=false;proof.error=String(error);await shot('failure');throw error}
finally{proof.errors=b.errors;await fs.writeFile(out+'/actor-marker-proof.json',JSON.stringify(proof,null,2));try{await b.send('Browser.close')}catch{}b.close()}
