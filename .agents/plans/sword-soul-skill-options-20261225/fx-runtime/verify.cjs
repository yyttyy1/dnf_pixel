// Local browser replay: JavaScript canvas + real Web Audio buffers, silent output.
'use strict';
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,
  path.join(require('node:os').homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node')]}));
const out=path.resolve(__dirname,'../../../tmp/sword-fx-runtime');
const skills=require('../sword-soul-skill-preview/candidates.json').candidates.filter(s=>s.phases);
const file=path.resolve(__dirname,'fx.js');
fs.mkdirSync(out,{recursive:true});
assert.equal(skills.length,30);
async function run(page){
  await page.setContent('<button>开启声音</button>');
  await page.addScriptTag({path:file});
  const sheet=await page.evaluate((skills)=>{
    const make=(w,h)=>Object.assign(document.createElement('canvas'),{width:w,height:h});
    const ctx=make(640,360).getContext('2d',{willReadFrequently:true});
    const grid=make(4*320,8*155).getContext('2d');
    grid.fillStyle='#101824';grid.fillRect(0,0,1280,1240);
    window.fixture={ctx,skills,frame:(ms,add)=>({x:186,y:259,handX:209,handY:202,tipX:300,tipY:169,
      targetX:448,targetY:259,ms,prevMs:ms-10,cycle:0,playing:true,sound:true,muted:false,...add})};
    skills.forEach((skill,i)=>{
      const fx=SwordFX.create({id:skill.id,skill});
      const cue=skill.events.findLast(e=>e.type==='hitbox')||skill.events.at(-1);
      const p=skill.phases[cue.segmentIndex-1];
      const ms=p.startMs+Math.round(cue.at*p.durationMs)+(cue.type==='hitbox'?37:127);
      const x=i%4*320,y=Math.floor(i/4)*155;
      ctx.fillStyle='#1b2e40';ctx.fillRect(0,0,640,360);
      ctx.fillStyle='#344555';ctx.fillRect(0,260,640,3);
      fx.draw(ctx,fixture.frame(ms));
      grid.drawImage(ctx.canvas,0,0,640,308,x,y,319,154);
      grid.fillStyle='#cfedff';grid.font='bold 13px Microsoft YaHei, sans-serif';
      grid.fillText(`${skill.number}  ${skill.name}    ${ms}ms`,x+12,y+23);fx.destroy();
    });
    return grid.canvas.toDataURL();
  },skills);
  fs.writeFileSync(path.join(out,'contact.png'),Buffer.from(sheet.split(',')[1],'base64'));
  if(process.argv.includes('--sheet'))return;
  await verify(page);
}
(async()=>{
  const browser=await chromium.launch({channel:'msedge',headless:true,args:['--mute-audio']});
  try {
    const page=await browser.newPage(),errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await run(page);assert.deepEqual(errors,[]);
  } finally {await browser.close();}
})();

async function verify(page) {
  // Probe lifecycle with a real browser click and a browser-owned AudioContext first.
  await page.evaluate(()=>{
    const {ctx,frame,skills}=fixture;
    const skill=skills.find(s=>s.id==='ss_draw_slash');
    const fx=SwordFX.create({skill,id:skill.id});
    window.real=[];
    const Native=window.AudioContext;
    window.AudioContext=class extends Native {
      constructor(){super(); real.push(this);}
    };
    fx.draw(ctx,frame(249));
    if(real.length)throw Error('context created before gesture');
    document.querySelector('button').onclick=()=>{
      if(!fx.unlock())throw Error('failed to unlock');
      fx.draw(ctx,frame(249,{cycle:1}));
      fx.destroy();window.AudioContext=Native;
    };
  });
  await page.click('button');
  await page.waitForFunction(()=>real.length===1&&real[0].state==='closed',null,{timeout:3000});
  const report=await page.evaluate(()=>{
    const {ctx,frame,skills}=fixture;
    const check=(value,message)=>{if(!value)throw Error(message);};
    // Record actual PCM via browser AudioBuffer but no speaker scheduling or I/O.
    const calls=[],active=new Set(),opened=new Set();
    let maxPeak=0;
    window.AudioContext=class {
      constructor(){this.sampleRate=48000;this.state='running';opened.add(this);}
      createBuffer(channels,length,rate){return new AudioBuffer({numberOfChannels:channels,length,sampleRate:rate});}
      createBufferSource(){return {connect(){},disconnect(){},stop(){active.delete(this);},start(){
        const pcm=this.buffer.getChannelData(0);
        let peak=0,energy=0;
        for(const y of pcm){peak=Math.max(peak,Math.abs(y));energy+=y*y;}
        maxPeak=Math.max(maxPeak,peak);
        calls.push({peak,energy,start:pcm[0],end:pcm.at(-1)});active.add(this);
      }};}
      close(){opened.delete(this);}
    };
    const create=skill=>SwordFX.create({skill,id:skill.id});
    const snapshot=()=>{
      const raw=new Uint32Array(ctx.getImageData(0,0,640,360).data.buffer);
      let hash=0;
      for(let i=0;i<raw.length;i++)if(raw[i]){
        check(i<308*640,'HUD overdraw'); hash=(Math.imul(hash,31)+raw[i]+i)>>>0;
      }
      return hash;
    };
    function capture(fx,f) {
      ctx.clearRect(0,0,640,360);fx.draw(ctx,f);return snapshot();
    }
    const rows=[],firsts=new Set(),seen=new Set();
    let samples=0,cpu=0;
    for(const skill of skills){
      const id=skill.id, fx=create(skill);check(fx.unlock(),id+' unlock');
      const before=calls.length;
      const first=skill.events.find(e=>e.type==='hitbox')||skill.events.at(-1);
      const phase=skill.phases[first.segmentIndex-1];
      const at=phase.startMs+Math.round(first.at*phase.durationMs), show=at+31;
      let prev=-1;
      for(let ms=0;ms<skill.totalMs;ms+=12) {
        const f=frame(ms,{prevMs:prev});prev=ms;
        ctx.clearRect(0,0,640,360);const t=performance.now();
        fx.draw(ctx,f);cpu+=performance.now()-t;samples++;
      }
      const count=calls.length-before;
      check(count>0,id+' no release audio');
      firsts.add(calls[before].energy);
      check(capture(fx,frame(skill.totalMs))===0&&active.size===0,id+' uncleared tail');
      const silent=calls.length;
      const still=capture(fx,frame(show,{seek:true}));
      check(still&&capture(fx,frame(show,{playing:false}))===still,id+' nonreproducible seek');
      seen.add(still);
      check(!capture(fx,frame(show,{effects:false,muted:true})),id+' disable');
      fx.draw(ctx,frame(at,{cycle:1,muted:true}));
      fx.draw(ctx,frame(at,{cycle:2,sound:false}));
      fx.draw(ctx,frame(at,{cycle:3,seek:true}));
      fx.draw(ctx,frame(at,{cycle:4,playing:false}));
      check(calls.length===silent,id+' unintended playback');
      let cycle=5;
      for(const type of ['SkillCancelled','SkillFailed','PlayerInterrupted']) {
        const results=[{ms:at,type:'Hit'},{ms:at,type}];
        check(!capture(fx,frame(show,{cycle:cycle++,results}))&&calls.length===silent,id+' '+type);
      }
      const hashes=new Set();
      for(const type of ['Hit','Blocked','PerfectBlocked','BreakFailed','Interrupted','PlayerHurt']) {
        const b=calls.length;
        const results=[{ms:at,type},{ms:at,type}];
        const f=frame(show,{cycle:cycle++,results});
        hashes.add(capture(fx,f));fx.draw(ctx,f);
        check(calls.length===b+1&&active.size===1,id+' dedup '+type);
        if(type==='BreakFailed'||type==='Blocked') {
          const r=frame(show,{cycle:cycle++,results:[{ms:at,type:'Hit'},...results]});
          check(capture(fx,r)===capture(fx,f),id+' outcome priority');
        }
      }
      check(hashes.size===6&&!hashes.has(still),id+' outcomes indistinguishable');
      fx.destroy();fx.destroy();const b=calls.length;
      check(!capture(fx,frame(show,{cycle:cycle++}))&&b===calls.length&&active.size===0&&opened.size===0,id+' leaks');
      rows.push({id,events:skill.events.length,sources:count,visual:still});
    }
    check(seen.size===30,'identical keyframes');
    check(firsts.size===30,'identical leading buffers');
    check(calls.every(c=>c.peak>0&&c.peak<.2&&c.energy>0&&c.start===0&&c.end===0),'invalid samples');
    const skill=skills.find(s=>s.id==='ss_draw_slash'), other=skills.find(s=>s.id==='ss_air_break_draw');
    const left=create(skill),right=create(other);left.unlock();right.unlock();
    left.draw(ctx,frame(249));right.draw(ctx,frame(829));
    check(opened.size===2&&active.size===2,'dual');
    left.draw(ctx,frame(251,{muted:true}));check(active.size===1,'mute sibling');left.destroy();
    right.draw(ctx,frame(829,{cycle:1}));check(active.size===1,'loop');right.destroy();
    check(!opened.size&&!active.size,'dual leak');
    window.AudioContext=class{constructor(){throw Error('no device');}};
    const noDevice=create(skill);check(!noDevice.unlock()&&capture(noDevice,frame(249)),'no-device');noDevice.destroy();
    return {samples,meanDrawMs:Math.round(cpu/samples*1000)/1000,maxPeak,distinctFrames:seen.size,
      distinctLeadingBuffers:firsts.size,resultsPerSkill:6,terminalCasesPerSkill:3,dual:true,offlineFallback:true,rows};
  });
  const {rows,...summary}=report;
  fs.writeFileSync(path.join(out,'verification.json'),JSON.stringify(report,null,2)+'\n');
  console.log({...summary,verified:rows.length});
}
