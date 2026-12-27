// Compare the new Unity atlas to the actual browser implementation of J55, layer by layer.
const fs = require('node:fs');
const {createHash} = require('node:crypto');
const path = require('node:path');
global.window = {};
require(path.resolve(__dirname,'../J55/palette.js'));
const {tones,apply} = window.J55;
const size = 256 * 192 * 4;
let n = 0;
for(const {role,layer,hashes} of JSON.parse(fs.readFileSync('layers.json','utf8'))){
  const bytes = Buffer.alloc(size);
  for(let used=0;used<size;){
    const add = fs.readSync(0,bytes,used,size-used,null);
    if(!add) throw Error('Missing input: '+layer);
    used += add;
  }
  for(const [index,digest] of hashes.entries()){
    const im = {width:256,height:192,data:Buffer.from(bytes)};
    apply(im,role,tones[index].id,layer);
    if(createHash('sha256').update(im.data).digest('hex') !== digest)
      throw Error(`${role}/${layer} ${tones[index].id}`);
    ++n;
  }
}
console.log(`PASS J55.apply vs packed RGBA: ${n} layer/tone comparisons`);
