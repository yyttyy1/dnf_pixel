import {mkdirSync,writeFileSync,readFileSync,existsSync,cpSync,copyFileSync} from 'node:fs';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {join} from 'node:path';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createFrame,painterFor,clearFrame,composite} from '../../../skills/pixelfx/engine/src/core/index.js';
import {encodePNG} from '../../../skills/pixelfx/engine/tools/lib/png.mjs';
import {colors} from './common.mjs';
const base=fileURLToPath(new URL('../',import.meta.url)), root=join(base,'fx-four-recovery');
const candidate=join(base,'../../plans/m4/data-bridge/candidate');
const table=JSON.parse(readFileSync(join(candidate,'Assets/Data/CombatConfig.json'),'utf8'));
const names=['whirlwind','parry','skyfall','edge-storm'];
const cfg=names.map((name,i)=>({name,folder:`F${i+5}-${name}`,src:i===3?'actor-wave':name}));
const engine=join(root,'engine'),vendor=join(base,'../../skills/pixelfx/engine');
const run=(args)=>{const child=spawnSync(process.execPath,args,{cwd:engine,encoding:'utf8'});if(child.status)throw Error(child.stderr+child.stdout);return child.stdout;};
const write=(file,obj)=>writeFileSync(file,JSON.stringify(obj,null,2)+'\n');
const draft=process.argv.includes('--draft');
if(!draft){
  for(const folder of ['src/core','tools'])cpSync(join(vendor,folder),join(engine,folder),{recursive:true});
  copyFileSync(join(vendor,'package.json'),join(engine,'package.json'));
  mkdirSync(join(engine,'src/fx/dnf'),{recursive:true});
  for(const c of cfg){
    const file=join(engine,'src/fx/dnf',`${c.name}.js`);
    if(!existsSync(file))run(['tools/new.mjs',`dnf/${c.name}`]);
    writeFileSync(file,`export {meta,draw,drawBack} from '../../../../../${c.folder}/source/${c.src}.mjs';\n`);
  }
  const check=run(['tools/check.mjs',...names.map(n=>'dnf/'+n)]);
  console.log(check);writeFileSync(join(root,'pixelfx-check.txt'),check);
  console.log(run(['tools/render.mjs',...names.map(n=>'dnf/'+n),'--no-actor','--max','8','--zoom','1','--sheet']));
}
for(const {folder,name,src} of cfg){
  const dir=join(base,folder), fx=await import(pathToFileURL(join(dir,'source',src+'.mjs')));
  const {origin:pivot,size:[w,h]}=fx.meta, id='swordsman_'+name.replaceAll('-','_');
  const skill=table.skills.find(s=>s.id===id);assert.ok(skill&&skill.interruptible&&!skill.moveAllowed&&skill.facing==='input');
  const segments=[],events=[];let ms=0;
  for(const seg of skill.segments){
    const anim=table.animations.find(a=>a.id===seg.anim),duration=anim.frames.length*anim.frameMs*seg.durationScale;
    segments.push({id:seg.id,atMs:ms,duration,carrier:seg.carrier,cancelWindow:seg.cancelWindow});
    for(const e of seg.events.filter(e=>e.type==='hitbox'&&e.active))events.push({...e,activeMs:ms+duration*e.at,wallMsIfAllHit:ms+duration*e.at+events.reduce((n,x)=>n+x.hitstopMs,0)});
    ms+=duration;
  }
  assert.deepEqual(events.map(e=>e.activeMs),fx.cuts); assert.equal(ms,fx.keys.at(-1));
  const columns=6,rows=Math.ceil((fx.keys.length-1)/columns),W=w*columns,H=h*rows;
  const frames=fx.keys.slice(0,-1).map((activeMs,i)=>({filename:`${name}-${i}`,frame:{x:i%columns*w,y:Math.floor(i/columns)*h,w,h},duration:fx.keys[i+1]-activeMs,activeMs,segment:segments.findLast(s=>s.atMs<=activeMs).id,event:fx.cuts.indexOf(activeMs)+1||null,hitSource:fx.cuts.findLastIndex(x=>x<=activeMs)+1||null}));
  const out={frames,meta:{image:'atlas.png',format:'RGBA8888',size:{w:W,h:H},scale:'1',pixelfx:{id,name:fx.meta.name,frames:frames.length,frameSize:[w,h],pivot,columns,loop:false,fps:null,variableFrameMs:true}},skillId:id,name:skill.name,source:`source/${src}.mjs`,status:'review',direction:fx.hint,ppu:32,palette:colors,pivot,frameSize:[w,h],segments,events,activeMs:ms,allHitMs:ms+events.reduce((n,e)=>n+e.hitstopMs,0),samples:fx.samples,layers:{back:'layers/back.png',front:'layers/front.png',hit:'layers/hit.png'},placement:{anchor:'actor foot root',coords:'px; +x right, +y down; left: reflect around foot root',unityPivot:[pivot[0]/w,1-pivot[1]/h],direction:'Facing at each event; hold that facing throughout its stop',onInterrupted:'drop all layers and remaining events immediately',onHit:'freeze current frame for absolute hitstopMs; hit.png only for the last confirmed event',onMiss:'skip hit.png and freeze; atlas.png is back + front only',guardWindowMs:name==='parry'?[0,300]:null}};
  mkdirSync(join(dir,'layers'),{recursive:true});mkdirSync(join(dir,'preview'),{recursive:true});
  const shade=createFrame(w,h);
  function paint(f,fn,at){const p=painterFor(clearFrame(f));p.place(...pivot);fn(p,at/1000,fx.meta.options);return composite(f,new Uint8ClampedArray(f.w*f.h*4));}
  const medians=[];
  for(const [layer,fn] of Object.entries({back:fx.drawBack,front:fx.draw,hit:fx.hit})){
    const buf=new Uint8ClampedArray(W*H*4),pad=24,wide=createFrame(w+2*pad,h+2*pad,-pad,-pad);
    assert(!paint(shade,fn,ms).some(x=>x),'unclean end');
    for(const {frame,activeMs} of frames){
      const data=paint(shade,fn,activeMs);
      if(!draft){
        assert.deepEqual(data,paint(shade,fn,activeMs));
        const full=paint(wide,fn,activeMs);
        for(let y=0;y<wide.h;y++)for(let x=0;x<wide.w;x++)if(x<pad||x>=w+pad||y<pad||y>=h+pad){if(full[(y*wide.w+x)*4+3]>0)throw Error(`${folder} ${layer} spills at ${activeMs} ms ${x-pad},${y-pad}`);}
      }
      for(let y=0;y<h;y++)buf.set(data.subarray(y*w*4,(y+1)*w*4),((frame.y+y)*W+frame.x)*4);
    }
    writeFileSync(join(dir,out.layers[layer]),encodePNG(W,H,buf));
  }
  if(!draft){
    for(let n=0;n<11;n++)for(const f of frames){
      const p=painterFor(clearFrame(shade));p.place(...pivot);const start=performance.now();
      for(const fn of [fx.drawBack,fx.draw,fx.hit])fn(p,f.activeMs/1000,fx.meta.options);
      if(n>2)medians.push(performance.now()-start);
    }
    medians.sort((a,b)=>a-b);
    write(join(dir,'draw-check.json'),{samples:medians.length,medianMs:+medians[Math.floor(medians.length*.5)].toFixed(4),p95Ms:+medians[Math.floor(medians.length*.95)].toFixed(4),maximumMs:+medians.at(-1).toFixed(4),identicalRerenders:true,spillPixels24pxMargin:0,clearAtEnd:true});
  }
  write(join(dir,'atlas.json'),out);
  console.log(folder,frames.length,ms,out.allHitMs);
}
