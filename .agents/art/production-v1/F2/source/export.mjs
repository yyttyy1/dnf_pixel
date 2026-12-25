import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
import {renderFrames} from '../../../../skills/pixelfx/engine/tools/lib/fxlib.mjs';
import {encodePNG} from '../../../../skills/pixelfx/engine/tools/lib/png.mjs';
import {clips} from './contact.mjs';

const root=new URL('../render/',import.meta.url);
const index=[];
for(const clip of clips){
  const {id,trigger,meta,n,offset,anchor,ppu}=clip;
  const fx={meta,mod:clip};
  const folder=new URL(id+'/',root);
  mkdirSync(folder,{recursive:true});
  const {frames,w,h}=renderFrames(fx,{bg:'none'});
  assert.equal(frames.length,n+1);
  assert(!frames.pop().clear.some(Boolean),id+' end');
  const names=frames.map(({clear},i)=>{
    const file=`${id}_${String(i).padStart(2,'0')}.png`;
    writeFileSync(new URL(file,folder),encodePNG(w,h,clear));
    return file;
  });
  index.push({id,trigger,name:meta.name,frameSize:meta.size,origin:meta.origin,ppu,
    anchor,offset,loop:false,frame_ms:1000/meta.fps,play_ms:n*1000/meta.fps,files:names});
}
writeFileSync(new URL('index.json',root),JSON.stringify(index,null,2)+'\n');
