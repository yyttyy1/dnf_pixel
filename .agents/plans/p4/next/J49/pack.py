"""Pack J47/J48 into a fresh J49 Assets overlay; no Editor or source writes."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile

from PIL import Image


HERE = Path(__file__).resolve().parent
NEXT = HERE.parent
WORK = HERE.parents[3] / 'tmp/p4-j49'
BASE = WORK.parent / 'p4-j16'
PROJECT = BASE / 'Project'
RUNTIME = Path('Assets/Campaign/Runtime')
FOLDER = Path('Assets/Resources/P4/j49')
CLASSES = {'swordsman': 'J47', 'summoner': 'J48'}
PIN = 'f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60'
SIZE = (256, 192)
FOOT = (128, 180)  # 179.5 is the centre of the last planted pixel; snap to its lower edge.
LIMIT = 2048


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned():
    manifest = (BASE / 'built-input.sha256').read_bytes()
    require(sha(manifest) == PIN, 'J16 manifest changed')
    return {name: digest for digest, name in (s.split('  ', 1) for s in manifest.decode().splitlines())}


def read_base(files, name):
    data = (PROJECT / name).read_bytes()
    require(sha(data) == files[name], 'J16 content changed: ' + name)
    return data


def scratch():
    WORK.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix='pack-', dir=WORK))


def texture_meta(template, path):
    # Same uncompressed, no-mip, point/clamp, non-power-of-two import as J16.
    guid = sha(('P4/J49/' + path.parent.name + '/' + path.name).encode())[:32]
    meta, count = re.subn(rb'(?m)^guid: [a-f0-9]{32}', b'guid: ' + guid.encode(), template)
    require(count == 1, 'Invalid J16 texture template')
    Path(str(path) + '.meta').write_bytes(meta)


class Atlas:
    def __init__(self, root):
        self.root = root.resolve()
        self.files, self.ids, self.tiles = {}, {}, []

    def add(self, name):
        # 0 is invalid/missing in the index. -1 means a confirmed transparent layer.
        if name in self.files:
            return self.files[name]
        path = (self.root / name).resolve(strict=True)
        require(path.is_relative_to(self.root) and path.suffix.lower() == '.png', name)
        with Image.open(path) as image:
            require(image.format == 'PNG' and image.size == SIZE and 'A' in image.getbands(), name)
            rgba = image.convert('RGBA')
        box = rgba.getchannel('A').getbbox()
        cell = -1
        if box:
            tile = rgba.crop(box)
            key = (box, sha(tile.tobytes()))
            if key not in self.ids:
                self.tiles.append((box, tile))
                self.ids[key] = len(self.tiles)
            cell = self.ids[key]
        self.files[name] = cell
        return cell

    def write(self, folder, template):
        # Deterministic height-sorted shelves. One transparent pixel on every edge.
        pages, cells = [], [None] * len(self.tiles)
        ordered = sorted(enumerate(self.tiles), key=lambda t: (-t[1][1].height, -t[1][1].width))
        x = y = right = top = 0
        page = Image.new('RGBA', (LIMIT, LIMIT))

        def finish():
            path = folder / ('page' + str(len(pages)) + '.png')
            page.crop((0, 0, right, top)).save(path)
            texture_meta(template, path)
            pages.append(dict(w=right, h=top))

        for i, ((left, _, _, bottom), tile) in ordered:
            w, h = tile.size
            if x + w + 2 > LIMIT:
                x, y = 0, top
            if y + h + 2 > LIMIT:
                finish()
                page = Image.new('RGBA', (LIMIT, LIMIT))
                x = y = right = top = 0
            page.paste(tile, (x + 1, y + 1))
            cells[i] = dict(page=len(pages), x=x+1, y=y+1, w=w, h=h,
                            dx=left-FOOT[0], dy=FOOT[1]-bottom)
            x += w + 2
            right, top = max(right, x), max(top, y + h + 2)
        finish()
        for cell in cells:
            cell['y'] = pages[cell['page']]['h'] - cell['y'] - cell['h']
        return pages, cells


def frame_key(actor, row, slash):
    # Sparse input (e.g. only x249) must never shift the external frame number.
    if actor == 'swordsman':
        if re.fullmatch(r'i\d+', row['id']):
            return 'idle', int(row['id'][1:]), 0
        require(row['ms'] in slash and row['key'] == 'swordsman/hero/X/' + str(int(row['ms'])), row['id'])
        return 'X', slash.index(row['ms']), 0
    side = row['side']
    require(side in (-1, 1) and row['ms'] >= 0 and row['ms'] % 100 == 0 and row['durationMs'] == 100, row['id'])
    require(row['clip'] == 'idle' or row['clip'].endswith('-left' if side < 0 else '-right'), row['id'])
    return row['action'], row['ms']//100, side


def pack_class(root, actor, folder, files):
    atlas = Atlas(root)
    documents = [json.loads((root / 'index.json').read_bytes())]
    if actor == 'summoner' and (root / 'bridge.json').is_file():
        documents.append(json.loads((root / 'bridge.json').read_bytes()))
    with (NEXT / 'J46/visuals.csv').open(encoding='utf-8-sig') as f:
        weapons = [r['visualId'] for r in csv.DictReader(f) if r['classId'] == actor] + ['none']
    sleeves = ['base', 'sleeve'] if actor == 'swordsman' else ['base']
    poses = json.loads(read_base(files, 'Assets/Resources/P4/hero/poses.json'))['frames']
    slash = [r['ms'] for r in poses if r['clip'] == 'X'] + [520]
    frames = {}
    for doc in documents:
        require((doc['width'], doc['height']) == SIZE and doc['ground'] == [128, 179.5]
                and doc['pivot'] == [128, 192] and doc.get('ppu', 32) == 32, 'Wrong canvas: ' + actor)
        require(sorted(r['id'] for r in doc['weapons']) == sorted(weapons), 'J46 visual IDs: ' + actor)
        for row in doc['frames']:
            key = frame_key(actor, row, slash)
            require(key not in frames, 'Duplicate frame: ' + str(key))
            parts = [atlas.add(row['weapons'][w]['image']) for w in weapons]
            require(parts[-1] == -1 and min(parts[:-1]) > 0, 'Wrong blank weapon: ' + row['id'])
            body, hands = atlas.add(row['body']), atlas.add(row['hands'])
            require(body > 0, 'Empty body: ' + row['id'])
            back = front = [-1]
            behind = False
            if actor == 'swordsman':
                back = [atlas.add(row['sleeves'][s]['back']) for s in sleeves]
                front = [atlas.add(row['sleeves'][s]['front']) for s in sleeves]
                behind = row['weaponBehind']
                require(type(behind) is bool, 'Missing depth order')
            frames[key] = dict(clip=key[0], frame=key[1], side=key[2], body=body, hands=hands,
                               back=back, front=front, weapon=parts, behind=behind)
    require(frames, 'No poses: ' + actor)
    folder.mkdir(parents=True)
    pages, cells = atlas.write(folder, read_base(files, 'Assets/Resources/P4/hero/base.png.meta'))
    index = dict(version=1, actor=actor, weapons=weapons, sleeves=sleeves, frames=list(frames.values()),
                 pages=pages, cells=cells)
    (folder / 'index.json').write_bytes(json.dumps(index, separators=(',', ':')).encode())
    print(f'{actor}: {len(frames)} poses, {len(cells)} cells, {len(pages)} pages; {len(atlas.files)} PNG inputs')


def pack(destination, sources):
    # Destination is a new scratch directory, never a Unity project.
    require(destination.resolve().parent == WORK.resolve() and not (destination / 'Assets').exists(), destination)
    files = pinned()
    for actor, root in sources.items():
        pack_class(root, actor, destination / FOLDER / actor, files)
    shutil.copytree(HERE / RUNTIME, destination / RUNTIME)
    assets = destination / 'Assets'
    digest = ''.join(f'{sha(p.read_bytes())}  {p.relative_to(destination).as_posix()}\n'
                     for p in sorted(assets.rglob('*')) if p.is_file())
    (destination / 'overlay.sha256').write_bytes(digest.encode())
    print('Overlay:', destination, sha(digest.encode()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', choices=CLASSES)
    only = parser.parse_args().only
    pack(scratch(), {a: NEXT / j for a, j in CLASSES.items() if not only or a == only})
