import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {clearFrame,createFrame,painterFor} from '../../../../skills/pixelfx/engine/src/core/index.js';
import {clips} from './contact.mjs';

const pkg=new URL('../',import.meta.url);
const read=file=>readFileSync(new URL(file,pkg),'utf8');
const names=read('../../../../Assets/Scripts/Combat/CombatEvents.cs')
  .match(/enum CombatEventType\s*\{([^}]+)\}/)[1].split(',').map(s=>s.trim());
const map=read('event-map.csv').trim().split(/\r?\n/).slice(1).map(l=>l.split(','));
assert.equal(names.length,16);
assert.deepEqual(names,map.map(r=>r[0]));
assert.deepEqual(map.filter(r=>r[2]).map(r=>[r[0],r[2]]),clips.filter(c=>!c.trigger.includes(':')).map(c=>[c.trigger,c.id]));
const results=[];
for(const clip of clips){
  const {id,n,meta}=clip;
  const m=24,[w,h]=meta.size, f=createFrame(w+2*m,h+2*m,-m,-m);
  const draw=(t,flip)=>{
    const p=painterFor(clearFrame(f)).place(...meta.origin,flip);
    const start=performance.now();
    clip.draw(p,t,meta.options);
    return performance.now()-start;
  };
  const ms=[];
  for(let j=0;j<48;j++)draw((j%n)/meta.fps,false);
  let border=128,frames=0;
  for(const flip of [false,true])for(let j=0;j<=n*4;j++){
    const t=j/(4*meta.fps);
    ms.push(draw(t,flip));
    const color=f.color.slice(),light=f.light.slice();
    draw(t,flip);
    assert.deepEqual(color,f.color,id);assert.deepEqual(light,f.light,id);
    let count=0;
    for(let i=0;i<f.color.length;i++){
      if(!(color[i]>>>24 || light[i]&0xffffff))continue;
      count++;
      const x=i%f.w-m, y=Math.floor(i/f.w)-m;
      border=Math.min(border,x,w-1-x,y,h-1-y);
    }
    if(j==n*4)assert.equal(count,0,id+' residue');
    else if(j%4===0){assert(count>0,id+' blank frame '+j/4);frames++}
  }
  assert(border>0,id+' clipped: '+border);
  ms.sort((a,b)=>a-b);
  const median=ms[ms.length>>1];
  results.push({id,n,frame_ms:1000/meta.fps,tested_both_directions:frames,
    min_free_border_px:border,median_draw_ms:+median.toFixed(4)});
}
console.table(results);
assert(results.every(item=>item.median_draw_ms<2),'median pure draw failed');
const report={status:'pass',events:names.length,clips:clips.length,
  frames:clips.reduce((s,c)=>s+c.n,0),checks:['event map matches enum','quarters of frames including end',
  'both facings with 24px overscan','deterministic colour + light','no blank production frames','end empty','median pure draw < 2ms'],results};
writeFileSync(new URL('review/check.json',pkg),JSON.stringify(report,null,2)+'\n');
