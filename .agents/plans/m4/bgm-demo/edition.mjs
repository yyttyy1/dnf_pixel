// Companion previews: join actual PCM bytes in memory, no resampling, gap or fades.
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import {join} from 'node:path';
const root=fileURLToPath(new URL('.',import.meta.url));
const hash=b=>createHash('sha256').update(b).digest('hex');
const {tracks,rate}=JSON.parse(fs.readFileSync(join(root,'verification.json')));
const half=6*rate*4, samples={};
fs.mkdirSync(join(root,'seams'),{recursive:true});
for(const {id,title,seconds,sha256} of tracks){
  const wav=fs.readFileSync(join(root,id+'.wav'));
  assert.equal(hash(wav),sha256);
  const seam=Buffer.concat([wav.subarray(0,44),wav.subarray(-half),wav.subarray(44,44+half)]);
  seam.writeUInt32LE(seam.length-8,4); seam.writeUInt32LE(seam.length-44,40);
  const file=join(root,'seams',id+'.wav');
  fs.writeFileSync(file,seam);
  const bytes=fs.readFileSync(file);
  assert.ok(bytes.subarray(44,44+half).equals(wav.subarray(-half)));
  assert.ok(bytes.subarray(44+half).equals(wav.subarray(44,44+half)));
  samples[id]={title,seconds,sha256:hash(bytes)};
}
fs.writeFileSync(join(root,'seams','verification.json'),JSON.stringify(samples,null,2)+'\n');
