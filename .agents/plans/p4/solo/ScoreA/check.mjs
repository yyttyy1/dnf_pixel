// Validate delivered audio, including the seam compared with typical sample steps.
import fs from 'node:fs';
import assert from 'node:assert/strict';
const base=new URL('../../../../tmp/p4-scorea/',import.meta.url);
const ids='town quay field1 field2 field3 field4 boss finale echo mist festival home'.split(' ');
assert.deepEqual(fs.readdirSync(base).sort(),ids.map(i=>i+'.wav').sort());
const db=v=>20*Math.log10(v/32768);
let total=0;
for(const id of ids){
  const data=fs.readFileSync(new URL(id+'.wav',base));
  assert.equal(data.subarray(0,4).toString(),'RIFF');assert.equal(data.subarray(8,16).toString(),'WAVEfmt ');
  assert.equal(data.readUInt16LE(20),1);assert.equal(data.readUInt16LE(22),2);assert.equal(data.readUInt32LE(24),44100);
  assert.equal(data.readUInt16LE(34),16);assert.equal(data.readUInt32LE(40),data.length-44);
  const x=new Int16Array(data.buffer,data.byteOffset+44,(data.length-44)/2);
  const seconds=x.length/88200;total+=seconds;
  let peak=0,power=0,diffs=0;
  for(let j=0;j<x.length;j++){
    peak=Math.max(peak,Math.abs(x[j]));power+=x[j]**2;
    if(j>1)diffs+=(x[j]-x[j-2])**2;
  }
  const rms=db(Math.sqrt(power/x.length)),step=Math.sqrt(diffs/(x.length-2));
  const seam=Math.max(Math.abs(x[0]-x.at(-2)),Math.abs(x[1]-x.at(-1)));
  console.log(id,...[seconds,db(peak),rms,seam/step].map(v=>v.toFixed(3)));
  assert(seconds>=20&&seconds<=35&&Math.abs(rms+19)<.5&&Math.abs(db(peak)+3)<.1&&seam/step<5,id);
}
console.log('seconds',total.toFixed(3));
