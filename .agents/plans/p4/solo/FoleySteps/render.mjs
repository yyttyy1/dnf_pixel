import { mkdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join, dirname } from 'node:path';
import { db, peak, random, samples, SR } from './foley.mjs';
import { step } from './steps.mjs';

const output=fileURLToPath(new URL('../../../../tmp/p4-foleysteps/',import.meta.url));
const log=x=>20*Math.log10(x);

function writeWav(name,pcm) {
  const path=join(output,name+'.wav');
  mkdirSync(dirname(path),{recursive:true});
  const buf=Buffer.alloc(44+pcm.length*2);
  buf.write('RIFF'); buf.writeUInt32LE(buf.length-8,4);
  buf.write('WAVEfmt ',8); buf.writeUInt32LE(16,16);
  buf.writeUInt16LE(1,20); buf.writeUInt16LE(1,22);
  buf.writeUInt32LE(SR,24); buf.writeUInt32LE(SR*2,28);
  buf.writeUInt16LE(2,32); buf.writeUInt16LE(16,34);
  buf.write('data',36); buf.writeUInt32LE(buf.length-44,40);
  for(let i=0; i<pcm.length; ++i) {
    if(!Number.isFinite(pcm[i])) throw new Error(name+' invalid sample');
    buf.writeInt16LE(Math.round(32767*pcm[i]),44+i*2);
  }
  writeFileSync(path,buf);
}

function sequence(bank, run) {
  const n=run?24:8, interval=run?210:600;
  const out=new Float64Array(samples(interval*n));
  // The three boots take the exact same route. Each foot shuffles its own
  // four takes and never repeats on consecutive strikes of the same foot.
  const order=[0,2,3,0,1,3,2,1, 1,3,0,2,2,1,3,0, 2,1,0,3,3,2,1,0];
  const r=random(0xad29191);
  for(let i=0; i<n; ++i) {
    const clip=bank[i%2][order[i]];
    const drift=run?r(-4,4):r(-11,11);
    const start=samples(interval*i+(run?5:12)+drift);
    const rate=r(.983,1.018), gain=db(r(-1.35,.48)+.52*Math.sin(i*1.13));
    for(let j=0; j*rate<clip.length-1; ++j) {
      const pos=j*rate, k=Math.floor(pos);
      out[(start+j)%out.length] += gain*(clip[k]+(pos-k)*(clip[k+1]-clip[k]));
    }
  }
  const gain=db(-6)/peak(out);
  return out.map(v=>v*gain);
}

for(const design of 'abc') {
  for(const floor of ['stone','wood','dirt']) {
    for(const gait of ['walk','run']) {
      const bank=['R','L'].map(foot=>[1,2,3,4].map(take=>{
        const clip=step(design,floor,gait,foot,take);
        writeWav(`variations/${design}/${floor}_${gait}_${foot}_0${take}`,clip);
        return clip;
      }));
      if((floor==='wood' && gait!=='run') || (floor==='dirt' && gait!=='walk')) continue;
      const name=design+'/'+(floor==='stone'?gait:floor);
      const pcm=sequence(bank,gait==='run');
      writeWav(name,pcm);
      const rms=Math.sqrt(pcm.reduce((n,x)=>n+x*x,0)/pcm.length);
      console.log(name,(pcm.length/SR).toFixed(2)+'s',log(peak(pcm)).toFixed(1)+' peak',log(rms).toFixed(1)+' RMS');
    }
  }
}
