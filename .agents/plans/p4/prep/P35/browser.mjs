import assert from 'node:assert/strict';
import fs from 'node:fs';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {setTimeout as sleep} from 'node:timers/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const scratch = path.resolve(here,'../../../../tmp/p4-prep-p35');
fs.mkdirSync(scratch,{recursive:true});
const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const profile = fs.mkdtempSync(path.join(scratch,'edge-'));
const proc = spawn(process.env.CHROME||edge,['--headless=new','--hide-scrollbars','--disable-gpu',
  '--disable-background-networking','--no-first-run','--no-default-browser-check','--remote-debugging-port=0',
  '--mute-audio','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:'ignore'});
let socket,call;
const deadline=setTimeout(()=>{proc.kill(); process.exit(1)},45000);
try {
  const active=path.join(profile,'DevToolsActivePort');
  for (let i=0;i<100 && !fs.existsSync(active);i++) await sleep(100);
  const port=parseInt(fs.readFileSync(active,'utf8'),10);
  const targets=await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  socket=new WebSocket(targets.find(t=>t.type==='page').webSocketDebuggerUrl);
  await once(socket,'open');
  const pending=new Map();let seq=0;
  const page={
    errors:[],console:[],failedRequests:[],
    async eval(expression){
      const reply=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true,userGesture:true});
      if(reply.exceptionDetails) throw Error(reply.exceptionDetails.exception?.description||reply.exceptionDetails.text);
      return reply.result.value;
    },
    async shot(filename){
      const snap=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});
      fs.writeFileSync(filename,Buffer.from(snap.data,'base64'));
    },
    setViewport(width,height) {return call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false})}
  };
  socket.onmessage=({data})=>{
    const msg=JSON.parse(data);
    if(msg.method==='Runtime.exceptionThrown') page.errors.push(msg.params);
    if(msg.method==='Runtime.consoleAPICalled') page.console.push(msg.params);
    if(msg.method==='Network.loadingFailed') page.failedRequests.push(msg.params);
    const reply=pending.get(msg.id);
    if(!reply) return;
    pending.delete(msg.id);
    if(msg.error) reply.reject(Error(msg.error.message)); else reply.resolve(msg.result);
  };
  call=(method,params={})=>new Promise((resolve,reject)=>{
    pending.set(++seq,{resolve,reject});socket.send(JSON.stringify({id:seq,method,params}));
  });
  await call('Runtime.enable');
  await call('Network.enable');
  await page.setViewport(1080,1130);
  await call('Page.navigate',{url:new URL('index.html',import.meta.url).href});
  for (let i=0;i<160 && !(await page.eval('document.getElementById("save")?.disabled===false'));i++) await sleep(50);
  assert.equal(await page.eval('document.getElementById("save")?.disabled'),false,JSON.stringify(page.errors));
  await page.shot(path.join(here,'preview.png'));
  const results = await page.eval(`(() => {
    const el = id => document.getElementById(id);
    const pixels = id => el(id).toDataURL();
    let checks = 0;
    for (const id of ['sword','mage']) {
      el(id).click();
      for (const button of el('views').children) {
        button.click();
        for (let tone=0;tone<6;tone++) {
          el('tone').selectedIndex = tone; el('tone').dispatchEvent(new Event('change'));
          const old = pixels('before'), dressed = pixels('after');
          if (old === dressed) throw Error(id+' no visible change '+button.textContent+' '+tone);
          el('toggle').click();
          if (pixels('after') !== old) throw Error('restore mismatch');
          el('toggle').click();
          if (pixels('after') !== dressed) throw Error('redress mismatch');
          checks++;
        }
      }
    }
    el('tone').selectedIndex=0; el('views').firstChild.click();
    const was = pixels('after');
    const field=el('colors').querySelectorAll('input')[4];
    field.value = '#5834ef'; field.dispatchEvent(new Event('input'));
    if (pixels('after')===was) throw Error('palette failed');
    el('reset').click();
    if (pixels('after')!==was) throw Error('palette reset failed');
    el('packId').value='BAD NAME'; el('packId').dispatchEvent(new Event('input'));
    let failed=false; try {archive()} catch(e) {failed=true}
    if (!failed) throw Error('invalid ID exported');
    el('packId').value='lilac-orbit';el('packId').dispatchEvent(new Event('input'));
    return checks;
  })()`);
  assert.equal(results,84);
  await page.shot(path.join(here,'summoner.png'));
  for (const name of ['mage','sword']) {
    const bytes = await page.eval(`(async () => { byId('${name}').click(); return Array.from(new Uint8Array(await archive().arrayBuffer())); })()`);
    fs.writeFileSync(path.join(scratch,`${name}.zip`),Buffer.from(bytes));
  }
  const edited=await page.eval(`(async () => {
    const field=byId('colors').querySelectorAll('input')[3];
    const old=byId('after').toDataURL();
    field.value='#288557';field.dispatchEvent(new Event('input'));
    if(byId('after').toDataURL()===old) throw Error('hand-painted patch did not update');
    byId('packId').value='jade-maple';byId('packId').dispatchEvent(new Event('input'));
    const res=Array.from(new Uint8Array(await archive().arrayBuffer()));
    byId('reset').click();
    return res;
  })()`);
  fs.writeFileSync(path.join(scratch,'edited.zip'),Buffer.from(edited));
  await page.eval(`byId('views').children[2].click()`);
  await page.shot(path.join(scratch,'maple.png'));
  await page.eval(`byId('views').children[6].click()`);
  await page.shot(path.join(scratch,'attack.png'));
  await page.setViewport(390,850);
  assert.equal(await page.eval('document.body.scrollWidth<=innerWidth'),true);
  await page.shot(path.join(scratch,'mobile.png'));
  assert.deepEqual(page.errors,[]);
  assert.deepEqual(page.failedRequests,[]);
  assert.deepEqual(page.console.filter(c=>c.type==='error'),[]);
  console.log('file:// OK:',results,'dress / restore / redress cycles, recolor / reset, invalid ID rejected, 2 original ZIP exports and 1 custom patch ZIP, 390 px fit, no page errors');
} finally {
  if(socket?.readyState===1){socket.send(JSON.stringify({id:99999,method:'Browser.close'}));socket.close()}
  else proc.kill();
  clearTimeout(deadline);
}
