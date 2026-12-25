"""315 ms B1. Edit only the side lock and its cast shadow. Keep the native grid."""
import csv, json
from pathlib import Path
from PIL import Image

out = Path(__file__).resolve().parents[1]
src = out.parent / 'B'
for folder in ['pixel', 'poses', 'review']:
    (out/folder).mkdir(exist_ok=True)
with (out.parent/'palette.csv').open(encoding='utf-8-sig') as f:
    palette = {r['key']:tuple(bytes.fromhex(r['hex_srgb'][1:]))+(255,) for r in csv.DictReader(f)}
head = Image.open(src/'pixel/Head.png').convert('RGBA')
expr = Image.open(src/'pixel/Expression.png').convert('RGBA')
frame = Image.open(src/'pixel/315.png').convert('RGBA')
# At the ear, two round ends overlap. The lower lock's 3 px run now ends
# at y107 instead of a single sharp pixel at y113. Dots always preserve B.
lock = '''
GGGSSDSSSSGG
GGGDDGSSSSGG
GGGDDGSSSDGQ
.GGGGGDDDDGQ
.QGGQGGGGGQt
.tQQtQGGGQtu
.pptttQQQttu
.pppptttttpu
.ppppppppuuu
..pppppuuuuu
...ppppuuuuu
....ppuuuuu.
.....uuuuu..
......uuuu..
........u...
'''
for y, row in enumerate(lock.strip().splitlines(),101):
    assert len(row)==12
    for x, code in enumerate(row,128):
        if code == '.': continue
        pt = x,y
        assert head.getpixel(pt) == frame.getpixel(pt)
        assert not expr.getpixel(pt)[3]
        assert head.getpixel(pt) in [palette[c] for c in 'GDSQptu']
        head.putpixel(pt,palette[code])
        frame.putpixel(pt,palette[code])

head.save(out/'pixel/Head.png')
expr.save(out/'pixel/Expression.png')
frame.save(out/'pixel/315.png')
coords = json.loads((src/'poses/anchors.json').read_text(encoding='utf8'))
coords['pose_id'] = 'H7-v02-B1-315'
coords['head_bbox_exclusive'] = head.getbbox()
coords['side_lock_edit_box_exclusive'] = [128,101,140,116]
(out/'poses/anchors.json').write_text(json.dumps(coords,indent=2)+'\n',encoding='utf8')
print('B1',head.getbbox(),expr.getbbox(),frame.getbbox())
frame.crop((88,43,199,186)).resize((555,715),0).save(out/'review/B1-5x.png')
