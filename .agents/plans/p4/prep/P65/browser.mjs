// CDP harness adapted from P35/browser.mjs.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {setTimeout as sleep} from 'node:timers/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const work = path.resolve(here,'../../../../tmp/p4-prep-p65');
fs.mkdirSync(work,{recursive:true});
const scratch = fs.mkdtempSync(path.join(work,'replay-'));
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
    errors:[],console:[],failedRequests:[],downloads:new Map(),complete:new Set(),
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
    if(msg.method==='Browser.downloadWillBegin') page.downloads.set(msg.params.suggestedFilename,msg.params.guid);
    if(msg.method==='Browser.downloadProgress' && msg.params.state==='completed') page.complete.add(msg.params.guid);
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
  await page.setViewport(1030,1010);
  await call('Page.navigate',{url:new URL('index.html',import.meta.url).href});
  for (let i=0;i<160 && !(await page.eval('document.getElementById("save")?.disabled===false'));i++) await sleep(50);
  assert.equal(await page.eval('document.getElementById("save")?.disabled'),false,JSON.stringify(page.errors));
  await exercise(page);
} finally {
  if(socket?.readyState===1){socket.send(JSON.stringify({id:99999,method:'Browser.close'}));socket.close()}
  else proc.kill();
  clearTimeout(deadline);
}

async function exercise(page) {
  await page.eval('play(false);display(0)');
  await page.shot(path.join(scratch,'preview.png'));
  const checks = await page.eval(`(() => {
    const pic = id=>el(id).toDataURL();
    let count = 0;
    for (const button of el('people').children) {
      button.click();
      for (let n=0;n<24;n++) {
        if (frame!==n) throw Error('frame order');
        const before = pic('before'), after = pic('after');
        if (before===after) throw Error('unchanged frame '+n);
        el('toggle').click();
        if (before!==pic('after')) throw Error('original not restored');
        el('toggle').click();
        if (after!==pic('after')) throw Error('outfit not restored');
        el('next').click(); count++;
      }
    }
    el('prev').click();
    if (frame!==23) throw Error('no wrap');
    el('next').click();
    return count;
  })()`);
  assert.equal(checks,144);
  await call('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:scratch,eventsEnabled:true});
  async function collect(filename,trigger) {
    const target=path.join(scratch,filename);
    await page.eval(trigger);
    const done=()=>page.complete.has(page.downloads.get(filename)) && fs.existsSync(target);
    for(let i=0;i<125 && !done();i++) await sleep(40);
    assert.ok(done(),`${filename}: ${await page.eval('el("message").textContent')}`);
  }
  const ids = await page.eval('residents.map(r=>r.id)');
  assert.deepEqual(ids,['ginkgo-tea','cobalt-forge','lyric-plum','tide-glass','wisteria-letter','rowan-guard']);
  for (const [i,id] of ids.entries()) {
    await collect(id+'.zip',`el('people').children[${i}].click();el('save').click()`);
  }
  await page.eval(`el('people').firstChild.click(); el('custom').open=true`);
  await collect('03B-idle.png',`el('template').click()`);
  await collect('03B-art.png',`el('sheet').click()`);
  await page.eval(`(() => {
    const was=el('after').toDataURL();
    const field=el('colors').querySelectorAll('input')[3];
    field.value='#6942e0'; field.dispatchEvent(new Event('input'));
    const edited=el('after').toDataURL();
    if (edited===was) throw Error('no color change');
    el('people').lastChild.click(); el('people').firstChild.click();
    if(el('after').toDataURL()!==edited) throw Error('draft lost');
    el('reset').click();
    if(el('after').toDataURL()!==was) throw Error('reset failed');
    for (const id of ['../tray','COM1','lpt0','nul','', 'a'.repeat(49)]) {
      let stopped=false;
      try {archive({...selected,id})} catch (err) {stopped=err.message.includes('编号')}
      if (!stopped) throw Error('bad id accepted');
    }
    for (const name of ['','<a>', ' a', 'a\\u200d', 'a'.repeat(33)]) {
      let stopped=false;
      try {archive({...selected,name})} catch (err) {stopped=err.message.includes('名称')}
      if (!stopped) throw Error('bad title accepted');
    }
  })()`);
  await page.setViewport(390,930);
  assert.equal(await page.eval('document.body.scrollWidth<=innerWidth'),true);
  await page.shot(path.join(scratch,'mobile.png'));
  // Use a real file input and exercise a last-frame mask violation before exporting.
  await page.eval(`(async () => {
    const load=async(blob)=>{
      const dt=new DataTransfer();
      dt.items.add(new File([blob],'art.png',{type:'image/png'}));
      el('upload').files=dt.files;
      await el('upload').onchange({target:el('upload')});
    };
    const sheet=canvas(WIDTH,W), ctx=sheet.getContext('2d');
    const png=()=>new Promise(resolve=>sheet.toBlob(resolve,'image/png'));
    ctx.drawImage(selected.original,0,0);
    ctx.fillStyle='#5c68c8';ctx.fillRect(29,18,1,1);
    await load(await png());
    if(!selected.custom) throw Error('valid custom import failed');
    const last=selected.custom;
    ctx.fillRect(WIDTH-1,0,1,1);
    await load(await png());
    if(selected.custom!==last || !el('message').textContent.includes('f23.png')) throw Error('bad alpha');
    for (const file of [new Blob([bytes(residents[1].png)]),new Blob([new Uint8Array(1024*1024+1)]),new Blob(['invalid'])]) {
      await load(file);
      if(selected.custom!==last || !el('message').classList.contains('error')) throw Error('bad import accepted');
    }
    for(const [key,value] of [['packId','blue-tea'],['packName','蓝茶']]) {
      el(key).value=value; el(key).dispatchEvent(new Event('input'));
    }
  })()`);
  await collect('blue-tea.zip',`el('toggle').click();el('export').click()`);
  assert.equal(await page.eval(`el('reset').click(); !selected.custom && fitted`),true);
  assert.deepEqual(page.errors,[]);
  assert.deepEqual(page.failedRequests,[]);
  assert.deepEqual(page.console.filter(c=>c.type==='error'),[]);
  console.log(scratch);
}
