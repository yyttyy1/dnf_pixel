// Optional offline acceptance: local file, fresh profile under .agents/tmp/m4-sfx-demo, no audio hardware needed.
import {spawn} from 'node:child_process';
import {mkdirSync,mkdtempSync,writeFileSync,readFileSync,existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {join} from 'node:path';
import {once} from 'node:events';
import assert from 'node:assert/strict';
const tmp=fileURLToPath(new URL('../../../tmp/m4-sfx-demo/',import.meta.url));
mkdirSync(tmp,{recursive:true});
const profile=mkdtempSync(join(tmp,'edge-'));
const exe=process.argv[2]||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const edge=spawn(exe,['--headless=new','--disable-gpu','--disable-background-networking','--no-first-run',
  '--no-default-browser-check','--remote-debugging-port=0','--mute-audio','--user-data-dir='+profile,'about:blank'],
  {windowsHide:true,stdio:['ignore','ignore','pipe']});
let sock;
const limit=setTimeout(()=>{edge.kill();process.exit(1)},45000);
try{
  const active=join(profile,'DevToolsActivePort');edge.stderr.resume();
  for(let i=0;i<90&&!existsSync(active);i++)await new Promise(r=>setTimeout(r,100));
  const endpoint='http://127.0.0.1:'+parseInt(readFileSync(active,'utf8'),10);
  const list=await (await fetch(endpoint+'/json/list')).json();
  sock=new WebSocket(list.find(t=>t.type==='page').webSocketDebuggerUrl);
  await once(sock,'open');
  let id=0;
  const waits=new Map();
  sock.onmessage=({data})=>{
    const m=JSON.parse(data);if(!waits.has(m.id))return;
    const [ok,no]=waits.get(m.id); waits.delete(m.id);if(m.error)no(Error(m.error.message));else ok(m.result);
  };
  const call=(method,params={})=>new Promise((ok,no)=>{waits.set(++id,[ok,no]);sock.send(JSON.stringify({id,method,params}));});
  async function run(expression){
    const r=await call('Runtime.evaluate',{expression,userGesture:true,awaitPromise:true,returnByValue:true});
    if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);
    return r.result.value;
  }
  const resize=width=>call('Emulation.setDeviceMetricsOverride',{width,height:860,deviceScaleFactor:1,mobile:false});
  await resize(1300);
  await call('Page.navigate',{url:new URL('index.html',import.meta.url).href});
  for(let i=0;i<40;i++) {
    if(await run(`!!document.querySelector('.item')`))break;
    await new Promise(r=>setTimeout(r,75));
  }
  const result={};
  for(const w of [1300,375]){
    await resize(w);
    const width=await run('document.documentElement.scrollWidth');assert.equal(width,await run('document.documentElement.clientWidth'));
    const png=await call('Page.captureScreenshot',{format:'png'});
    writeFileSync(join(tmp,`desktop-${w}.png`),Buffer.from(png.data,'base64'));
    result['width'+w]=width;
  }
  const clips=await run(`(async()=>{
    const ids=[];
    for(const button of document.querySelectorAll('.item')) {
      button.click();const audio=current.audio;
      await new Promise((ok,no)=>{audio.onplaying=ok;audio.onerror=()=>no(Error(button.dataset.id))});
      const c=[...data.examples,...data.cues].find(x=>x.id===button.dataset.id);
      if(Math.abs(audio.duration*1000-c.ms)>1)throw Error(c.id);
      ids.push(c.id);
    }
    $('stop').click();if(current!==null)throw Error('stop');
    return ids;
  })()`);
  assert.equal(new Set(clips).size,48);result.playing=clips.length;
  result.search=await run(`$('find').value='rift_flash';refresh();$('tiles').firstChild.dataset.id`);
  assert.equal(result.search,'WarningFlash');
  result.muted=await run(`$('volume').value=0;$('volume').dispatchEvent(new Event('input'));$('mix').firstChild.click();current===null`);
  assert.equal(result.muted,true);
  writeFileSync(join(tmp,'browser.json'),JSON.stringify(result,null,2));console.log(result);
}finally{
  if(sock?.readyState===WebSocket.OPEN){sock.send(JSON.stringify({id:9999,method:'Browser.close'}));sock.close();}
  clearTimeout(limit);
}
