// Node >=22. File URL regression: all controls usable while paused; no phase jump on swap.
import assert from 'node:assert/strict';
import { mkdirSync, existsSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { join } from 'node:path';
import { setTimeout as pause } from 'node:timers/promises';

const pageUrl = new URL('../index.html',import.meta.url);
const tmp = new URL('../../../../../tmp/p4-j48/',import.meta.url);
mkdirSync(tmp,{recursive:true});
const exe=process.env.CHROME || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const profile=mkdtempSync(join(fileURLToPath(tmp),'edge-'));
const edge=spawn(exe,['--headless=new','--disable-gpu','--no-first-run','--disable-background-networking',
  '--no-default-browser-check','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],
  {windowsHide:true,stdio:'ignore'});
let socket,call;
const timeout=setTimeout(()=>{edge.kill();process.exit(1)},30000);
try {
  const active=join(profile,'DevToolsActivePort');
  for(let i=0;i<100&&!existsSync(active);i++)await pause(100);
  const port=parseInt(readFileSync(active,'utf8'),10);
  const pages=await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  socket=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);
  await once(socket,'open');
  let id=0;
  const pending=new Map(),errors=[],failedRequests=[];
  socket.onmessage=({data})=>{
    const m=JSON.parse(data);
    if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text);
    if(m.method==='Network.loadingFailed')failedRequests.push(m.params.errorText);
    if(!pending.has(m.id))return;
    const [resolve,reject]=pending.get(m.id);pending.delete(m.id);
    if(m.error)reject(Error(m.error.message));else resolve(m.result);
  };
  call=(method,params={})=>new Promise((resolve,reject)=>{
    pending.set(++id,[resolve,reject]);socket.send(JSON.stringify({id,method,params}));
  });
  const page={errors,failedRequests,
    async eval(expression){
      const r=await call('Runtime.evaluate',{expression,returnByValue:true});
      if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);
      return r.result.value;
    },
    async waitFor(test){for(let i=0;i<100;i++){if(await this.eval(test))return;await pause(50)}throw Error(test)},
    async shot(file){const png=await call('Page.captureScreenshot');writeFileSync(file,Buffer.from(png.data,'base64'))}
  };
  await call('Runtime.enable');await call('Network.enable');
  await call('Emulation.setDeviceMetricsOverride',{width:1100,height:740,deviceScaleFactor:1,mobile:false});
  await call('Page.navigate',{url:pageUrl.href});
  await page.waitFor("document.querySelectorAll('#items button').length === 5");
  await page.waitFor("Number(document.getElementById('seek').value)>0");
  const report=await page.eval(`(()=>{
    $('play').click();
    const marks=[];
    for(const a of $('action').querySelectorAll('button')){
      a.click();
      for(const d of $('side').querySelectorAll('button')){
        d.click(); $('seek').value=3; $('seek').dispatchEvent(new Event('input'));
        for(const b of $('items').querySelectorAll('button')){
          b.click();
          if(playing||$('seek').value!=='3'||state.items!==b.value||state.action!==a.value||state.side!==Number(d.value))
            throw Error('Swap changed pose: '+last);
          marks.push(last);
        }
      }
    }
    $('items').querySelectorAll('button')[2].click();
    return {protocol:location.protocol,poses:new Set(marks).size,pngs:images.size};
  })()`);
  assert.equal(report.protocol,'file:');assert.equal(report.poses,30);
  await page.shot(fileURLToPath(new URL('preview.png',tmp)));
  await page.eval("$('play').click()");
  await page.waitFor("document.getElementById('seek').value!=='3'");
  assert.deepEqual(page.errors,[]);assert.deepEqual(page.failedRequests,[]);
  console.log({...report,errors:page.errors.length,failed:page.failedRequests.length});
} finally {
  if(call)await call('Browser.close');else edge.kill();
  socket?.close();clearTimeout(timeout);
}
