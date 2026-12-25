"""Build I1 only. Run from the repo root with python -B."""
import csv
import json
from pathlib import Path

from PIL import Image, ImageColor
from pixels import ART, CLASPS, CORNER, KEY

PACK = Path(__file__).resolve().parents[1]
ROOT = PACK.parents[3]
U1 = PACK.parent / 'U1'
UI = json.loads((U1 / 'ui.json').read_text(encoding='utf-8'))
COLORS = UI['palette']
PNG, CHECKS = PACK / 'png', PACK / 'checks'
INK = {key: ImageColor.getcolor(COLORS[name], 'RGBA') for key, name in KEY.items()}


def table(stem):
    with (ROOT / 'Config' / (stem + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


ITEMS = {r['Id']: r for r in table('Item')}


def block(rows, size, at):
    out = Image.new('RGBA', size)
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char != '.':
                out.putpixel((x + at[0], y + at[1]), INK[char])
    return out


def icon(key):
    rows = ART[key].strip().splitlines()
    w, h = max(map(len, rows)), len(rows)
    assert w <= 22 and h <= 22, (key, w, h)
    return block(rows, (24, 24), ((24 - w) // 2, (24 - h) // 2))


def frame(rarity):
    top = [''.join((a, b*2, c, b*2, a[::-1])) for a, b, c in
           zip(CORNER[:4], 'krfn', CLASPS[rarity], strict=True)]
    sides = [a[:4] + '.'*24 + a[:4][::-1] for a in CORNER[4:]]
    rows = top + sides + [sides[-1]]*18 + sides[::-1]
    rows += [a + b*18 + a[::-1] for a, b in zip(CORNER[:4][::-1], 'nfrk', strict=True)]
    assert len(rows) == 32 and all(len(r) == 32 for r in rows), (rarity, rows)
    metal = {'common': 'm', 'rare': 't', 'epic': 'y'}[rarity]
    enamel = {'common': 'r', 'rare': 't', 'epic': 'c'}[rarity]
    bottom = str.maketrans({'W': 'm', 'i': 'r', 'r': 's', 'f': 'n', 'n': 'k'})
    for i, row in enumerate(rows):
        if i >= 28:
            row = row.translate(bottom)
        elif i >= 4:
            row = row[:28] + row[28:].translate(bottom)
        elif i == 1:
            row = row.replace('r', enamel)
        rows[i] = row.replace('X', metal)
    return block(rows, (32, 32), (0, 0))


def export():
    PNG.mkdir(exist_ok=True)
    CHECKS.mkdir(exist_ok=True)
    out = {key: icon(key) for key in ART}
    out.update({'frame_' + r: frame(r) for r in CLASPS})
    for k, im in out.items():
        path = PNG / (k + '.png')
        if not path.exists() or Image.open(path).tobytes() != im.tobytes():
            im.save(path)
    spec = {'items': {'keys': list(ART), 'size': 24},
            'frames': {'keys': ['frame_' + r for r in CLASPS], 'size': 32}}
    (PACK / 'source/index.json').write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
    return out


if __name__ == '__main__':
    export()
