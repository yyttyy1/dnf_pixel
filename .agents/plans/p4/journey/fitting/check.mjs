// node check.mjs [Edge path] — direct file:// smoke test with isolated browser profile.
import {spawn} from 'node:child_process';
import {mkdirSync,mkdtempSync,writeFileSync,readFileSync,existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {join} from 'node:path';
import {once} from 'node:events';
import assert from 'node:assert/strict';
const tmp=fileURLToPath(new URL('../../../../tmp/p4-fitting/',import.meta.url));
mkdirSync(tmp,{recursive:true});
const profile=mkdtempSync(join(tmp,'edge-'));
const exe=process.argv[2]||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const edge=spawn(exe,['--headless=new','--hide-scrollbars','--disable-gpu','--disable-background-networking','--no-first-run',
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
  const resize=(width,height)=>call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});
  async function open(page){
    const url=new URL(page,import.meta.url).href;
    await call('Page.navigate',{url});
    for(let i=0;i<120;i++){
      if(await run(`location.href===${JSON.stringify(url)} && document.getElementById('notice')?.hidden`)) return;
      await new Promise(r=>setTimeout(r,50));
    }
    throw Error(await run('document.body.innerText'));
  }
  async function shot(name){
    assert.ok(await run('document.documentElement.scrollWidth <= document.documentElement.clientWidth'));
    const snap=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});
    writeFileSync(join(tmp,name+'.png'),Buffer.from(snap.data,'base64'));
  }
  const errors=[];
  sock.addEventListener('message',({data})=>{
    const m=JSON.parse(data);
    if(m.method==='Runtime.exceptionThrown'||m.method==='Runtime.consoleAPICalled'&&m.params.type==='error') errors.push(m.params);
  });
  await call('Runtime.enable');
  await resize(1280,764);
  await open('index.html');
  await shot('player');
  await resize(375,850);
  await shot('small');
  assert.equal(await run(`document.querySelectorAll('input,a,#play,#prev,#next,#seek,#slow,#moves,#contact,#detail,#layers,#face').length`),0);
  assert.equal(await run(`/开发|GM|分层|慢放|动作|握点|横斩|跑步|走路|命中|逐帧|调试/.test(document.body.innerText)`),false);
  assert.ok(await run(`!!document.querySelector('h2 + #tones') && !window.J47 && !window.actions`));
  const checkPlayer=()=>{
    const must=(ok,what)=>{if(!ok) throw Error(what);};
    const pick=(id,item)=>el(id).querySelector(`[data-id="${item}"]`).click();
    const png=()=>hero.toDataURL();
    let count=0;
    for(const [role,p,q] of [['swordsman','J53','J58'],['summoner','J48','J54']]){
      pick('actors',role);
      must(actor.angle===0&&actor.tone==='original'&&actor.action==='idle','startup');
      const i=actor.frame, t=actor.elapsed;
      const directions=new Set();
      for(const view of ['diagonal','right','back','left','front']){
        const f=clip.frames[i];
        must(clip.pack===(view==='diagonal'?p:q)&&(f.view??'diagonal')===view,view);
        pick('tones','original');
        directions.add(png());
        const before=ctx.getImageData(0,0,256,192).data;
        const tones=new Set();
        for(const tone of ['original','porcelain','peach','honey','bronze','chestnut']){
          pick('tones',tone);
          tones.add(png());
          const after=ctx.getImageData(0,0,256,192).data;
          for(let j=3;j<before.length;j+=4) must(before[j]===after[j],'alpha');
          count++;
        }
        must(tones.size===6,role+view+' tones');
        const weapons=new Set();
        for(const b of el('weapons').children){b.click();weapons.add(png());}
        must(weapons.size===5 && actor.weapon==='none','weapon / empty');
        el('weapons').children[3].click();
        if(role==='swordsman'){
          const short=png();pick('sleeves','sleeve');must(short!==png(),'shirt');pick('sleeves','base');
        }
        el('right').click();
        must(actor.frame===i && actor.elapsed===t,'phase');
      }
      must(directions.size===5&&actor.angle===0,'five views');
      el('left').click();must(actor.angle===4,'reverse');
      if(role==='swordsman'){pick('weapons','none');pick('sleeves','sleeve');}
      else {pick('tones','honey');pick('weapons','tempered_staff');el('right').click();}
    }
    pick('actors','swordsman');
    must(actor.angle===4&&actor.weapon==='none'&&actor.sleeve==='sleeve'&&actor.tone==='chestnut','sword state');
    pick('actors','summoner');
    must(actor.angle===0&&actor.weapon==='tempered_staff'&&actor.tone==='honey'&&el('dress').hidden,'mage state');
    return count;
  };
  assert.equal(await run(`(${checkPlayer})()`),60);
  await resize(320,720);
  await shot('mage-mobile');
  await resize(1280,764);
  await shot('summoner');
  await run(`el('actors').firstChild.click();el('right').click();el('right').click();el('weapons').children[2].click();0`);
  await shot('sword-profile');
  await resize(1280,830);
  await open('gm.html');
  await shot('gm');
  const checkGM=()=>{
    const must=(ok,what)=>{if(!ok) throw Error(what);};
    const click=id=>el(id).click();
    const pick=(id,item)=>el(id).querySelector(`[data-id="${item}"]`).click();
    const png=()=>hero.toDataURL();
    const hit=png();
    must(hero.dataset.frame==='x249' && !running,'hit');
    const grip=el('detail').toDataURL();
    click('next');must(png()!==hit && grip!==el('detail').toDataURL(),'step and grip');
    click('prev');must(png()===hit,'reverse');
    click('face');must(png()!==hit && actor.elapsed===249,'flip');
    click('face');pick('layers','body');const unarmed=png();
    pick('layers','weapon');const held=png();
    must(held!==hit && held!==unarmed && hit!==unarmed,'layers');
    pick('weapons','none');must(!ctx.getImageData(0,0,256,192).data.some(Boolean),'empty');
    pick('layers','all');must(png()===unarmed,'empty and body');
    pick('weapons','gatebreaker_edge');pick('tones','bronze');must(png()!==hit,'tone');
    el('seek').value=0;el('seek').dispatchEvent(new Event('input'));
    must(actor.elapsed===0,'seek');click('contact');must(actor.elapsed===249,'jump');
    pick('moves','idle');click('next');click('face');must(actor.elapsed===700 && clip.pack==='J58','standing');
    pick('actors','summoner');pick('moves','walk');click('next');click('face');
    must(actor.elapsed===100&&clip.frames[1].side===-1,'walk');
    pick('moves','run');must(clip.frames[0].action==='run','run');
    pick('moves','idle');click('slow');click('play');
    must(running && speed===.25,'slow');
    return last;
  };
  const start=await run(`(${checkGM})()`);
  await run(`new Promise(resolve => setTimeout(resolve,600))`);
  assert.ok(await run(`actor.frame>0 && Math.abs(actor.elapsed-(last-${start})/4)<1`));
  await run(`el('play').click();el('face').click();0`);
  await resize(375,825);await shot('gm-small');
  assert.deepEqual(errors,[]);
  console.log('PASS file:// player: 2 actors x 5 views x 6 tones, 5 weapons, independent state and phase; GM, 320/375/1280 px, no script errors');
}finally{
  if(sock?.readyState===WebSocket.OPEN){sock.send(JSON.stringify({id:9999,method:'Browser.close'}));sock.close();}
  clearTimeout(limit);
}
