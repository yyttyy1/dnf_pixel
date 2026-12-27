// Browser transport adapted from P35/browser.mjs; real offline page, no server.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {setTimeout as sleep} from 'node:timers/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const scratch = path.resolve(here,'../../../../tmp/p4-prep-p66');
fs.mkdirSync(scratch,{recursive:true});
const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const profile = fs.mkdtempSync(path.join(scratch,'edge-'));
const proc = spawn(process.env.CHROME||edge,['--headless=new','--hide-scrollbars','--disable-gpu',
  '--disable-background-networking','--no-first-run','--no-default-browser-check','--remote-debugging-port=0',
  '--mute-audio','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:'ignore'});
let socket,call;
const deadline=setTimeout(()=>{proc.kill(); process.exit(1)},55000);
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
  await page.setViewport(1180,940);
  await call('Page.navigate',{url:new URL('index.html',import.meta.url).href});
  for(let i=0;i<100 && !(await page.eval('document.getElementById("save")?.disabled===false'));i++) await sleep(70);
  assert.equal(await page.eval('document.getElementById("save")?.disabled'),false,
    JSON.stringify([page.errors,await page.eval('document.getElementById("message")?.innerText')]));
  await page.shot(path.join(here,'preview.png'));
  await page.eval(`el('guard').click();choose('festival');el('festival').value=scene.paper_kite?'paper_kite':'';layers();render()`);
  await page.shot(path.join(here,'protected.png'));
  const checks=await page.eval(`(() => {
    const expect=(ok,label)=>{if(!ok) throw Error(label)};
    el('guard').click();
    const image=()=>new Uint32Array(stage.getContext('2d').getImageData(0,0,1536,864).data.buffer);
    const owner=new Uint8Array(1536*864);
    slots.forEach(({x,y},i)=>{for(let row=0;row<32;row++) owner.fill(i+1,(y+row)*1536+x,(y+row)*1536+x+64)});
    let count=0;
    const festivals=[...el('festival').options].filter(o=>!o.disabled);
    for(let c=0;c<4;c++) for(let r=0;r<3;r++) for(const h of [false,true]) for(const f of festivals){
      el('chapter').selectedIndex=c;el('route').selectedIndex=r;el('hidden').checked=h;el('festival').value=f.value;
      el('festival').dispatchEvent(new Event('change'));
      const mod=image();el('toggle').click();const base=image();el('toggle').click();const again=image();
      const changed=new Set();
      for(let i=0;i<mod.length;i++){
        if(mod[i]!==again[i]) throw Error('restore '+i);
        if(mod[i]!==base[i]) changed.add(owner[i]);
      }
      expect(!changed.has(0) && changed.size===(f.value?4:3) && changed.has(4)===!!f.value,'protected mismatch '+[...changed]);
      count++;
    }
    return count;
  })()`);
  const write=async (name,code='')=>{
    const data=await page.eval(`(async()=>{${code};return Array.from(new Uint8Array(await archive().arrayBuffer()))})()`);
    fs.writeFileSync(path.join(scratch,name+'.zip'),Buffer.from(data));
  };
  await write('original');
  await write('custom',`choose('sign');el('include').click();choose('roof');
    el('packId').value='river-silk';el('packName').value='月河锦';
    const field=el('colors').firstChild;field.value='#4455aa';field.dispatchEvent(new Event('input'))`);
  const invalid=await page.eval(`(async()=>{
    let count=0;
    const reject=()=>{try{archive()}catch{count++;return}throw Error('invalid ZIP accepted')};
    for(const id of ['','A','com1','nul','../here','a'.repeat(49)]){el('packId').value=id;reject()}
    el('packId').value='silk';
    for(const name of ['',' 霞','雨>','霞'+String.fromCharCode(8204),'鲤'.repeat(33)]){el('packName').value=name;reject()}
    el('packName').value='云锦';
    el('reset').click();if(!drafts.roof.original||drafts.roof.colors.size) throw Error('reset');
    for(const {slot} of slots){choose(slot);if(el('include').checked) el('include').click()}
    reject();choose('paving');
    const base=drafts.paving;
    const broken=bytes(town.tiles.sign);broken[48]^=127;
    for(const data of [broken,new Uint8Array(1048577),bytes(canvas(8,4).toDataURL().split(',')[1]),
                       bytes(canvas(64,32).toDataURL().split(',')[1])]){
      await importTile(new File([data],'bad.png',{type:'image/png'}));
      if(drafts.paving!==base||!el('message').textContent.includes('失败'))throw Error('import rollback');
      count++;
    }
    await importTile(new File([bytes(town.tiles.roof)],'art.png',{type:'image/png'}));
    if(drafts.paving===base || !drafts.paving.included) throw Error('custom PNG failed');
    return count;
  })()`);
  await write('imported');
  await page.setViewport(390,850);
  assert.equal(await page.eval('document.body.scrollWidth<=innerWidth'),true);
  await page.shot(path.join(scratch,'mobile.png'));
  assert.deepEqual(page.errors,[]);
  assert.deepEqual(page.failedRequests,[]);
  assert.deepEqual(page.console.filter(c=>c.type==='error'),[]);
  console.log('Edge file://',checks,'protected full-frame comparisons + restore cycles;',invalid,'rejections; import/recolor/reset, 3 ZIPs, 390px fit, 0 page errors');
} finally {
  if(socket?.readyState===1){socket.send(JSON.stringify({id:99999,method:'Browser.close'}));socket.close()}
  else proc.kill();
  clearTimeout(deadline);
}
