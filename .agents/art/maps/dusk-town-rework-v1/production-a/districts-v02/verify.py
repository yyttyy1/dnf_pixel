"""Read-only check of the render, sources and native viewport contract."""
import hashlib
import json
import math
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent
record = json.loads((root/'provenance.json').read_bytes())
data = json.loads((root/'sites.json').read_bytes())
for folder, section in [(root.parent,'sourceSha256RelativeToParent'), (root,'filesSha256')]:
    for name,digest in record[section].items():
        assert hashlib.sha256((folder/name).read_bytes()).hexdigest() == digest, name
    print(section, len(record[section]), 'OK')
image = Image.open(root/'world.png')
assert image.size == tuple(record['size']) == (data['width'],data['height']) == (1536,864)
assert image.mode == 'RGBA' and image.getchannel('A').getextrema() == (255,255)
assert record['camera'] == [640,360]
route = data['route']
assert route[0] == route[-1]
assert len(data['sites']) == len({s['id'] for s in data['sites']}) == record['districtStops']
assert all(0 <= x < image.width and 0 <= y < image.height for x,y in route)
assert round(sum(math.dist(a,b) for a,b in zip(route,route[1:])),2) == record['routeLengthPixels']
assert sum(max(abs(u-x),abs(v-y)) for (x,y),(u,v) in zip(route,route[1:])) == record['footSamples']
for site in data['sites']:
    assert [site['x'],site['y']] in route
    x = max(0,min(site['x']-320,image.width-640))
    y = max(0,min(site['y']-180,image.height-360))
    assert image.crop((x,y,x+640,y+360)).getchannel('A').getextrema() == (255,255)
print(len(data['sites']),'camera views;',len(route),'route points;',record['footSamples'],'pixel steps')
