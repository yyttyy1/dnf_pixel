'use strict';
// Executed in an offline page. Render to a clear canvas; observe real connected WebAudio sources.
async function observe({skill,record}) {
  const {id}=skill, opts={id,skill}, fx=SwordFX, bound=window.full;
  function check(value,detail){if(!value)throw Error(id+' '+detail);}
  function reject(op,label){
    try{op();}catch(error){check(error.message.startsWith('Missing or mismatched preview binding:'),error.message);return;}
    throw Error(id+' accepted '+label);
  }
  const holder=document.createElement('div');
  const player=bound.mount(holder,opts);
  await player.ready; player.pause();
  const canvas=document.createElement('canvas');canvas.width=640;canvas.height=360;
  const ctx=canvas.getContext('2d',{willReadFrequently:true});
  const fill=ctx.fillRect.bind(ctx);
  let stamps=0;
  ctx.fillRect=(...args)=>{stamps++;fill(...args);};
  const starts=[],connected=new WeakSet(),stopped=new WeakSet();
  const sn=AudioBufferSourceNode.prototype,an=AudioNode.prototype;
  const {start,stop}=sn,{connect}=an;
  an.connect=function(dest,...rest){
    const res=connect.call(this,dest,...rest);
    if(dest===this.context.destination)connected.add(this);
    return res;
  };
  sn.start=function(...args){start.apply(this,args);starts.push(this);};
  sn.stop=function(...args){stop.apply(this,args);stopped.add(this);};
  const instances=new Set(), frames=new Map();
  function frame(t,extra){
    if(!frames.has(t)){
      player.seek(t);frames.set(t,{...player.getState(),ms:t,prevMs:t-1,playing:true,sound:true,muted:false});
    }
    return {...frames.get(t),...extra};
  }
  function paint(instance,ms,options){
    ctx.clearRect(0,0,640,360);stamps=0;
    instance.draw(ctx,frame(ms,{playing:false,sound:false,seek:true,...options}));
    const pixels=new Uint32Array(ctx.getImageData(0,0,640,360).data.buffer);
    let count=0;for(const pixel of pixels)if(pixel)count++;
    return {count,stamps,pixels};
  }
  function keep(instance){instances.add(instance); return instance;}
  function voices(instance,t,extra={},expected=1){
    const before=starts.length;
    const state=frame(t,{effects:false,...extra});
    instance.draw(ctx,state);instance.draw(ctx,state);
    check(starts.length-before===expected,`expected ${expected} audio @${t}, got ${starts.length-before}`);
    if(!expected)return;
    const node=starts.at(-1);
    check(connected.has(node)&&node.buffer?.numberOfChannels===1,'audio disconnected');
    const data=node.buffer.getChannelData(0);let peak=0;
    for(const p of data)peak=Math.max(peak,Math.abs(p));
    check(peak>0&&peak<1,'silent/clipped');
    return {node,data,peak,rate:node.buffer.sampleRate};
  }
  const same=(a,b)=>a.length===b.length && a.every((v,i)=>v===b[i]);
  const equalFrames=(a,b)=>a.stamps===b.stamps && same(a.pixels,b.pixels);
  const tickList=fx.plan(opts), report=[], measurements=[];
  try {
    const original=keep(baseline.create(opts)), fixed=keep(bound.create(opts));
    check(original.unlock()&&fixed.unlock(),'audio context');
    for(const [i,tick] of tickList.entries()){
      const t=tick.ms;
      const sample=paint(fixed,t+17),old=paint(original,t+17);
      check(equalFrames(sample,old),`changed paint @${t} ${sample.stamps} vs ${old.stamps}`);
      check(!paint(fixed,t+17,{effects:false}).stamps,'disabled visual');
      const row={...tick,stamps:sample.stamps,pixels:sample.count};
      const delta={cycle:i+1};
      for(const instance of [original,fixed])voices(instance,t-1,{...delta,seek:true},0);
      const a=voices(fixed,t,delta,+!!tick.sfx),b=voices(original,t,delta,+!!tick.sfx);
      if(a){
        check(same(a.data,b.data),'changed audio @'+t);
        row.samples=a.data.length;row.peak=a.peak;row.hz=a.rate;
      }
      report.push(row);
    }
    for(const [i,e] of record.events.entries()) {
      if(!e.route)continue;
      const {segmentIndex,index,type,ref,previewMs:t}=e,key={id,segmentIndex,index,type,ref};
      const broken=structuredClone(skill);
      broken.events[i].ref='__missing_windup_prepare__';
      const absent={...skill,events:skill.events.filter((_,n)=>i!==n)};
      for(const bad of [absent,broken]){
        reject(()=>bound.create({id,skill:bad}),'checked missing/wrong');
        reject(()=>fx.create({id,skill:bad}),'raw missing/wrong');
      }
      for(const wrong of [{id:'ss_unknown'},{segmentIndex:0},{index:0},{type:'effect'},{ref:broken.events[i].ref}])
        reject(()=>fx.isolate({...key,...wrong}),'bad isolated key');
      const binding=fx.resolve(key),solo=keep(fx.isolate(key));
      check(binding.ms===t && binding.spanMs===e.spanMs,'resource timing '+ref);
      const row={...binding,was:e.route};
      check(solo.unlock(),'isolated context');
      voices(solo,t-1,{},0);
      const isolated=voices(solo,t,{},+(type==='sfx'));
      const sample=t+17;
      const results=ref==='grip_release'?[{ms:143,type:'Hit'}]:[];
      const px=paint(solo,sample,{results});
      if(type==='sfx'){
        check(!px.stamps,'isolated audio painted');
        voices(fixed,t-1,{seek:true,cycle:100+i},0);
        const full=voices(fixed,t,{cycle:100+i});
        check(same(isolated.data,full.data),'isolated PCM changed '+ref);
        check(Math.abs(1000*isolated.data.length/isolated.rate-e.spanMs)<=1000/isolated.rate,'audio span '+ref);
        Object.assign(row,{peak:isolated.peak,samples:isolated.data.length,rate:isolated.rate});
      } else {
        check(px.count>0,'isolated empty '+ref);
        check(!paint(solo,t-1,{results}).stamps && !paint(solo,t+e.spanMs,{results}).stamps,'brush lifetime '+ref);
        check(!paint(solo,sample,{results,effects:false}).stamps,'isolated off '+ref);
        if(results.length){
          for(const value of [[],[{ms:99,type:'Hit'}],[{ms:t+1,type:'Hit'}],[{ms:143,type:'Blocked'}],
            [...results,{ms:143,type:'BreakFailed'}]])check(!paint(solo,sample,{results:value}).stamps,'false release');
          check(!equalFrames(paint(fixed,sample,{results}),paint(fixed,sample)),'missing conditional');
          check(equalFrames(paint(fixed,sample,{results}),paint(original,sample,{results})),'conditional mismatch');
        }
        Object.assign(row,{sampleMs:sample,pixels:px.count,stamps:px.stamps,results});
      }
      solo.destroy();measurements.push(row);
    }
    const t=tickList.find(r=>r.sfx).ms;
    let cycle=200;
    const prime=()=>voices(fixed,t-1,{cycle:++cycle,seek:true},0);
    for(const muted of [{sound:false},{muted:true},{playing:false},{seek:true}]){
      prime();voices(fixed,t,{cycle,...muted},0);
      voices(fixed,t+1,{cycle},0);
    }
    for(const end of [{cancelled:true},{failed:true},...['SkillFailed','SkillCancelled','PlayerInterrupted']
      .map(type=>({results:[{ms:t+1,type}]}))]){
      prime();const a=voices(fixed,t,{cycle});
      voices(fixed,t+1,{cycle,...end},0);
      check(stopped.has(a.node),'tail survived');
      check(!paint(fixed,t+17,{cycle}).stamps,'cancelled visual resumed');
      voices(fixed,skill.totalMs-1,{cycle,prevMs:t+17},0);
      prime();const retry=voices(fixed,t,{cycle});
      check(same(retry.data,a.data),'retry changed');
      check(paint(fixed,t+17,{cycle}).count>0,'retry has no visual');
    }
    const outcomes={};
    for(const type of ['Hit','Blocked','PerfectBlocked','Interrupted','BreakFailed','PlayerHurt']){
      prime();const results=[{ms:t,type},{ms:t,type}];
      const a=voices(fixed,t,{cycle,results});
      const image=paint(fixed,t+17,{cycle,results});
      check(!equalFrames(image,paint(fixed,t+17,{cycle})),'missing '+type);
      check(equalFrames(image,paint(fixed,t+17,{cycle,results:results.slice(0,1)})),'double visual '+type);
      outcomes[type]={samples:a.data.length,pixels:image.count};
    }
    const unknown={id:'ss_unknown',skill:{...skill,id:'ss_unknown'}};
    reject(()=>fx.create(unknown),'unknown id');
    const audio=window.AudioContext;
    try{
      window.AudioContext=class{constructor(){throw new Error('no device');}};
      const noDevice=keep(bound.create(opts));
      check(!noDevice.unlock(),'should not open');
      voices(noDevice,t,{},0);
      check(paint(noDevice,t+17).count>0,'lost visuals without device');
    }finally{window.AudioContext=audio;}
    for(const unit of instances)unit.destroy();
    check(starts.every(node=>node.context.state==='closed'),'context leak');
    check(!fixed.unlock()&&!paint(fixed,t+17).count,'resurrection');
    return {id,report,measurements,outcomes,starts:starts.length,retries:5};
  }finally{
    for(const unit of instances)unit.destroy();
    player.destroy();an.connect=connect;sn.start=start;sn.stop=stop;
  }
}
module.exports=observe;
