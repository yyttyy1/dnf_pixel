// This source is compiled by build.py; runtime.js has no external requests.
(() => {
  'use strict';
  const {tracks,cells,png}=/*PAYLOAD*/;
  const sheet=new Image();
  sheet.src='data:image/png;base64,'+png;
  const loaded=sheet.decode();
  const W=640,H=360, ground=259, gap=470;
  const field=document.createElement('canvas');
  field.width=W; field.height=H;
  const bg=field.getContext('2d');
  function box(x,y,w,h,color){bg.fillStyle=color;bg.fillRect(x,y,w,h);}
  // Range markers and the training post are reference points, not collision geometry.
  box(0,0,W,H,'#203746');
  for(let i=0;i<9;i++){
    box(0,28+i*23,W,23,`rgb(${31+i*2},${53+i*3},${70+i*3})`);
  }
  for(let x=-52;x<W;x+=106){
    box(x,32,8,190,'#253e4c');box(x+8,32,2,190,'#314d5b');
    box(x-2,198,12,25,'#263f4b');box(x-5,213,18,10,'#223746');
  }
  box(0,222,W,4,'#1c3442');box(0,226,W,4,'#52707b');
  box(0,230,W,82,'#2a4654');box(0,258,W,2,'#44626c');
  for(let x=6;x<W;x+=20) box(x,260,2,(x-6)%100===0?7:3,'#59727a');
  box(413,255,70,6,'#203640');box(432,247,32,12,'#514646');
  box(441,172,14,78,'#493c3e');box(444,172,8,76,'#9b7156');
  box(431,167,34,58,'#493c3e');box(434,170,28,52,'#a27f5e');
  box(438,170,20,52,'#bb9f70');
  for(let y of [174,178,211,215])box(433,y,30,3,'#65504a');
  for(let i=-9;i<=9;i++)box(439+Math.abs(i),196+i,19-2*Math.abs(i),1,'#a74e39');
  box(446,194,5,5,'#ffe1a2');box(0,308,W,52,'#0f1b24');

  function mount(container,{id,skill}) {
    if(!Object.hasOwn(tracks,id) || skill?.id!==id || !skill.phases?.length) {
      throw Error('该条目没有独立动作轨：'+id);
    }
    const frames=tracks[id],total=skill.totalMs,phases=skill.phases;
    const events=skill.events.filter(e=>e.active!==false).map(e=>{
      const p=phases[e.segmentIndex-1];
      return +(p.startMs+p.durationMs*e.at).toFixed(5);
    });
    const stops=[...new Set([0,...frames.map(f=>f[0]),...phases.map(p=>p.startMs),...events,total])].sort((a,b)=>a-b);
    const fx=window.SwordFX?.create({id,skill});
    const root=document.createElement('div');
    root.style.cssText='position:relative;width:100%;aspect-ratio:16/9;overflow:hidden;border-radius:6px;background:#142330;container-type:inline-size';
    root.innerHTML=`<canvas width="640" height="360" style="display:block;width:100%;height:100%;image-rendering:pixelated"></canvas>
      <div style="position:absolute;inset:0 0 auto 0;height:11%;background:#101e29ed;display:flex;align-items:center;gap:2%;padding:0 2%;white-space:nowrap;color:#b2c6ce;font-size:clamp(9px,3cqw,16px)">
        <span>动作示意</span><span data-phase style="color:#8fe1d2;overflow:hidden;text-overflow:ellipsis;flex:1"></span><span data-clock style="font:inherit;font-variant-numeric:tabular-nums;color:#f4cf91"></span>
      </div>
      <input type="range" min="0" step="any" value="0" aria-label="动作进度" style="position:absolute;left:2%;width:96%;height:7%;bottom:14%;padding:0;margin:0;accent-color:#f2c882;cursor:pointer">
      <div data-bar style="position:absolute;inset:auto 1% 1% 1%;height:13%;display:flex;gap:1%;align-items:stretch"></div>`;
    container.append(root);
    const canvas=root.querySelector('canvas'), ctx=canvas.getContext('2d');
    const seekbar=root.querySelector('input'),bar=root.querySelector('[data-bar]');
    const phaseText=root.querySelector('[data-phase]'),clock=root.querySelector('[data-clock]');
    canvas.setAttribute('aria-label',skill.name+' · 侧面动作示意');
    seekbar.max=total;
    const signal=new AbortController();
    function button(name,label,action) {
      const b=document.createElement('button');
      b.type='button'; b.title=label; b.textContent=name;
      b.setAttribute('aria-label',label);
      b.style.cssText='flex:1;min-width:0;padding:0;margin:0;cursor:pointer;line-height:1;border-radius:4px;white-space:nowrap;font-size:clamp(9px,3.3cqw,15px);color:#e5f2f0';
      b.addEventListener('click',action,{signal:signal.signal});
      bar.append(b); return b;
    }
    let ms=0,prev=-1,cycle=0,playing=!window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let speed=1,sound=false,effects=!!fx,mirror=false,decoded=false,dead=false,raf=0,stamp=null,rest=0;
    const toggle=button('暂停','播放或暂停',()=>playing?pause():play());
    button('重播','从头重播',replay);
    button('上帧','上一个关键帧',()=>step(-1));
    button('下帧','下一个关键帧',()=>step(1));
    const rate=button('1×','切换播放速度',()=>{
      speed=speed===1?.5:speed===.5?.25:1;rate.textContent=speed+'×';
    });
    const flip=button('镜像','左右镜像',()=>{mirror=!mirror;draw();});
    const layer=button('特效','开关特效',()=>{effects=!effects;draw();});
    const audio=button('声音','开关声音',()=>{
      sound=!sound && !!fx?.unlock();draw();
      if(sound) replay();
    });
    layer.disabled=audio.disabled=!fx;
    seekbar.addEventListener('input',()=>seek(+seekbar.value),{signal:signal.signal});

    function getState() {
      const [at,pose,dx,height]=frames.findLast(f=>f[0]<=ms);
      const index=phases.findLastIndex(p=>p.startMs<=ms);
      const phase=phases[index];
      const x=186+dx,y=ground-height,cell=cells[pose];
      const remaining=phase.startMs+phase.durationMs-ms;
      return {id,ms,prevMs:prev,totalMs:total,segmentIndex:index+1,phase,pose,at,
        progress:(ms-phase.startMs)/phase.durationMs,
        canCancel:remaining>0 && remaining<=phase.cancelWindowMs,
        x,y,handX:x+cell[6],handY:y+cell[7],tipX:x+cell[8],tipY:y+cell[9],
        targetX:448,targetY:ground,playing,sound,effects,mirror,speed,cycle,
        muted:!sound,loop:cycle,w:W,h:H,dir:1};
    }
    function draw(scrubbing=false) {
      if(dead || !decoded)return;
      const state=getState();
      const {phase,segmentIndex,pose,x,y,canCancel}=state;
      const [sx,sy,w,h,dx,dy]=cells[pose];
      ctx.save();
      if(mirror){ctx.translate(W,0);ctx.scale(-1,1);}
      ctx.imageSmoothingEnabled=false;
      ctx.drawImage(field,0,0);
      const shadow=42-Math.floor((ground-y)/6);
      ctx.fillStyle='#172d3a';ctx.fillRect(x-shadow,ground-2,shadow*2,5);ctx.fillRect(x-shadow+7,ground-4,shadow*2-14,9);
      fx?.draw(ctx,{...state,skill,seek:scrubbing});
      ctx.drawImage(sheet,sx,sy,w,h,x+dx,y+dy,w,h);
      ctx.restore();
      prev=ms;
      phaseText.textContent=`${segmentIndex}/${phases.length} · ${phase.id}${canCancel?' · 可取消':''}`;
      clock.textContent=`${Math.floor(ms)} / ${total} ms`;
      seekbar.value=ms;
      toggle.textContent=playing?'暂停':'播放';
      for(const [btn,on] of [[flip,mirror],[layer,effects],[audio,sound]]){
        btn.setAttribute('aria-pressed',String(on));
        btn.style.background=on?'#24534f':'#1b3040';btn.style.borderColor=on?'#579f91':'#30485c';
      }
    }
    function advance(now){
      raf=0;
      if(dead||!playing)return;
      const dt=stamp===null?0:Math.min(100,now-stamp);
      stamp=now;
      if(ms>=total){
        rest+=dt;
        if(rest>=gap){rest=0;ms=0;prev=-1;cycle++;draw();}
      }else{
        ms=Math.min(total,ms+dt*speed);draw();
      }
      schedule();
    }
    function schedule(){
      if(decoded && playing && !dead && !raf)raf=requestAnimationFrame(advance);
    }
    function replay(){if(dead)return;ms=0;prev=-1;rest=0;cycle++;playing=true;stamp=null;draw();schedule();}
    function play(){
      if(dead||playing)return;
      if(ms===total || ms===0)return replay();
      playing=true;stamp=null;draw();schedule();
    }
    function halt(){playing=false;cancelAnimationFrame(raf);raf=0;stamp=null;rest=0;}
    function pause(){halt();draw();}
    function seek(value){
      if(dead||!Number.isFinite(value))return;
      halt();ms=Math.min(total,Math.max(0,value));draw(true);
    }
    function step(count=1){
      if(!Number.isInteger(count)||!count)return;
      const i=count>0 ? stops.findLastIndex(v=>v<=ms) : stops.findIndex(v=>v>=ms);
      seek(stops[Math.max(0,Math.min(stops.length-1,i+count))]);
    }
    function destroy(){
      if(dead)return;
      dead=true;halt();signal.abort();fx?.destroy();root.remove();
    }
    const ready=loaded.then(()=>{if(dead)return;decoded=true;draw();schedule();});
    return {ready,destroy,play,pause,seek,step,replay,getState};
  }
  window.SwordPreview=Object.freeze({mount});
})();
