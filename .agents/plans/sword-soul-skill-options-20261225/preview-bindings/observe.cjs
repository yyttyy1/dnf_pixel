'use strict';
// Runs in the actual offline comparison page, against its unmodified inline runtimes.
async function sample({skill, record, contacts, cells}) {
  const id=skill.id, opts={id,skill}, bound=window.reviewed;
  function check(ok,msg){if(!ok) throw Error(id+': '+msg);}
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const stage=document.createElement('div');
  document.body.append(stage);
  const player=bound.mount(stage,opts);
  await player.ready;
  player.pause();
  const screen=stage.querySelector('canvas').getContext('2d');
  const drawImage=screen.drawImage.bind(screen);
  const cv=document.createElement('canvas');cv.width=640;cv.height=360;
  const ctx=cv.getContext('2d',{willReadFrequently:true});
  const alpha={}, measurements=[], frames=[];
  let last;
  screen.drawImage=(source,...args)=>{
    drawImage(source,...args);
    if(source instanceof HTMLImageElement) last={source,args};
  };
  function invalid(op) {
    try { op(); } catch(e) {
      check(e.message.startsWith('Missing or mismatched preview binding:'),e.message);
      return;
    }
    throw Error(id+': accepted unknown resource');
  }
  // Confirm each cell is actually blitted, including held poses at segment boundaries.
  const times = new Set([...contacts.map(c=>c[0]),...skill.phases.map(p=>p.startMs)]);
  for(const t of times){
    last=null; player.seek(t);
    const f=player.getState();
    const [at,,pose,x,y,hx,hy,tx,ty]=contacts.findLast(c=>c[0]<=t);
    const i=skill.phases.findLastIndex(p=>p.startMs<=t);
    const [sx,sy,w,h,dx,dy]=cells[pose];
    const expected=[sx,sy,w,h,x+dx,y+dy,w,h];
    check(f.ms===t && f.segmentIndex===i+1 && f.phase.anim===skill.phases[i].anim,`segment ${t}`);
    check(eq([f.at,f.pose,f.x,f.y,f.handX,f.handY,f.tipX,f.tipY],[at,pose,x,y,hx,hy,tx,ty]),`pose ${t}`);
    check(last && eq(last.args,expected),`drawImage ${t}`);
    if(!alpha[pose]) {
      ctx.clearRect(0,0,640,360);
      ctx.drawImage(last.source,sx,sy,w,h,0,0,w,h);
      const rgba=ctx.getImageData(0,0,w,h).data;
      let pixels=0;
      for(let j=3;j<rgba.length;j+=4) if(rgba[j]) pixels++;
      check(pixels>0 && pixels<w*h,`empty/opaque atlas cell ${pose}`);
      alpha[pose]=pixels;
    }
    frames.push([t,i+1,pose]);
  }
  // The unguarded motion runtime selects by id and time, even with bad anim strings.
  const bad=structuredClone(skill);
  for(let i=0;i<skill.phases.length;i++) {
    const broken=structuredClone(skill);broken.phases[i].anim='__missing__';
    invalid(()=>bound.mount(stage,{id,skill:broken}));
    bad.phases[i].anim='__missing__';
  }
  const holder=document.createElement('div');
  const native=SwordPreview.mount(holder,{id,skill:bad});
  await native.ready;
  for(const p of skill.phases){
    player.seek(p.startMs);native.seek(p.startMs);
    check(screen.canvas.toDataURL()===holder.querySelector('canvas').toDataURL(),`anim routing ${p.anim}`);
  }
  native.destroy();

  // Observe successful calls on actual connected Web Audio sources, not synthetic counters.
  const started=[], connected=new WeakSet();
  const play=AudioBufferSourceNode.prototype.start,connect=AudioNode.prototype.connect;
  AudioNode.prototype.connect=function(node,...rest){
    const answer=connect.call(this,node,...rest);
    if(node===this.context.destination)connected.add(this);
    return answer;
  };
  AudioBufferSourceNode.prototype.start=function(...args){
    play.apply(this,args);
    started.push({connected:connected.has(this),buffer:this.buffer,context:this.context});
  };
  function state(t) {
    player.seek(t);
    return {...player.getState(),ms:t,prevMs:t-1,playing:true,sound:true,muted:false,seek:false};
  }
  function sound(fx,t){
    check(fx.unlock(),'audio unlock');
    fx.draw(ctx,{...state(t-1),effects:false,seek:true});
    const from=started.length;
    const f={...state(t),effects:false};
    fx.draw(ctx,f);fx.draw(ctx,f);
    const voices=started.slice(from);
    fx.destroy();
    check(voices.length<=1 && voices.every(v=>v.connected && v.buffer?.numberOfChannels===1),'voice start');
    if(!voices.length) return null;
    const {buffer}=voices[0], pcm=buffer.getChannelData(0);
    let peak=0;
    for(const x of pcm) peak=Math.max(peak,Math.abs(x));
    check(peak>0 && peak<1,'silent or clipped');
    return {pcm,peak,hz:buffer.sampleRate,spanMs:buffer.duration*1000};
  }
  function pixels(fx,t,results){
    ctx.clearRect(0,0,640,360);
    fx.draw(ctx,{...state(t),playing:false,sound:false,seek:true,results});
    return new Uint32Array(ctx.getImageData(0,0,640,360).data.buffer);
  }
  function different(a,b){
    let count=0;
    for(let i=0;i<a.length;i++) if(a[i]!==b[i]) count++;
    return count;
  }
  try {
    for(const [i,e] of record.events.entries()){
      if(!e.route)continue;
      const t=e.previewMs, shared=e.route==='shared-hitbox';
      const change=ref=>({...skill,events:skill.events.map((item,j)=>j===i?{...item,ref}:item)});
      const wrong=change('__missing__');
      const absent={...skill,events:skill.events.filter((_,j)=>j!==i)};
      const alone={...skill,events:[skill.events[i]]};
      const withoutCue={...skill,events:skill.events.filter((_,j)=>record.events[j].previewMs!==t)};
      invalid(()=>bound.create({id,skill:wrong}));
      invalid(()=>bound.create({id,skill:absent}));
      const raw=skill=>SwordFX.create({id,skill});
      const row={segmentIndex:e.segmentIndex,index:e.index,ref:e.ref,type:e.type,ms:t,route:e.route};
      if(e.type==='sfx'){
        const actual=sound(bound.create(opts),t);
        check(actual && Math.abs(actual.spanMs-e.spanMs)<=1000/actual.hz+1e-8,`SFX ${e.ref} @ ${t}`);
        const unchanged=other=>!!other && actual.hz===other.hz && actual.pcm.length===other.pcm.length &&
          actual.pcm.every((p,j)=>p===other.pcm[j]);
        row.unknownSame=unchanged(sound(raw(wrong),t));
        row.deletedSame=unchanged(sound(raw(absent),t));
        const isolated=sound(raw(alone),t);
        row.standalone=!!isolated;
        if(isolated)check(unchanged(isolated),`unexpected standalone sound ${e.ref}`);
        if(e.route==='keyword'){
          row.unknownWithKeywordSame=unchanged(sound(raw(change('__missing_windup__')),t));
          check(row.unknownWithKeywordSame,'unexpected keyword selection');
        }
        check(!sound(raw(withoutCue),t),'voice without cue');
        Object.assign(row,{peak:actual.peak,hz:actual.hz,samples:actual.pcm.length});
      }else{
        const conditional=e.route==='exact-on-hit';
        const results=conditional?[{ms:record.events.find(r=>r.type==='hitbox').previewMs,type:'Hit'}]:[];
        const fx=bound.create(opts), missing=raw(wrong), removed=raw(absent), none=raw(withoutCue);
        const solo=raw(alone), blank=raw({...skill,events:[]});
        const sample=t+17;
        const px=pixels(fx,sample,results);
        row.unknownSame=different(px,pixels(missing,sample,results))===0;
        row.deletedSame=different(px,pixels(removed,sample,results))===0;
        row.changedPixels=different(px,pixels(none,sample,results));
        row.standalone=different(pixels(solo,sample,results),pixels(blank,sample,results))>0;
        row.sampleMs=sample;
        check(row.changedPixels>0,`no cue pixels ${e.ref}`);
        // Omitting a hitbox can change the pre-swing glint. Only compare before/after
        // against a deleted ref when the brush is independently ref-sensitive.
        if(!shared){
          for(const p of [t-1,t+e.spanMs])
            check(!different(pixels(fx,p,results),pixels(removed,p,results)),`outside lifetime ${e.ref}`);
        }
        if(conditional){
          row.noHitChangedPixels=different(pixels(fx,sample,[]),pixels(removed,sample,[]));
          check(row.noHitChangedPixels===0,'false grip success');
        }
        for(const instance of [fx,missing,removed,none,solo,blank])instance.destroy();
      }
      check(row.standalone===!shared,`standalone routing changed ${e.ref}`);
      check(row.unknownSame===shared && row.deletedSame===shared,`routing changed ${e.ref} ${JSON.stringify(row)}`);
      measurements.push(row);
    }
    check(started.every(v=>v.context.state==='closed'),'audio context left open');
    return {id,frames,alpha,measurements};
  }finally{
    AudioNode.prototype.connect=connect;
    AudioBufferSourceNode.prototype.start=play;
    player.destroy();stage.remove();
  }
}

