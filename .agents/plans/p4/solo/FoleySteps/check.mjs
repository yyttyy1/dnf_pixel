// Read packaged WAVs, independent of the synthesis pipeline.
import { readFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';

const out = new URL('../../../../tmp/p4-foleysteps/',import.meta.url);
let count=0, min=0, max=-100;
function inspect(path,ms,n=1) {
  const buf=readFileSync(new URL(path+'.wav',out));
  const ascii=i=>buf.toString('ascii',i,i+4);
  assert.deepEqual([0,8,12,36].map(ascii),['RIFF','WAVE','fmt ','data']);
  assert.deepEqual([4,16,24,28,40].map(i=>buf.readUInt32LE(i)),[buf.length-8,16,44100,88200,buf.length-44]);
  assert.deepEqual([20,22,32,34].map(i=>buf.readUInt16LE(i)),[1,1,2,16]);
  const length=Math.round(44.1*ms*n);
  assert.equal(buf.length,44+2*length);
  let peak=0, weighted=0, bass=0, treble=0, power=0;
  const floor=Array(n).fill(0), starts=Array(n).fill(null);
  for(let i=0;i<length;++i) {
    const x=buf.readInt16LE(44+2*i)/32768, frame=Math.floor(i/(length/n));
    if(i<4 || i>=length-4) assert.equal(x,0,path+' seam');
    floor[frame]=Math.max(floor[frame],Math.abs(x));
    if(Math.abs(x)>.01 && starts[frame]===null) starts[frame]=i/44.1-frame*ms;
    peak=Math.max(peak,Math.abs(x));
    // A rough monitor comparison only: roll off bass at 110 Hz and
    // emphasize the upper mids above 1.6 kHz. Not a LUFS meter.
    bass+=.01555*(x-bass); treble+=.204*(x-treble);
    power+=x*x;
    weighted+=(x-bass+.55*(x-treble))**2;
  }
  const dB=20*Math.log10(peak);
  assert(dB>-7.1 && dB< -4.9, path+' peak');
  assert(floor.every(v=>v>.24) && starts.every(t=>t!==null && t>=0 && t<26),path+' timing');
  min=Math.min(min,dB); max=Math.max(max,dB); ++count;
  const db=v=>(10*Math.log10(v/length)).toFixed(2);
  if(n>1) console.log(path,'RMS',db(power),'monitor',db(weighted));
}
for(const design of 'abc') {
  for(const path of ['walk','dirt']) inspect(`${design}/${path}`,600,8);
  for(const path of ['run','wood']) inspect(`${design}/${path}`,210,24);
  for(const floor of ['stone','wood','dirt']) for(const gait of ['walk','run']) {
    for(const foot of 'LR') for(const take of [1,2,3,4]) {
      inspect(`variations/${design}/${floor}_${gait}_${foot}_0${take}`,gait==='walk'?452:194);
    }
  }
}
console.log(count,'WAVs OK. Peak range:',min.toFixed(2),'to',max.toFixed(2),'dBFS');
