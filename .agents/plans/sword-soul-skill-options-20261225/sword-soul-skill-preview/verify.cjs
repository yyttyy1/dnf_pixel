'use strict';
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url'), {createHash}=require('node:crypto');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,
  path.join(require('node:os').homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node')]}));
const out=path.resolve(__dirname,'../../../tmp/sword-soul-skill-preview');
const index=path.join(__dirname,'index.html'), href=pathToFileURL(index).href;
const hash=file=>createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const inputs=JSON.parse(fs.readFileSync(path.join(out,'inputs.json')));
const source=JSON.parse(fs.readFileSync(path.join(__dirname,'candidates.json')));
const active=source.candidates.filter(s=>s.phases);
const sourceHash=hash(index);
function checkFiles(){
  assert.equal(hash(index),sourceHash);
  for (const [name,sha] of Object.entries(inputs))assert.equal(hash(path.join(__dirname,'..',name)),sha,name);
  for (const name of ['candidates.json','index.html'])assert.equal(hash(path.join(__dirname,name)),hash(path.join(out,name)));
}
const errors=[], requests=[];
async function pageFor(browser,width,device=true){
  const page=await browser.newPage({viewport:{width,height:width<500?850:990},offline:true,reducedMotion:'no-preference'});
  page.setDefaultTimeout(4500);
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>{if (!r.url().startsWith(href))requests.push(r.url());});
  await page.addInitScript(device=>{
    // Observe the real mount/destroy and Web Audio calls without replacing rendering or the clock.
    window.tracker={live:new Map(),mounted:0,destroyed:0,voices:0,contexts:[],failed:0};
    const log=window.tracker;
    Object.defineProperty(window,'SwordPreview',{configurable:true,set(api){
      Object.defineProperty(window,'SwordPreview',{value:{mount(stage,opts){
        const p=api.mount(stage,opts);
        log.live.set(stage.id,p);log.mounted++;
        return {...p,destroy(){p.destroy();log.destroyed++;log.live.delete(stage.id);}};
      }}});
    }});
    if(device){
      window.AudioContext=class extends window.AudioContext{
        constructor(){super();log.contexts.push(this);}
        createBufferSource(){
          const voice=super.createBufferSource(), start=voice.start.bind(voice);
          voice.start=(...a)=>{start(...a);log.voices++;}; return voice;
        }
      };
    }else{
      window.AudioContext=class{constructor(){log.failed++;throw new DOMException('No audio device','NotSupportedError');}};
    }
    window.overflow=()=>[...document.querySelectorAll('html,.stage,.card,.stage button,.row,#both')]
      .filter(e=>e.clientWidth>0&&e.scrollWidth>e.clientWidth+1).map(e=>e.className||e.textContent.slice(0,30));
  },device);
  await page.goto(href);
  await page.locator('#stage0[data-ready]').waitFor();
  return page;
}
async function replayAll(page){
  assert.deepEqual(await page.evaluate(()=>JSON.parse(document.getElementById('payload').textContent)),source);
  assert.equal(await page.locator('#list button').count(),52);
  const excluded=await page.locator('#excluded').innerText();
  for (const s of source.excluded)assert(excluded.includes(s.name)&&!source.candidates.some(i=>i.name===s.name));
  const actions=[];
  for(const s of active){
    await page.locator(`[data-id="${s.id}"]`).click();
    await page.locator('#stage0[data-ready]').waitFor();
    const replay=await page.evaluate(async s=>{
      const p=tracker.live.get('stage0');
      if(!p||p.getState().id!==s.id||tracker.live.size!==1||tracker.mounted-tracker.destroyed!==1)throw Error('lifecycle '+s.id);
      const cv=document.querySelector('#stage0 canvas');
      const picture=()=>cv.toDataURL();
      // Run the entire motion once through real requestAnimationFrame, then inspect exact event frames.
      p.replay();const start=performance.now(), initial=picture(), seen=new Set();
      let frames=0,changed=false;
      while(true){
        await new Promise(resolve=>requestAnimationFrame(resolve));
        const f=p.getState();seen.add(f.phase.id);frames++;
        if(!changed&&f.ms>s.totalMs/4)changed=picture()!==initial;
        if(f.ms===s.totalMs)break;
        if(performance.now()-start>6000)throw Error('stalled '+s.id);
      }
      p.pause();
      if(!changed||p.getState().playing)throw Error('static '+s.id);
      for(const phase of s.phases){
        p.seek(phase.startMs);if(p.getState().phase.id!==phase.id)throw Error('phase '+s.id);
      }
      const layer=document.querySelector('#stage0 button[aria-label="开关特效"]');
      let painted=false;
      for(const e of s.events){
        const seg=s.phases[e.segmentIndex-1];
        const t=+(seg.startMs+e.at*seg.durationMs).toFixed(5);
        p.seek(t);
        if(Math.abs(p.getState().ms-t)>1e-5)throw Error('seek '+s.id);
        if(!painted){
          for(const dt of [0,37,100]){
            p.seek(t+dt);const fx=picture();layer.click();painted=picture()!==fx;layer.click();
            if(painted)break;
          }
        }
      }
      for(const b of document.querySelectorAll('.jump')){
        b.click();if(+b.dataset.seek!==p.getState().ms)throw Error('cue '+s.id);
      }
      return {id:s.id,frames,phases:s.phases.length,observed:seen.size,events:s.events.length,painted,overflow:overflow()};
    },s);
    assert.deepEqual(replay.overflow,[],s.id); actions.push(replay);
    console.log(s.number,s.id,replay.frames,replay.painted);
  }
  assert.equal(actions.length,30);
  assert.equal(await page.evaluate(()=>tracker.contexts.length),0);
  await page.locator('[data-filter=D]').click();
  assert.equal(await page.locator('.row').count(),22);
  for(const s of source.candidates.filter(c=>!c.phases)){
    await page.locator(`[data-id="${s.id}"]`).click();
    assert.equal(await page.locator('.firing p').innerText(),s.rules);
    assert.equal(await page.locator('canvas').count(),0);
  }
  assert.equal(await page.evaluate(()=>tracker.live.size),0);
  return actions;
}
async function pairReplay(page,width){
  await page.locator('[data-filter=all]').click();
  await page.locator('#search').fill('no-such-action');
  assert.equal(await page.locator('.card').count(),0);
  await page.locator('#search').fill('小拔刀');
  await page.locator('#pair').selectOption('ss_air_break_draw');
  await page.locator('#stage1[data-ready]').waitFor();
  await page.locator('#restart').click();
  await page.waitForFunction(()=>tracker.live.get('stage0').getState().ms>32);
  await page.locator('#pause').click();
  const state=()=>page.evaluate(()=>[...tracker.live.values()].map(p=>{
    const {id,ms,speed,playing,mirror,sound}=p.getState();return {id,ms,speed,playing,mirror,sound};
  }));
  const pair=await state();
  assert.equal(pair.length,2);assert.equal(pair[0].ms,pair[1].ms);
  assert(pair.every(x=>!x.playing&&!x.sound));
  const control=(side,label)=>page.locator(`#stage${side} button[aria-label="${label}"]`);
  await control(0,'切换播放速度').click();await control(1,'左右镜像').click();
  await control(0,'下一个关键帧').click();
  const changed=await state();
  assert.equal(changed[0].speed,.5);assert.equal(changed[1].speed,1);assert(changed[1].mirror&&!changed[0].mirror);
  assert(changed[0].ms>pair[0].ms&&changed[1].ms===pair[1].ms);
  await control(1,'左右镜像').click();
  await page.locator('[data-seek="249"]').click();
  await page.locator('[data-seek="829"]').first().click();
  assert.deepEqual((await state()).map(s=>s.ms),[249,829]);
  assert.deepEqual(await page.evaluate(()=>overflow()),[]);
  await page.evaluate(()=>scrollTo(0,0));
  await page.screenshot({path:path.join(out,`pair-${width}.png`),fullPage:true});
  await control(0,'开关声音').click();
  if(width>500){
    await page.waitForFunction(()=>tracker.voices>0);
    assert.deepEqual((await state()).map(s=>s.sound),[true,false]);
  }else{
    assert.equal(await page.evaluate(()=>tracker.failed),1);
    assert((await state()).every(s=>!s.sound));
    await control(0,'从头重播').click();
    await page.waitForFunction(()=>tracker.live.get('stage0').getState().ms>10);
  }
  await page.locator('[data-clear]').click();
  await page.waitForFunction(()=>tracker.contexts.every(c=>c.state==='closed'));
  await page.locator('#search').fill('D01');
  await page.locator('#pair').selectOption('ss_draw_slash');
  await page.locator('#stage1[data-ready]').waitFor();
  await page.locator('[data-seek="249"]').click();
  assert.equal((await state())[0].ms,249);
  assert.equal(await page.locator('#restart').isVisible(),false);
  await page.locator('#search').fill('不存在的搜索词');
  const result=await page.evaluate(()=>({mounted:tracker.mounted,destroyed:tracker.destroyed,voices:tracker.voices,
    audioFailuresSimulated:tracker.failed,closed:tracker.contexts.filter(c=>c.state==='closed').length}));
  assert.equal(result.mounted,result.destroyed);
  return result;
}
(async()=>{
  checkFiles();
  const browser=await chromium.launch({channel:'msedge',headless:true,args:['--mute-audio']});
  try{
    const desktop=await pageFor(browser,1440),mobile=await pageFor(browser,390,false);
    const small=await pairReplay(mobile,390);await mobile.close();
    const actions=await replayAll(desktop);
    const large=await pairReplay(desktop,1440);
    assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
    assert.deepEqual(actions.filter(a=>!a.painted).map(a=>a.id),[]);
    checkFiles();
    const result={browser:browser.version(),indexSha256:sourceHash,inputs,actions,utility:22,excluded:3,large,small,errors,requests};
    fs.writeFileSync(path.join(__dirname,'verification.json'),JSON.stringify(result,null,2)+'\n');
    console.log({large,small,errors,requests});
  }finally{await browser.close();}
})();
