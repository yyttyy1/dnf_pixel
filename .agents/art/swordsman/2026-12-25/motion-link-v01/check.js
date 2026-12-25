// Run with Node. Exercise the same controller the offline page loads.
'use strict';
require('./motion.js');
const assert=require('node:assert/strict');
const {create,frames}=SwordMotion;
const seen=new Set(), edges=new Set(), locks=new Set(), worst={};
let scenarios=0;
function tick(pair,dir,run,dt=10) {
  const prev=pair[0].frame;
  const a=pair[0].step(dt,dir,run), b=pair[1].step(dt,-dir,run);
  const edge=`${prev.id} → ${a.id}`;
  assert.equal(a.id,b.id); assert.equal(a.x,-b.x||0); assert.equal(a.face,-b.face);
  assert.equal(a.x-prev.x,a.dx||0); assert(Number.isInteger(a.x));
  if(dt<=10)assert(Math.abs(a.dx)<=10,edge);
  seen.add(a.id);
  if(prev.id!==a.id)edges.add(edge);
  for(const [key,[x,y]] of Object.entries(a.contacts)) {
    assert.equal(y,key.endsWith('R')?180:179);
    assert.equal(x+b.contacts[key][0],-1);
    const k=prev.face===a.face?key:key.replace(/.$/, key.endsWith('R')?'L':'R');
    const old=prev.contacts[k];
    if(old) {
      assert.equal(old[0],x,`${edge} ${key} shifted`);
      if(a.id!==prev.id)locks.add(`${edge} ${key}`);
    }
  }
  if(a.face!==prev.face){
    assert.equal(a.id,'i00');assert.equal(a.dx,0);
    assert.equal(Object.keys(prev.contacts).length>=2,true);
  }
  return a;
}

function reach(i,run){
  const pair=[create(1),create(-1)];
  const id=(run?'r':'w')+String(i).padStart(2,'0');
  for(let n=0;n<200;n++) if(tick(pair,1,run).id===id)return pair;
  throw Error('unreachable '+id);
}
function finish(pair,dir,run) {
  const start=pair[0].frame;
  for(let t=10;t<=850;t+=10){
    const f=tick(pair,dir,run);
    if(!dir) {
      assert(f.dx>=0 && f.face===1);
      if(f.state!=='idle')continue;
      const w=worst[start.state]??={coast:0,ms:0};
      w.coast=Math.max(w.coast,f.x-start.x);w.ms=Math.max(w.ms,t);
      assert(f.x-start.x<=48 && t<=480,JSON.stringify(w));
      for(let j=0;j<168;j++)assert.equal(tick(pair,0,false).x,f.x);
    }else if(f.face!==dir || f.state!==(run?'run':'walk'))continue;
    scenarios++;return;
  }
  throw Error('unfinished '+start.id);
}
for(const run of [false,true]) {
  const count=run?14:24, period=run?420:1200;
  const pair=reach(0,run), origin=pair[0].frame;
  for(let n=0;n<period/10;n++)tick(pair,1,run);
  assert.equal(pair[0].frame.id,origin.id);
  assert.equal(pair[0].frame.x-origin.x,run?140:48);
  for(let i=0;i<count;i++){
    finish(reach(i,run),0,false);
    finish(reach(i,run),-1,run);
    finish(reach(i,run),1,!run);
    for(let t=0;t<190;t+=30){
      const q=reach(i,run);
      for(let n=0;n<t;n+=10)tick(q,1,!run);
      finish(q,0,false);
    }
  }
}
for(let t=0;t<120;t+=10){
  const q=[create(1),create(-1)];
  for(let n=0;n<=t;n+=10)tick(q,1,false);
  finish(q,0,false);
}
assert.deepEqual([...seen].sort(),Object.keys(frames).sort());
console.log(JSON.stringify({scenarios,frames:seen.size,edges:edges.size,locks:locks.size,worst},null,2));
