// Run with node build.mjs. The shared skill stays read-only; all working copies are local.
import { cpSync, mkdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { join, resolve } from 'node:path';
import { execFileSync } from 'node:child_process';
import { strict as assert } from 'node:assert';

const dir = fileURLToPath(new URL('.',import.meta.url));
const engine = resolve(dir,'../../../tmp/p4-slash/engine');
const source = resolve(dir,'../../../skills/pixelfx/engine');
const dest = join(engine,'src/fx/dnf');
const resources = join(dir,'Resources/P4/slash');
for (const d of [dest,resources]) mkdirSync(d,{recursive:true});
for (const part of ['src/core','tools','package.json','LICENSE','NOTICE.md'])
  cpSync(join(source,part),join(engine,part),{recursive:true});
cpSync(join(dir,'blades.js'),join(dest,'_blades.js'));
const load = file=>import(pathToFileURL(join(engine,file)).href);
const {loadEffect,renderFrames,canvas} = await load('tools/lib/fxlib.mjs');
const {encodePNG} = await load('tools/lib/png.mjs');
const {moves} = await load('src/fx/dnf/_blades.js');
const ids = moves.map((move,i)=>{
  const id = `p4-sword-${i}`;
  writeFileSync(join(dest,id+'.js'),`import {make} from './_blades.js';\nexport const {meta,draw} = make(${i});\n`);
  return 'dnf/'+id;
});
const N=128, W=N*6, H=N*ids.length;
const data = new Uint8ClampedArray(W*H*4);
const board = canvas(W+40,H,[17,22,37,255]);
const metrics=[];
for(const [r,id] of ids.entries()) {
  const fx = await loadEffect(id);
  const {frames}=renderFrames(fx);
  if(!fx.meta.loop) assert(!frames[6].clear.some(v=>v),'one-shot lingered');
  board.text(String(r+1).padStart(2,'0'),9,r*N+60,2,[244,202,115]);
  const previous = [];
  for(let c=0;c<6;c++) {
    const img=frames[c].clear;
    // Let the final fragments disappear on both lit and dark backdrops without pixel dithering.
    if(!fx.meta.loop && c>=4) {
      for(let k=3;k<img.length;k+=4) img[k]*=c===4?.82:.49;
    }
    let area=0, weight=0, border=0, focus=0;
    for(let y=0;y<N;y++) {
      data.set(img.subarray(y*N*4,(y+1)*N*4),((r*N+y)*W+c*N)*4);
      for(let x=0;x<N;x++) {
        const a=img[(y*N+x)*4+3];
        if(a>95) area++;
        if(x<1||y<1||x>=127||y>=127) border=Math.max(a,border);
        if(Math.abs(x-64)<6 && Math.abs(y-64)<6) focus=Math.max(focus,a);
        weight+=a;
      }
    }
    assert(area>0 && !border,`${id} frame ${c}: area ${area}, border ${border}`);
    if(c===1) assert(focus>180,`${id}: hit off center`);
    assert(!previous.some(a=>Buffer.from(img).equals(a)),`${id}: duplicate frame`);
    previous.push(Buffer.from(img));
    metrics.push([r,c,area,weight,focus]);
    board.rect(40+c*N,r*N,N-1,N-1,(r+c)%2 ? [38,49,71,255]:[24,32,51,255]);
    board.paste(img,N,N,40+c*N,r*N);
  }
}
writeFileSync(join(engine,'metrics.json'),JSON.stringify(metrics));
writeFileSync(join(dir,'preview.png'),board.png());
if(process.argv.includes('--check')) {
  execFileSync(process.execPath,['tools/check.mjs',...ids],{cwd:engine,stdio:'inherit'});
  execFileSync(process.execPath,['tools/render.mjs',...ids,'--sheet','--zoom','1'],{cwd:engine,stdio:'inherit'});
}
writeFileSync(join(resources,'skills.png'),encodePNG(W,H,data));
console.log(`${metrics.length} unique per-row frames; clear outside rim; all hit frames centered.`);
