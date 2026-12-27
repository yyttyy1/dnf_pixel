// Check delivered PCM, not the in-memory mix. No manifests next to the music.
import { readdirSync, readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
const folder=new URL('../../../../tmp/p4-scoreb/',import.meta.url);
const tracks='town quay field1 field2 field3 field4 boss finale echo mist festival home'.split(' ');
assert.deepEqual(readdirSync(folder).sort(),tracks.map(id=>id+'.wav').sort());
const dB=x=>20*Math.log10(x);
let seconds=0;
for(const id of tracks) {
  const wav=readFileSync(new URL(id+'.wav',folder));
  assert.equal(wav.toString('ascii',0,4),'RIFF');assert.equal(wav.toString('ascii',8,16),'WAVEfmt ');
  assert.equal(wav.toString('ascii',36,40),'data');
  assert.deepEqual([4,16,24,28,40].map(i=>wav.readUInt32LE(i)),[wav.length-8,16,44100,176400,wav.length-44]);
  assert.deepEqual([20,22,32,34].map(i=>wav.readUInt16LE(i)),[1,2,4,16]);
  const n=(wav.length-44)/4,dur=n/44100;
  assert(Number.isInteger(n)&&dur>=20&&dur<=35);seconds+=dur;
  const sample=(i,c)=>wav.readInt16LE(44+i*4+c*2)/32768;
  let sum=0,peak=0,side=0;
  const seam=[];
  for(let c=0;c<2;c++) {
    let prev=sample(n-1,c),dc=0,d2=0;
    const jump=Math.abs(prev-sample(0,c));
    for(let i=0;i<n;i++) {
      const v=sample(i,c);
      dc+=v;sum+=v*v;peak=Math.max(peak,Math.abs(v));
      d2+=(v-prev)**2;prev=v;
      if(c===0)side+=(v-sample(i,1))**2;
    }
    assert(Math.abs(dc/n)<.0001);
    seam.push(jump/Math.sqrt(d2/n));
  }
  const rms=dB(Math.sqrt(sum/(n*2))),pk=dB(peak),width=dB(Math.sqrt(side/(sum*2)));
  console.log(`${id.padEnd(10)} ${dur.toFixed(2)}s   rms ${rms.toFixed(2)}  peak ${pk.toFixed(2)}  side ${width.toFixed(1)}  edge / rms delta ${seam.map(x=>x.toFixed(2)).join(' / ')}`);
  assert(Math.abs(rms+19)<.4&&Math.abs(pk+3)<.4);
  assert(width>-32&&width<-2);
  assert(Math.max(...seam)<5);
}
console.log(`${tracks.length} tracks, ${seconds.toFixed(2)} s`);
