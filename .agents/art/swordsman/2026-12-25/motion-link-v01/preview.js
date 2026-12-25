const $=id=>document.getElementById(id);
const cv=document.querySelector('canvas'), ctx=cv.getContext('2d');
const m=SwordMotion.create(), cache={}, keys=new Set();
const names={idle:'斜站',start:'起步',walk:'慢走',accel:'提速',run:'奔跑',brake:'刹步',stop:'回正',turn:'转身'};
let camera=0,playing=true, demo=false, prev,ready=false;
const script=[[360,0],[1190,1],[2210,1,true],[2860,0],[3420,-1],[4150,-1,true],[5160,1],[5650,0]];
function advance(dt){
  while(dt>0){
    const line=demo && script.find(([end])=>end>m.frame.ms);
    if(demo&&!line){demo=false;$('demo').textContent='再演示一轮';}
    const interval=line?Math.min(dt,line[0]-m.frame.ms):dt;
    const dir=keys.has('ArrowRight')-keys.has('ArrowLeft');
    m.step(interval,line?line[1]:dir,line?line[2]:keys.has('ShiftLeft')||keys.has('ShiftRight'));
    dt-=interval;
  }
}
function draw(){
  if(!ready)return;
  const f=m.frame;
  camera=Math.max(f.x-108,Math.min(f.x+108,camera));
  const x=240+f.x-camera;
  ctx.fillStyle='#253753';ctx.fillRect(0,0,480,224);
  ctx.fillStyle='#20304a';ctx.fillRect(0,166,480,58);
  ctx.fillStyle='#182740';ctx.fillRect(0,192,480,32);
  ctx.fillStyle='#364969';ctx.fillRect(0,191,480,1);
  for(let d=Math.floor((camera-240)/24)*24; d<=camera+240;d+=24){
    const px=240+d-camera, major=d%120===0;
    ctx.fillStyle=major?'#8196af':'#556a86';ctx.fillRect(px,185,1,major?12:6);
    if(major){ctx.font='11px monospace';ctx.textAlign='center';ctx.fillText(d,px,213);}
  }
  const air=!Object.keys(f.contacts).length;
  ctx.fillStyle='#162238';ctx.beginPath();ctx.ellipse(x,179,air?26:36,3,0,0,Math.PI*2);ctx.fill();
  ctx.save();ctx.translate(x,0);ctx.scale(f.face,1);ctx.drawImage(cache[f.path],-128,0);ctx.restore();
  if($('pins').checked){
    for(const [label,[p,y]] of Object.entries(f.contacts)){
      ctx.fillStyle=label.endsWith('R')?'#ffcc76':'#84dbd2';
      ctx.fillRect(239+p-camera,y+1,3,3);
    }
  }
  $('pose').textContent=(f.face===1?'→  ':'←  ')+names[f.state];
  $('frame').textContent=f.id+'　·　'+Math.floor(f.ms)+' ms';
  $('travel').textContent='位置 '+f.x+' px';
}
function playback(on){playing=on;prev=undefined;$('pause').textContent=on?'暂停':'继续';}
function reset(auto){
  m.reset();camera=0;keys.clear();demo=auto;
  $('demo').textContent=demo?'重播演示':'演示一轮';playback(true);draw();
}
$('demo').onclick=()=>reset(true);
$('pause').onclick=()=>playback(!playing);
$('reset').onclick=()=>reset(false);
$('single').onclick=()=>{playback(false);advance(m.frame.remaining);draw();};
$('pins').onchange=draw;
$('scale').onchange=()=>{cv.style.width=480*Number($('scale').value)+'px';};
$('scale').value=innerWidth>=960?'2':'1';$('scale').onchange();
const supported=['ArrowLeft','ArrowRight','ShiftLeft','ShiftRight','Space','Period'];
window.addEventListener('keydown',e=>{
  if(!supported.includes(e.code)||e.target.tagName==='SELECT')return;
  e.preventDefault();if(e.repeat)return;
  if(e.code==='Space')return $('pause').click();
  if(e.code==='Period')return $('single').click();
  demo=false;$('demo').textContent='演示一轮';keys.add(e.code);
});
window.addEventListener('keyup',e=>keys.delete(e.code));
window.addEventListener('blur',()=>{keys.clear();prev=undefined;});
document.addEventListener('visibilitychange',()=>{prev=undefined;});
function animate(now){
  if(playing && prev!==undefined)advance(Math.min(120,now-prev)*Number($('speed').value));
  prev=now;draw();requestAnimationFrame(animate);
}
Promise.all(SwordMotion.paths.map(path=>new Promise((ok,bad)=>{
  const pic=cache[path]=new Image();pic.onload=ok;pic.onerror=()=>bad(path);pic.src=path;
}))).then(()=>{ready=true;draw();requestAnimationFrame(animate);})
  .catch(path=>{$('pose').textContent='无法读取 '+path;});
