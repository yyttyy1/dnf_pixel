// Read the local preview only. The Edge profile and screenshots stay in P11 scratch.
import {mkdirSync,mkdtempSync,readFileSync,existsSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {join} from 'node:path';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {setTimeout as pause} from 'node:timers/promises';
import assert from 'node:assert/strict';

const tmp=fileURLToPath(new URL('../../../../../tmp/p4-prep-p11/',import.meta.url));
mkdirSync(tmp,{recursive:true});
const profile=mkdtempSync(join(tmp,'edge-'));
const edge=spawn(process.env.CHROME||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  ['--headless=new','--disable-gpu','--no-first-run','--disable-background-networking',
   '--no-default-browser-check','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],
  {windowsHide:true,stdio:'ignore'});
const timer=setTimeout(()=>{edge.kill();process.exit(1)},30000);
let socket,call;
try {
  const active=join(profile,'DevToolsActivePort');
  for(let i=0;i<100&&!existsSync(active);i++)await pause(100);
  const port=parseInt(readFileSync(active,'utf8'),10);
  const pages=await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  socket=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);
  await once(socket,'open');
  const pending=new Map(),errors=[];
  let id=0;
  socket.onmessage=({data})=>{
    const m=JSON.parse(data);
    if(['Runtime.exceptionThrown','Network.loadingFailed'].includes(m.method))errors.push(m.params);
    if(!pending.has(m.id))return;
    const [resolve,reject]=pending.get(m.id);pending.delete(m.id);
    if(m.error)reject(Error(m.error.message));else resolve(m.result);
  };
  call=(method,params={})=>new Promise((resolve,reject)=>{
    pending.set(++id,[resolve,reject]);socket.send(JSON.stringify({id,method,params}));
  });
  async function run(expression){
    const r=await call('Runtime.evaluate',{expression,returnByValue:true});
    if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);
    return r.result.value;
  }
  await call('Runtime.enable');await call('Network.enable');
  await call('Emulation.setDeviceMetricsOverride',{width:1080,height:890,deviceScaleFactor:1,mobile:false});
  await call('Page.navigate',{url:new URL('../index.html',import.meta.url).href});
  for(let i=0;i<60;i++){
    if(await run("Boolean(document.getElementById('frame')?.textContent)"))break;
    await pause(50);
  }
  const report=await run(`(()=>{
    $('play').click();let poses=0;
    const set=(id,value)=>{$(id).value=value;$(id).dispatchEvent(new Event('change'))};
    for(const a of $('action').options){
      set('action',a.value);$('seek').value=3;$('seek').dispatchEvent(new Event('input'));
      for(const d of $('side').options){
        set('side',d.value);const renders=new Set();
        for(const b of $('weapon').options){
          set('weapon',b.value);
          if(playing||tick!==3)throw Error('Pose clock drift');
          renders.add($('native').toDataURL());poses++;
        }
        if(renders.size!==5)throw Error('Gear not visible');
      }
    }
    const skins=new Set();
    for(const c of $('tone').options){set('tone',c.value);skins.add($('native').toDataURL())}
    set('weapon','tempered_staff');$('next').click();if(ordinal!==1)throw Error('Step');
    $('prev').click();if(ordinal!==0)throw Error('Reverse');
    $('markers').click();$('slow').click();
    return {protocol:location.protocol,poses,skins:skins.size,rate:speed};
  })()`);
  assert.deepEqual(report,{protocol:'file:',poses:180,skins:6,rate:.25});
  const png=await call('Page.captureScreenshot');
  writeFileSync(join(tmp,'review.png'),Buffer.from(png.data,'base64'));
  await run("$('play').click()");await pause(160);assert(await run('tick>0'));
  assert.deepEqual(errors,[]);
  console.log(report);
}finally{
  if(call)await call('Browser.close');else edge.kill();
  socket?.close();clearTimeout(timer);
}
