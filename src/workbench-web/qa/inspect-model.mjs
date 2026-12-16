import {browser,sleep} from './browser.mjs';
const b=await browser();try{
 await b.send('Emulation.setDeviceMetricsOverride',{width:1512,height:982,deviceScaleFactor:1,mobile:false});
 const origin=await b.evaluate('performance.timeOrigin');await b.send('Page.navigate',{url:'http://127.0.0.1:4174/?revision=model-controls#model'});await b.until(`performance.timeOrigin!==${origin}&&Boolean(window.__lab?.scene)`);
 await b.evaluate('localStorage.removeItem("isimpa-lab-v2-panels");__lab.store.reset()');await sleep(350);await b.screenshot('model-controls-initial');
 console.log(await b.evaluate('({title:document.title,volume:document.querySelector("[data-testid=project-volume]")?.textContent,errors:document.querySelector(".viewport-error")?.textContent,overflow:document.documentElement.scrollWidth>innerWidth})'));
 await b.evaluate('__lab.action("room")');await sleep(200);await b.screenshot('model-room-panel');console.log('exceptions',b.errors);
}finally{b.close()}
