// Read actual PNG pixels via the Pillow pipe in verify.py, in palette mask order.
import assert from 'node:assert/strict';
import {readFileSync, readSync} from 'node:fs';
import vm from 'node:vm';

const read = name => readFileSync(new URL(name, import.meta.url), 'utf8');
const context = {window: {}};
for (const [name, id] of [['index', 'P08'], ['palette', 'P08Skin']]) {
  vm.runInNewContext(read(`${name}.js`), context);
  assert.deepEqual(JSON.parse(JSON.stringify(context.window[id])), JSON.parse(read(`${name}.json`)));
}
const api = context.window.P08Skin;
const {width, height} = api;
const raw = Buffer.alloc(width*height*4);
const expected = Buffer.alloc(raw.length);
const img = {width, height, data: new Uint8ClampedArray(raw.length)};
const tones = Object.entries(api.maps.swordsman).map(([tone, map]) => [tone, new Map(
  Object.entries(map).map(([src, dest]) => [parseInt(src.slice(1), 16), parseInt(dest.slice(1), 16)])
)]);
let layers = 0, channels = 0, skinPx = 0, repainted = 0;
for (const [path, spans] of Object.entries(api.masks.swordsman)) {
  let used = 0;
  while (used < raw.length) {
    const n = readSync(0, raw, used, raw.length-used);
    assert(n, 'Missing RGBA ' + path);
    used += n;
  }
  layers++;
  for (const [tone, map] of tones) {
    raw.copy(expected);
    let limit = 0;
    for (let j=0; j<spans.length; j+=2) {
      let offset = 4*spans[j];
      assert(offset >= limit && spans[j+1] > 0);
      limit = offset + 4*spans[j+1];
      assert(limit <= raw.length);
      for (; offset < limit; offset += 4) {
        assert.equal(raw[offset+3], 255);
        const src = raw.readUIntBE(offset, 3), dest = map.get(src);
        assert.notEqual(dest, undefined);
        if (tone === 'original') { assert.equal(src, dest); skinPx++; }
        else if (dest !== src) repainted++;
        expected.writeUIntBE(dest, offset, 3);
      }
    }
    img.data.set(raw);
    api.apply(img, 'swordsman', tone, channels % 2 ? path : path.slice(4));
    assert(expected.equals(Buffer.from(img.data.buffer)), path + ' / ' + tone);
    channels++;
  }
}
assert.equal(repainted, skinPx*5);
console.log(JSON.stringify({layers, channels, skinPx, repainted}));
