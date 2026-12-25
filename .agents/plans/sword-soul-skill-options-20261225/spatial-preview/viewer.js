'use strict';
const el = id => document.getElementById(id);
const {profiles} = spatialSamples;
const canvas = el('field'), g = canvas.getContext('2d');
const fmt = x => +x.toFixed(2);
const labels = {lunge:'位移',projectile:'发波',hitbox:'原判定'};
let p, first, facing=1, sign, ms, end, playing=false, raf, start;
for (const s of profiles) el('skill').add(new Option(`${s.batch} · ${s.name}`,s.id));

function stop() {
  cancelAnimationFrame(raf);
  playing=false;
  el('play').textContent='播放';
}

function cutoff() {
  const mid = first.kind==='lunge' ? (first.ms+first.endMs)/2 : first.ms+first.lifetimeMs/2;
  return {none:Infinity,before:Math.max(0,first.ms-1),at:first.ms,after:first.ms+1,mid}[el('cut').value];
}

function load() {
  stop();
  p=profiles.find(row=>row.id===el('skill').value);
  first=p.events.find(e=>e.kind!=='hitbox');
  sign=Math.sign(first.dx||1);
  end=Math.max(p.duration,first.ms+(first.lifetimeMs||0));
  el('time').max=end;
  el('log').replaceChildren(...p.events.map(e=>{
    const item=document.createElement('button');
    item.textContent=`${fmt(e.ms)} ms · ${labels[e.kind]}`;
    item.onclick=()=>{stop(); draw(e.ms);};
    return item;
  }));
  const src = {EXTERNAL_TEST_ONLY:'外部测试夹具，参数未绑定',ForwardPx:'B 批分段前移量',
    DeltaXPx:'C 批分段位移量','batch-high/replay.js':'沿用 C 批远近分区'}[first.source];
  const detail = first.kind==='lunge' ? `分次位移 ${p.events.filter(e=>e.kind==='lunge').map(e=>e.dx).join(' / ')} px。动作演示末脚点 ${p.visualFootDelta} px，仅作对照。` :
    first.sharedWith ? '近身 [0, 88]，远波 (88, 268] px，两区共用目标记录。' : '仅投射 (0, 195] px，遇墙消失；无本体判定。';
  el('note').textContent=`${src}。${detail}`;
  draw(end);
}

function draw(at) {
  ms=at;
  el('time').value=ms;
  el('readout').textContent=`${fmt(ms)} / ${end} ms`;
  const wall=+el('wall').value, side=sign*facing;
  const target={id:'post',x:facing*el('target').value,depth:+el('depth').value};
  for (const k of ['target','depth','wall']) el(k+'Val').value=el(k).value+' px';
  const r=new SpatialReplay(spatialSamples,p,{facing,left:side<0?-wall:-320,right:side>0?wall:320,targets:[target]});
  const cut=cutoff();
  if (ms>=cut) r.advance(cut,true);
  r.advance(ms);
  el('state').textContent=r.cancelled ? (r.wave?'中断 · 波仍在飞行':'已中断') : r.wave ? '已离手' : r.motion ? '位移中' : ms>=end ? '演练结束' : '施放中';
  el('distance').textContent=`脚点 ${fmt(r.x)} px` + (r.wave?`　波前 ${fmt(r.wave.x)} px`:'');
  el('result').textContent=!r.eligible(target) ? (Math.abs(target.depth)>spatialSamples.depth?'纵深外':'墙外') :
    r.contacts.length ? r.contacts.map(c=>c.kind==='hitbox'?'本体':'波').join(' · ')+`　${r.contacts.length} 次` : '未接触';
  p.events.forEach((e,i)=>el('log').children[i].classList.toggle('done',r.delivered.has(e.slot)));
  const X=x=>420+x*1.28;
  function rect(x,y,w,h,color) {g.fillStyle=color;g.fillRect(x,y,w,h);}
  g.clearRect(0,0,840,206);
  const compact=canvas.clientWidth<520;
  g.font=compact?'32px monospace':'17px monospace';g.textAlign='center';
  for (let x=-300;x<=300;x+=50) {
    rect(X(x),18,1,139,x===0?'#8199af':'#253a51');
    g.fillStyle='#adc0d3';
    if (!compact || x%100===0) g.fillText(x,X(x),compact?193:184);
  }
  rect(X(side*wall),14,side*(300-wall)*1.28,140,'#ff85731c');
  rect(X(side*wall)-2,14,4,140,'#f4917d');
  rect(36,136,768,2,'#7c92a9');
  rect(X(0),133,r.x*1.28,8,'#5fd6ba');
  const box=r.probes.at(-1);
  if (box && !r.cancelled && ms-box.ms<90) {
    const event=p.events.find(e=>e.slot===box.slot);
    const span=box.width/2*(event.shape==='circle'?Math.sqrt(1-((spatialSamples.pointY-event.offsetY)*2/event.sizeH)**2):1);
    const a=X(Math.max(r.left,box.center-span)), b=X(Math.min(r.right,box.center+span));
    if (b>a) {rect(a,62,b-a,56,'#ffc66333');rect(a,116,b-a,4,'#ffc663');}
  }
  const tx=X(target.x), ty=68+target.depth;
  rect(tx-2,ty,4,136-ty,'#8d9faf');
  g.save();g.translate(tx,ty);g.rotate(Math.PI/4);
  rect(-10,-10,20,20,r.contacts.length?'#ffcb77':'#f7f2e6');rect(-5,-5,10,10,'#122335');g.restore();
  const x=X(r.x);
  rect(x-8,94,16,37,'#5fd6ba');rect(x-11,132,22,8,'#5fd6ba');
  g.fillStyle='#5fd6ba';g.beginPath();g.moveTo(x+facing*10,94);g.lineTo(x+facing*24,103);g.lineTo(x+facing*10,112);g.fill();
  if (r.wave) {
    const wx=X(r.wave.x);
    rect(wx,122,-facing*26,5,'#6893d7');rect(wx-3,58,6,70,'#78bcff');
  }
}

function tick(now) {
  draw(Math.min(end,Math.max(0,now-start)));
  if (ms>=end) stop(); else raf=requestAnimationFrame(tick);
}
el('play').onclick=()=>{
  if (playing) return stop();
  playing=true;
  el('play').textContent='暂停';
  start=performance.now()-(ms>=end?0:ms);
  raf=requestAnimationFrame(tick);
};
el('retry').onclick=()=>{stop();draw(0);};
el('time').oninput=()=>{stop();draw(+el('time').value);};
el('flip').onclick=()=>{
  facing*=-1;
  el('flip').textContent=facing===1?'朝右 →':'← 朝左';
  draw(ms);
};
for (const id of ['target','depth','wall','cut']) el(id).oninput=()=>draw(ms);
el('skill').onchange=load;
window.addEventListener('resize',()=>draw(ms));
load();
