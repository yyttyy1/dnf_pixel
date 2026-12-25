// Pure inspector: no game time, save I/O, combat stats, Unity or audio.
function inspect(skill, time, {target=70, limit=150, depth=0, cut=Infinity}={}) {
  const phases=skill.timing, segments=skill.rule.segments;
  const clamp = n => Math.max(0, Math.min(1,n));
  function pose(t) {
    const local=Math.min(t,cut,skill.duration);
    const i=phases.findLastIndex(p=>p.start<=local);
    const p=phases[i], k=clamp((local-p.start)/p.ms);
    const dx=phases.slice(0,i).reduce((total,s)=>total+s.dx,0)+k*p.dx;
    const h=phases[i-1]?.height||0;
    return {x:Math.min(limit,dx),y:time>=cut ? 0 : h+(p.height-h)*k,phase:i,progress:k};
  }
  const boxes=[], events=[];
  let wave=null, contacts=0;
  for(const e of skill.rule.events) {
    const p=phases[e.segmentIndex-1];
    const at=Math.round(p.start+e.at*p.ms);
    if(!e.active || at>time || at>=cut) continue;
    const age=time-at, origin=pose(at).x;
    if(e.type==='hitbox') {
      const center=origin+e.offsetX;
      const hit=Math.abs(target-center)<=e.sizeW/2 && Math.abs(depth)<=18;
      if(hit) contacts++;
      events.push({at,label:hit?'命中':'空挥',hit});
      if(age<68 && time<cut) boxes.push({x:center-e.sizeW/2,w:e.sizeW,h:e.sizeH,age,hit});
    } else if(e.type==='projectile') {
      // This independent wave may continue after the actor is interrupted.
      const from=origin+88, end=from+180;
      const pos=from+age*0.5;
      if(pos<=end) wave=pos;
      const hit=target>from && target<=Math.min(pos,end) && Math.abs(depth)<=18;
      if(hit){contacts++; events.push({at:at+(target-from)*2,label:'剑气命中',hit});}
    }
  }
  const actor=pose(time);
  const phase=segments[actor.phase];
  let status=time>=cut?'受击中断':time>=skill.duration?'结束':phase.id;
  if(time>=skill.duration-phase.cancelWindowMs && time<skill.duration && time<cut) status+=' · 可衔接';
  return {actor,events,contacts,boxes,wave,status};
}
