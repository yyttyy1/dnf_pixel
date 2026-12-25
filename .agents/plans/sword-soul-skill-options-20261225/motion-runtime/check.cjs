'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,
  path.join(require('node:os').homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node')]}));
const out=path.resolve(__dirname,'../../../tmp/sword-motion-runtime');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const skills=JSON.parse(read('../sword-soul-skill-preview/candidates.json')).candidates.filter(x=>x.phases?.length);
const manifest=JSON.parse(read('motion.json'));
assert.equal(skills.length,30);
const html=`<!doctype html><html lang="zh"><meta charset="utf-8"><title>动作联验 · 临时副本</title>
  <style>body{margin:0;color:#fff;background:#152531}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,640px),1fr));gap:8px}div{min-width:0}button{color:white;border:1px solid #37515d;background:#254350}button,input{cursor:pointer}</style>
  <main><div id="one"></div><div id="two"></div></main>
  <script>${read('../fx-runtime/fx.js')}</script><script>${read('runtime.js')}</script>
  <script>const skills=${JSON.stringify(skills)};
    window.openPlayer=(index,id)=>SwordPreview.mount(document.getElementById(index),{id,skill:skills.find(x=>x.id===id)});
    window.p=openPlayer('one','ss_draw_slash');window.q=openPlayer('two','ss_air_break_draw');</script></html>`;
fs.mkdirSync(out,{recursive:true});
const file=path.join(out,'index.html');fs.writeFileSync(file,html);
const errors=[];
(async()=>{
  const browser=await chromium.launch({headless:true,channel:'msedge'});
  try {
    const page=await browser.newPage({offline:true,viewport:{width:1288,height:360}});
    page.on('pageerror',e=>errors.push(e.message));
    page.on('request',e=>{if(!['file:','data:'].includes(new URL(e.url()).protocol))errors.push(e.url());});
    await page.goto(pathToFileURL(file).href);
    await page.evaluate(async()=>{await Promise.all([p.ready,q.ready]);p.seek(249);q.seek(829);});
    const state=()=>page.evaluate(()=>[p.getState(),q.getState()]);
    assert.deepEqual((await state()).map(x=>[x.pose,x.ms,x.sound]),[['g829',249,false],['g829',829,false]]);
    await page.screenshot({path:path.join(out,'pair.png')});
    const click=title=>page.locator(`#one [title="${title}"]`).click({timeout:2000});
    await click('下一个关键帧');assert.ok((await state())[0].ms>249);
    await click('上一个关键帧');assert.equal((await state())[0].ms,249);
    await click('切换播放速度');await click('左右镜像');await click('开关特效');
    await click('开关声音');
    await page.waitForFunction(()=>p.getState().ms>0);
    const [a,b]=await state();assert.ok(a.playing && a.sound && a.mirror && !a.effects && a.speed===.5);
    assert.ok(!b.playing && !b.sound && !b.mirror && b.effects && b.speed===1 && b.ms===829);
    await click('播放或暂停');await click('开关声音');await click('从头重播');
    assert.equal((await state())[0].sound,false);
    await page.setViewportSize({width:295,height:340});
    await page.evaluate(()=>p.seek(249));
    await page.screenshot({path:path.join(out,'mobile.png')});
    assert.equal(await page.evaluate(()=>document.body.scrollWidth),295);
    const report=await page.evaluate(async groups=>{
      p.destroy();q.destroy();const results=[];
      for(const skill of skills){
        const group=groups.find(g=>g.group_id===skill.id);
        const player=openPlayer('one',skill.id);await player.ready;
        const check=(ok,msg)=>{if(!ok)throw Error(`${skill.id}: ${msg}`)};
        player.seek(0);const ticks=[];
        for(let i=0;i<200;i++){
          const s=player.getState();ticks.push(s.ms);
          check(s.x>=0&&s.x<640&&s.y>40&&s.y<=259,'origin');
          if(s.ms===skill.totalMs)break;
          player.step();
        }
        check(ticks.at(-1)===skill.totalMs,'end');
        for (const phase of skill.phases){
          check(ticks.includes(phase.startMs),'missing segment');player.seek(phase.startMs);
          check(player.getState().phase.id===phase.id,'wrong segment');
          if(phase.cancelWindowMs){const start=phase.startMs+phase.durationMs-phase.cancelWindowMs;
            player.seek(start);check(player.getState().canCancel,'cancel start');
            player.seek(start-1);check(!player.getState().canCancel,'cancel early');}
        }
        for(const event of skill.events){
          const phase=skill.phases[event.segmentIndex-1];
          const at=+(phase.startMs+phase.durationMs*event.at).toFixed(5);
          check(ticks.includes(at),'missing event '+at);
        }
        const cvs=document.querySelector('#one canvas');
        for(const [t,hold,pose,x,y,hx,hy,tx,ty] of group.contacts){
          player.seek(t);const f=player.getState();
          check(f.pose===pose&&f.x===x&&f.y===y&&f.handX===hx&&f.handY===hy&&f.tipX===tx&&f.tipY===ty,'contact '+t);
        }
        const snap=t=>{player.seek(t);return cvs.toDataURL()};
        // A held pose can span an event or a phase change. Compare two distinct cels,
        // independently of the optional effects layer and renderer-specific gradients.
        const at=group.contacts.find(row=>row[2]!==group.contacts[0][2])[0];
        document.querySelector('#one [title="开关特效"]').click();
        const first=snap(0),other=snap(at);
        check(first!==other,'distinct poses gave identical image');
        check(first===snap(0),'first pose did not restore');
        results.push({id:skill.id,segments:skill.phases.length,events:skill.events.length,cels:group.contacts.length,stops:ticks.length});
        player.destroy();player.destroy();check(!document.querySelector('canvas'),'destroy');
      }return results;
    },manifest.groups);
    assert.deepEqual(errors,[]);
    const totals=Object.fromEntries(['segments','events','cels','stops'].map(k=>[k,report.reduce((n,x)=>n+x[k],0)]));
    fs.writeFileSync(path.join(__dirname,'verification.json'),JSON.stringify({engine:'Edge',offline:true,errors,totals,report},null,2)+'\n');
    console.log(report.length,totals);
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
