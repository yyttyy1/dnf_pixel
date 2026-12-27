"""Bake sparse, opaque clothing pixels. No Read/Write switch or changes to game sheets."""
from pathlib import Path
import gzip
import hashlib
import json
import struct
from PIL import Image

BOOKS = {
    'swordsman': {'idle':'j56/swordsman', 'move':'j50/swordsman', 'town':'j51/town', 'battle':'j51/battle'},
    'summoner': {'idle':'j56/summoner', 'move':'j50/summoner', 'action':'j52/summoner'},
}
FABRIC = {bytes.fromhex(h) for h in '12a299 147685 1b5068 42d9b0 121e37 193453'.split()}


def basis(data, pages):
    canonical = json.dumps(data['cells'],sort_keys=True,separators=(',',':')).encode('ascii')
    return hashlib.sha256(canonical + b''.join(hashlib.sha256(p.read_bytes()).digest() for p in pages)).hexdigest()


def permitted(sword, body, y, cell, rgb):
    r,g,b = rgb
    if not sword:
        return cell['dy'] + cell['h'] - 1 - y < 37 and rgb in FABRIC
    if body:
        return y * 100 >= cell['h'] * 57 and b-r >= 22 and b-g >= 10
    return b >= r and b >= g


def bake(folder, actor):
    data = json.loads((folder/'index.json').read_bytes())
    assert data['actor'] == actor and len(data['tones']) == 6
    files = [folder/f'page{i}.png' for i in range(len(data['pages']))]
    images = [Image.open(p).convert('RGBA') for p in files]
    for page, image, spec in zip(files, images, data['pages']):
        assert image.size == (spec['w'],spec['h'])
        meta = Path(str(page)+'.meta').read_text('utf8')
        assert 'isReadable: 0' in meta and 'filterMode: 0' in meta and 'enableMipMap: 0' in meta
        assert 'textureCompression: 0' in meta and 'textureCompression: 1' not in meta
    def cut(cell):
        image = images[cell['page']]
        x, y, w, h = cell['x'],image.height-cell['y']-cell['h'],cell['w'],cell['h']
        assert 0 <= x <= image.width-w and 0 <= y <= image.height-h and 0 < w <= 256 and 0 < h <= 192
        return image.crop((x,y,x+w,y+h)).tobytes()
    groups = {}
    for clip in data['clips']:
        for frame in clip['frames']:
            for layer in ('body','back','front'):
                ids = frame.get(layer, [])
                assert len(ids) % 6 == 0
                for start in range(0,len(ids),6):
                    family = tuple(ids[start:start+6])
                    if family == (-1,)*6: continue
                    assert min(family) >= 1 and max(family) <= len(data['cells'])
                    assert groups.setdefault(family,layer=='body') == (layer=='body')
    occupied = set()
    pixels, index = bytearray(),bytearray(basis(data,files).encode('ascii'))
    for ids, body in groups.items():
        assert not occupied.intersection(ids)
        occupied.update(ids)
        cells = [data['cells'][i-1] for i in dict.fromkeys(ids)]
        first = cells[0]
        assert all(all(c[k] == first[k] for k in ('dx','dy','w','h')) for c in cells)
        variants = list(map(cut,cells))
        raw, start = variants[0], len(pixels)
        for j in range(0,len(raw),4):
            if raw[j+3] != 255: continue
            rgb = raw[j:j+3]
            if not permitted(actor=='swordsman',body,(j//4)//first['w'],first,rgb): continue
            if any(v[j:j+4] != raw[j:j+4] for v in variants[1:]): continue
            pixels.extend(struct.pack('<H', j//4) + rgb)
        count = (len(pixels)-start)//5
        if count:
            index.extend(struct.pack('<8HIH',*ids,first['w'],first['h'],start,count))
    return bytes(index),gzip.compress(pixels,compresslevel=9,mtime=0),len(pixels)


def generate(project):
    home = project/'Assets/Resources/P4'
    for actor,books in BOOKS.items():
        for name,src in books.items():
            index, payload, raw = bake(home/src,actor)
            stem = f'cloth-{actor}-{name}'
            print(stem,'groups',(len(index)-64)//22,'index',len(index),'packed',len(payload),'pixels',raw,
                  'basis',index[:64].decode(),flush=True)
            yield home/(stem+'-index.bytes'),index
            yield home/(stem+'.bytes'),payload
