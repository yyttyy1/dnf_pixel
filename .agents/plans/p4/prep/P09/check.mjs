// Offline manifest compatibility and exact J55 scanline behaviour, no browser or game.
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import assert from 'node:assert/strict';

const text = file => readFileSync(new URL(file, import.meta.url), 'utf8');
const window = {};
for (const [file, key] of [['index', 'P09'], ['palette', 'P09Skin']]) {
    runInNewContext(text(file+'.js'), {window});
    assert.deepEqual(JSON.parse(JSON.stringify(window[key])), JSON.parse(text(file+'.json')));
}
const skin = window.P09Skin;
const {width, height} = skin;
const role = 'swordsman';
const src = '#ffcba8';
let checks = 0;
for (const [path, spans] of Object.entries(skin.masks[role])) {
    const plane = new Uint8Array(width * height);
    for (let i = 0; i < spans.length; i += 2) plane.fill(1, spans[i], spans[i]+spans[i+1]);
    const pixels = new Uint32Array(width * height);
    const data = new Uint8ClampedArray(pixels.buffer);
    const rgba = value => Number.parseInt(value.slice(1)+'ff', 16);
    const toNative = value => new Uint32Array(new Uint8Array([value>>>24, value>>>16, value>>>8, value]).buffer)[0];
    const native = toNative(rgba(src));
    for (const tone of skin.tones) {
        const target = toNative(rgba(skin.maps[role][tone.id][src]));
        pixels.fill(native);
        skin.apply({width, height, data}, role, tone.id, path);
        for (let i = 0; i < plane.length; i++) {
            if (pixels[i] !== (plane[i] ? target : native)) throw Error(`${path}: ${tone.id} @${i}`);
        }
        checks++;
    }
}
console.log(JSON.stringify({manifestFrames:window.P09.frames.length, jsMaskToneChecks:checks}));
