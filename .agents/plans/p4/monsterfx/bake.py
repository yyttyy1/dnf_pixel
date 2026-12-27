"""Pack the project's original effects + stone, keeping per-frame holds and pivots."""
from pathlib import Path
import csv, json
from PIL import Image

here = Path(__file__).resolve().parent
art = here.parents[2] / 'art/production-v1'
fx = art / 'monster-skill-fx-v01'
out = here / 'Resources/P4/monsterfx'
out.mkdir(parents=True, exist_ok=True)
watch = json.loads((art / 'E1/edge-v02/frames.json').read_bytes())['clips']['warning']
stone = list(csv.DictReader((art / 'E2/timing.csv').read_text('utf-8-sig').splitlines()))
boss = list(csv.DictReader((art / 'E3/anchors.csv').read_text('utf-8-sig').splitlines()))
clips = json.loads((fx / 'atlas.json').read_bytes())['clips']
catalog, tiles = [], []

def pins(name):
    # Mirror the eight poses retained by beast1. Integer eighth-ms avoids rounding 820/8 etc.
    if name == 'flint':
        for index,pose in enumerate([0,1,2,2,3,4,4,5]):
            f = watch[pose]
            x, y = f['brow_tip']
            yield 900*index, 64-x, y-116
    if name == 'quartz':
        for f in stone:
            if f['clip'] == 'attack' and int(f['start_ms']) in [90,180,285,380]:
                yield 8*int(f['start_ms']), 64-int(f['rock_x']), int(f['rock_y'])-116
    key = {'latch':'p1_gate_charge', 'split':'p2_gate_wall_charge',
           'crown':'p1_gate_slam', 'drop':'p1_gate_slam'}.get(name)
    if key:
        first = 8*{'latch':340, 'split':320, 'crown':100, 'drop':430}[name]
        frames = [f for f in boss if f['clip'] == key and f['segment'] == 'warning']
        duration = sum(int(f['hold_ms']) for f in frames)
        for index,pose in enumerate([0,1,2,3,3,4,5,6]):
            if (index+1)*duration <= first: continue
            f = frames[pose]
            x, y = json.loads(f['grip'])
            if key.startswith('p1_'):
                other = next(t for t in boss if t['clip'] == 'p2_'+key[3:] and
                             t['segment'] == 'warning' and t['index'] == f['index'])
                assert f['grip'] == other['grip'] and f['segment_ms'] == other['segment_ms']
            yield index*duration, 128-x, y-212

def tile(frame, ox, oy, ms, rows):
    assert frame.mode == 'RGBA'
    l, t, r, b = frame.getbbox()
    l, t, r, b = min(l, ox-1), min(t, oy-1), max(r, ox+1), max(b, oy+1)
    cropped = frame.crop((l,t,r,b))
    row = [ms,0,0,r-l,b-t,ox-l,oy-t]
    rows.append(row)
    tiles.append((cropped,row))

for name, c in clips.items():
    image = Image.open(fx / c['image'])
    rows = []
    for fr in c['frames']:
        f = fr['frame']
        rect = (f['x'],f['y'],f['x']+f['w'],f['y']+f['h'])
        tile(image.crop(rect), *c['origin'], fr['start'], rows)
    catalog.append(dict(id=name, ms=c['ms'], frames=rows, pins=sum(map(list,pins(name)),[])))
rows = []
for i in range(8):
    tile(Image.open(art / f'E2/props/stone_{i:02d}.png'),14,14,i,rows)
catalog.append(dict(id='stone', ms=8, frames=rows, pins=[]))

# Sorted shelves with transparent gutters. y coordinates are stored from Unity's lower edge.
atlas = Image.new('RGBA', (2048,1024))
x, y, height = 1,1,0
for frame, row in sorted(tiles, key=lambda t: -t[0].height):
    w,h = frame.size
    if x+w >= atlas.width:
        x,y,height = 1,y+height+2,0
    assert y+h < atlas.height
    row[1:3] = x, atlas.height-y-h
    atlas.paste(frame,(x,y))
    x += w+2
    height = max(height,h)
atlas.save(out / 'mountain.png')
readback = Image.open(out / 'mountain.png')
for frame, (_,x,y,w,h,ox,oy) in tiles:
    assert 0 < ox < w and 0 < oy < h
    assert frame.tobytes() == readback.crop((x,1024-y-h,x+w,1024-y)).tobytes()
for c in catalog:
    c['frames'] = sum(c['frames'],[])
(out / 'cues.json').write_text(json.dumps({'clips':catalog},separators=(',',':'))+'\n',encoding='utf-8')
print('RGBA round-trip:',len(catalog),'clips,',len(tiles),'frames, used rows',max(1024-row[2] for _,row in tiles))