async function errors({skill,brokenAtlas}) {
  const stage=document.createElement('div'),opts={id:skill.id,skill};
  const wrong={id:'ss_missing',skill:{...skill,id:'ss_missing'}};
  const outcomes={};
  function reject(name,op) {
    try { op(); } catch(e) {outcomes[name]=e.message; return;}
    throw Error(name+' did not fail');
  }
  reject('missingTrack',()=>SwordPreview.mount(stage,wrong));
  reject('unknownId',()=>window.reviewed.create(wrong));
  const noop=SwordFX.create(wrong);
  const cv=document.createElement('canvas'),ctx=cv.getContext('2d');
  const empty=cv.toDataURL();
  noop.draw(ctx,{ms:60,sound:true,playing:true});
  outcomes.nativeUnknownIdSilent=!noop.unlock() && cv.toDataURL()===empty;
  noop.destroy();
  const sound=window.SwordFX, motion=window.SwordPreview, audio=window.AudioContext;
  try {
    window.SwordFX=undefined;
    reject('missingFX',()=>window.reviewed.mount(stage,opts));
    const p=motion.mount(stage,opts);await p.ready;
    outcomes.nativeFXDisabled=['开关声音','开关特效'].every(label=>stage.querySelector(`[aria-label="${label}"]`).disabled);
    p.destroy();window.SwordFX=sound;
    window.SwordPreview=undefined;
    reject('missingMotion',()=>window.reviewed.mount(stage,opts));
    window.AudioContext=class{constructor(){throw new DOMException('Unavailable','NotSupportedError');}};
    const silent=window.reviewed.create(opts);
    outcomes.deviceFailureSilent=!silent.unlock();silent.destroy();
  } finally {
    window.SwordFX=sound;window.SwordPreview=motion;window.AudioContext=audio;
  }
  // Break only the embedded PNG in a throwaway frame. The real page is never rewritten.
  const fixture=document.createElement('iframe');
  document.body.append(fixture);
  try {
    const doc=fixture.contentDocument, script=doc.createElement('script');
    script.textContent=brokenAtlas;doc.body.append(script);
    const instance=fixture.contentWindow.SwordPreview.mount(doc.body,opts);
    try {await instance.ready;}catch(e){outcomes.brokenAtlas=e.name;}
    instance.destroy();
  }finally {fixture.remove();}
  return outcomes;
}
module.exports={sample,errors};
