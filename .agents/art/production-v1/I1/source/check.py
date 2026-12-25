"""Verify the actual files without rebuilding the source PNGs."""
import csv
from hashlib import sha256
from itertools import combinations
import json

from PIL import Image, ImageChops, ImageOps
from build import ART, CHECKS, CLASPS, COLORS, INK, ITEMS, PACK, PNG, ROOT, U1, UI, frame, icon, table


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


assert UI['version'] == 'U1.1' and UI['sourceToView'] == 2
assert UI['icons']['item'] == [24,24] and UI['icons']['slotFrame'] == [32,32]
slots = list(dict.fromkeys(r['Slot'] for r in ITEMS.values() if r['Slot']))
empty = ['empty_' + s for s in slots]
frames = ['frame_' + r for r in CLASPS]
keys = [*ITEMS, *empty, *frames]
assert len(table('Item')) == len(ITEMS) == 15
assert slots == ['weapon','top','boots','accessory']
assert set(CLASPS) == {r['Rarity'] for r in ITEMS.values()}
assert list(ART) == [*ITEMS, *empty]
assert sorted(p.name for p in PNG.iterdir()) == sorted(k + '.png' for k in keys)
assert len(set(keys)) == 22

records, pictures, brightness = [], {}, {}
for key in keys:
    path = PNG / (key + '.png')
    with Image.open(path) as image:
        assert image.mode == 'RGBA' and image.format == 'PNG'
        im = pictures[key] = image.copy()
    alpha = im.getchannel('A')
    assert set(alpha.tobytes()) == {0, 255}, key
    assert {c for _, c in im.getcolors()} <= {*INK.values(), (0,0,0,0)}
    a,b,c,d = alpha.getbbox()
    if key in frames:
        rank = key.split('_')[1]
        assert im.size == (32,32) and not alpha.crop((4,4,28,28)).getbbox()
        assert im.tobytes() == frame(rank).tobytes()
        item = {'Kind':'frame','Slot':'','Rarity':rank,'Name':rank}
    else:
        assert im.size == (24,24) and min(a,b,24-c,24-d) >= 1, key
        assert max(abs(a+c-24), abs(b+d-24)) <= 1, key
        assert im.tobytes() == icon(key).tobytes(), key
        if key in ITEMS:
            item = ITEMS[key]
            border = frame(item['Rarity']).getchannel('A').crop((4,4,28,28))
            assert not ImageChops.multiply(alpha,border).getbbox()
        else:
            item = {'Kind':'empty','Slot':key[6:],'Rarity':'','Name':key[6:]}
    brightness[key] = Image.new('RGB', im.size, COLORS['well'])
    brightness[key].paste(im, (0,0), im)
    brightness[key] = ImageOps.grayscale(brightness[key])
    records.append({'Id':key,'Name':item['Name'],'Kind':item['Kind'],'Slot':item['Slot'],
                    'Rarity':item['Rarity'],'File':f'png/{key}.png','Size':im.width,
                    'Bounds':f'{a} {b} {c} {d}','Pixels':alpha.histogram()[255],'SHA256':digest(path)})

assert len({p.tobytes() for p in brightness.values()}) == 22
with (PACK / 'manifest.csv').open('w', encoding='utf-8', newline='') as fp:
    writer = csv.DictWriter(fp, fieldnames=records[0])
    writer.writeheader()
    writer.writerows(records)

links = {'recipes':{},'drops':{},'enhancement':{},'costs':{}}
for t in ('Recipe','Enhancement'):
    for r in table(t):
        mats = [v.split(':')[0] for v in r['MaterialCosts'].split('|')]
        assert all(ITEMS[k]['Kind']=='material' for k in mats)
        if t == 'Recipe':
            key = r['OutputItem']
            assert ITEMS[key]['RecipeId'] == r['Id']
            links['recipes'][r['Id']] = key
            links['costs'][r['Id']] = mats
        else:
            links['enhancement'][r['ToLevel']] = mats
for r in table('DropTable'):
    if r['EntryKind'] == 'item':
        assert r['Entry'] in ITEMS
        links['drops'][r['Id']] = r['Entry']
assert [len(v) for v in links.values()] == [3,13,3,3]

comparisons = []
for slot in slots:
    for a,b in combinations([k for k,r in ITEMS.items() if r['Slot']==slot], 2):
        diff = ImageChops.difference(brightness[a],brightness[b]).histogram()
        shape = ImageChops.difference(pictures[a].getchannel('A'),pictures[b].getchannel('A'))
        assert shape.getbbox(), (a,b)
        comparisons.append({'ids':[a,b], 'differentAlphaPixels':shape.histogram()[255],
                            'lumaDeltaAtLeast32':sum(diff[32:])})
files = [ROOT / f'Config/{t}.csv' for t in ('Item','Recipe','Enhancement','DropTable')]
files += [U1 / 'ui.json', U1 / 'CONTRACT.md', U1/'png/focus.png', U1/'png/lock.png']
report = {'version':'I1 v01','ui':UI['version'],'status':'candidate','files':len(keys),
          'license':'Original I1 pixel grids for this project. No third-party icon assets.',
          'inputs':{p.relative_to(ROOT).as_posix():digest(p) for p in files},
          'links':links, 'sameSlotUnframedOnWell':comparisons}
(CHECKS/'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print('22 RGBA; 19 centered; 3 clear centers; 13 item drops; 3 recipes; 3 upgrades')
print('min alpha and luma differences:', min(r['differentAlphaPixels'] for r in comparisons),
      min(r['lumaDeltaAtLeast32'] for r in comparisons))
