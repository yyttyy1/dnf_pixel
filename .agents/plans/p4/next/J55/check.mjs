// Run via verify.py. The PNGs arrive as raw RGBA rows from Pillow.
import {readFileSync, readSync} from 'node:fs';
import assert from 'node:assert/strict';
import vm from 'node:vm';

const read = file => readFileSync(new URL(file, import.meta.url), 'utf8');
const context = {window: {}};
vm.runInNewContext(read('palette.js'), context);
const api = context.window.J55;
const data = JSON.parse(read('palette.json'));
assert.deepEqual(JSON.parse(JSON.stringify(api)), data);
const {width, height} = data;
const raw = Buffer.alloc(width*height*4);
const expected = Buffer.alloc(raw.length);
const im = {width, height, data: new Uint8ClampedArray(raw.length)};
const hex = v => '#' + v.toString(16).padStart(6, '0');
let layers = 0, calls = 0, painted = 0;
for (const [role, masks] of Object.entries(data.masks)) {
  for (const [path, runs] of Object.entries(masks)) {
    let offset = 0;
    while (offset < raw.length) {
      const bytes = readSync(0, raw, offset, raw.length-offset, null);
      assert.ok(bytes, 'Missing fixture: '+path);
      offset += bytes;
    }
    layers++;
    for (const {id} of data.tones) {
      const map = data.maps[role][id];
      raw.copy(expected);
      let end = 0;
      for (let j = 0; j < runs.length; j+=2) {
        let p = runs[j]*4;
        assert.ok(end <= p && runs[j+1] > 0);
        end = p + runs[j+1]*4;
        assert.ok(end <= raw.length);
        for (; p < end; p+=4) {
          const key = hex(raw.readUIntBE(p, 3));
          assert.equal(raw[p+3],255);
          assert.ok(map[key], path+' '+key);
          expected.writeUIntBE(parseInt(map[key].slice(1),16),p,3);
          if (id === 'original') assert.equal(map[key], key);
          else if (map[key] !== key) painted++;
        }
      }
      im.data.set(raw);
      assert.equal(api.apply(im,role,id,path),im);
      assert.ok(expected.equals(Buffer.from(im.data.buffer)), path+' '+id);
      calls++;
    }
  }
}
// Synthetic same-RGB collision outside the mask, including a protected mouth and a weapon.
const image = {width, height, data: new Uint8ClampedArray(raw.length)};
const rgb = [255,203,168,255];
const face = 4*(106*width + 136), lip = 4*(121*width + 135);
image.data.set(rgb,face);
image.data.set(rgb,lip);
const before = image.data.slice();
const body = 'J53/parts/i00/body.png';
for (const [role,tone,path] of [['swordsman','chestnut','J53/parts/i00/worn_sword.png'],
                               ['summoner','chestnut',body],['swordsman','unknown',body]]) {
  api.apply(image,role,tone,path);
  assert.deepEqual(image.data,before);
}
api.apply(image,'swordsman','chestnut','parts/i00/body.png');
assert.notDeepEqual(image.data,before);
assert.deepEqual([...image.data.slice(lip,lip+4)],rgb);
console.log(JSON.stringify({layers,calls,painted}));
