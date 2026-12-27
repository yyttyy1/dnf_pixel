// Read the actual artifacts, not rendering buffers. Fail fast on malformed or abrupt loops.
import {readFileSync,readdirSync} from 'node:fs';
import {scores} from './scores.mjs';
import assert from 'node:assert/strict';
const root=new URL('../../../../tmp/p4-scorec/',import.meta.url);
const db=v=>20*Math.log10(v);
assert.deepEqual(readdirSync(root).sort(),Object.keys(scores).map(id=>id+'.wav').sort());
console.log('id          sec   peak     RMS    L/R corr   seam/RMSΔ   seam/maxΔ(±20 ms)');
for(const [id,s] of Object.entries(scores)){
 const b=readFileSync(new URL(id+'.wav',root));
 assert.equal(b.toString('ascii',0,4),'RIFF');assert.equal(b.toString('ascii',8,16),'WAVEfmt ');
 assert.equal(b.readUInt32LE(4),b.length-8);assert.equal(b.readUInt32LE(40),b.length-44);
 assert.equal(b.readUInt16LE(20),1);assert.equal(b.readUInt16LE(22),2);
 assert.equal(b.readUInt32LE(24),44100);assert.equal(b.readUInt16LE(34),16);
 const x=new Int16Array(b.buffer,b.byteOffset+44,(b.length-44)/2), n=x.length/2;
 assert.equal(n,Math.round(44100*60/s.bpm*(s.beats??4)*s.ch.split(' ').length));
 const sec=n/44100;assert(sec>=20&&sec<=35);
 let p=0,l=0,r=0,lr=0,d=0,local=0;
 const seam=Math.max(Math.abs(x[0]-x[x.length-2]),Math.abs(x[1]-x[x.length-1]));
 for(let j=0;j<x.length;j+=2){
   const a=x[j],b=x[j+1];p=Math.max(p,Math.abs(a),Math.abs(b));
   l+=a*a;r+=b*b;lr+=a*b;
   if(j>=2){
    const dl=a-x[j-2],dr=b-x[j-1];d+=dl*dl+dr*dr;
    if(j<=1764||j>=x.length-1764)local=Math.max(local,Math.abs(dl),Math.abs(dr));
   }
 }
 const peak=db(p/32768),rms=db(Math.sqrt((l+r)/x.length)/32768),corr=lr/Math.sqrt(l*r),jump=seam/Math.sqrt(d/x.length);
 console.log(id.padEnd(10),sec.toFixed(3),peak.toFixed(2),' ',rms.toFixed(2),' ',corr.toFixed(3),'     ',jump.toFixed(2),'       ',(seam/local).toFixed(3));
 assert(Math.abs(peak+3)<.2&&Math.abs(rms+19)<.025);
 assert(corr>.15&&corr<.9999&&Math.abs(db(Math.sqrt(l/r)))<2);
 assert(jump<4&&seam<local);
}
