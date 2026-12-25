// Rebuild the transparent sprite sheets for F8. All images are rendered by project pixelfx.
import { mkdirSync, writeFileSync } from 'node:fs';
import { createFrame, clearFrame, painterFor, composite } from '../../../../skills/pixelfx/engine/src/core/index.js';
import { encodePNG } from '../../../../skills/pixelfx/engine/tools/lib/png.mjs';
import { wave, waveTimes, waveSize, wavePivot, charge, chargeTimes, chargeSize, chargePivot } from './edge-storm.mjs';

const root = new URL('../', import.meta.url).pathname.replace(/^\//, '');
const width = 384, height = 192, fps = 60;
mkdirSync(`${root}/layers`, { recursive: true });
mkdirSync(`${root}/preview`, { recursive: true });
const exportPixels = f => composite(f, new Uint8ClampedArray(f.w*f.h*4), null);
const save = (path,w,h,data) => writeFileSync(path,encodePNG(w,h,data));

function frame(render,w,h) {
  const f=createFrame(w,h); render(painterFor(clearFrame(f))); return exportPixels(f);
}
function pack(items,w,h,columns,path) {
  const rows=Math.ceil(items.length/columns), data=new Uint8ClampedArray(w*columns*h*rows*4);
  items.forEach((item,i)=>{
    const sx=i%columns*w, sy=Math.floor(i/columns)*h;
    for(let y=0;y<h;y++) data.set(item.subarray(y*w*4,(y+1)*w*4),((sy+y)*w*columns+sx)*4);
  });
  save(path,w*columns,h*rows,data);
  return {columns,rows,frame:w===waveSize[0]?'wave':null,cell:[w,h]};
}

const frames = [];
const waveDurations=[112,120,146];
for(let waveIndex=0;waveIndex<3;waveIndex++) for(const layer of ['back','front']) {
  const times=waveTimes.filter(ms=>ms<waveDurations[waveIndex]).concat(waveDurations[waveIndex]);
  const list=times.map(ms=>frame(p=>{p.place(wavePivot[0],wavePivot[1]);wave(p,waveIndex,ms,layer,3)},...waveSize));
  const path=`${root}/layers/wave-${waveIndex+1}-${layer}.png`;
  const layout=pack(list,...waveSize,6,path);
  frames.push({id:`wave-${waveIndex+1}-${layer}`,path:path.replaceAll('\\','/'),...layout,ms:times,durationMs:[...times.slice(1).map((v,i)=>v-times[i]),0],rects:times.map((_,i)=>({x:i%6*waveSize[0],y:Math.floor(i/6)*waveSize[1],w:waveSize[0],h:waveSize[1]})),pivot:wavePivot,anchor:'actor.x + Facing * OffsetX; actor.y - 30',flip:'mirror current facing around the strike centre'});
}
for(const layer of ['back','front']) {
  const list=chargeTimes.map(ms=>frame(p=>{p.place(chargePivot[0],chargePivot[1]);charge(p,ms,layer,3)},...chargeSize));
  const layout=pack(list,...chargeSize,6,`${root}/layers/charge-${layer}.png`);
  frames.push({id:`charge-${layer}`,path:`${root}/layers/charge-${layer}.png`,...layout,ms:chargeTimes.slice(),durationMs:[...chargeTimes.slice(1).map((v,i)=>v-chargeTimes[i]),0],rects:chargeTimes.map((_,i)=>({x:i%6*chargeSize[0],y:Math.floor(i/6)*chargeSize[1],w:chargeSize[0],h:chargeSize[1]})),pivot:chargePivot,anchor:'H7/v02/B1 Tip relative to the fixed foot root; sample only, body stays external'});
}
writeFileSync(`${root}/sheet.json`,JSON.stringify({schema:'dnf-pixelfx-sprite-atlas-v1',status:'sample',fps,ppu:32,canvas:'H7/v02/B1 reference 256x192; gameplay anchor is body foot root',palette:{edge:'#dff8ff',ice:'#a2eaf8',energy:'#46b6dd',shadow:'#286394',ink:'#183755'},strikeEvents:[
  {skill:'swordsman_edge_storm',segment:2,index:1,at:0.1,activeMs:260,hitstopMs:25,offsetX:64,offsetY:-30,size:[128,52]},
  {skill:'swordsman_edge_storm',segment:2,index:2,at:0.5,activeMs:420,hitstopMs:25,offsetX:112,offsetY:-30,size:[128,52]},
  {skill:'swordsman_edge_storm',segment:2,index:3,at:0.9,activeMs:580,hitstopMs:45,offsetX:160,offsetY:-30,size:[128,52]}],
  hitTicks:{whiff:[32,51,70],allHits:[32,54,76]},castEndTicks:{whiff:104,allHits:115},frames},null,2)+'\n');
console.log(`built ${frames.length} RGBA atlases and ${frames.reduce((n,f)=>n+f.ms.length,0)} unique frames`);
