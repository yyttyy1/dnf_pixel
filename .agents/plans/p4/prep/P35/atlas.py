"""Read the J26 cell atlases in place. All image coordinates here count from the top."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
ART = HERE.parents[3] / 'tmp/p4-j26/Project/Assets/Resources/P4'
SKINS = HERE / 'Mods/Skins'
ATLAS = {
    'swordsman': {'idle':'j56/swordsman', 'town':'j51/town', 'move':'j50/swordsman', 'battle':'j51/battle'},
    'summoner': {'idle':'j56/summoner', 'move':'j50/summoner', 'action':'j52/summoner'},
}
SUMMON = {bytes.fromhex(s) for s in '12a299 147685 1b5068 42d9b0 121e37 193453'.split()}


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


@lru_cache(maxsize=5)
def page(file):
    with Image.open(file) as im:
        return im.convert('RGBA')


class Atlas:
    def __init__(self, actor, key):
        self.actor = actor
        self.path = ART / ATLAS[actor][key]
        file = self.path/'index.json'
        data = json.loads(file.read_text('utf-8'))
        # Stable across builds that strip debug-only pose metadata.
        basis = hashlib.sha256(json.dumps(data['cells'],sort_keys=True,separators=(',',':')).encode('ascii'))
        for i in range(len(data['pages'])):
            basis.update(bytes.fromhex(sha(self.path / f'page{i}.png')))
        self.basis = basis.hexdigest()
        assert data['actor'] == actor and len(data['tones']) == 6
        self.frames = {c['id']: c['frames'] for c in data['clips']}
        self.cells = [None, *data['cells']]
        self.groups = {}
        for frames in self.frames.values():
            for frame in frames:
                for part in ['body', 'back', 'front']:
                    for offset in range(0, len(frame[part]), 6):
                        group = tuple(frame[part][offset:offset+6])
                        for n in group:
                            if n > 0:
                                self.groups[n] = (part, group)

    def cell(self, n):
        c = self.cells[n]
        src = page(self.path / ('page%d.png' % c['page']))
        x, y = c['x'], src.height - c['y'] - c['h']
        return src.crop((x, y, x + c['w'], y + c['h']))

    @lru_cache(maxsize=250)
    def mask(self, number):
        part, group = self.groups[number]
        c = self.cells[number]
        image = self.cell(number)
        keep = Image.new('L', image.size, 255)
        for n in set(group) - {number}:
            other = self.cell(n)
            assert image.size == other.size
            for diff in ImageChops.difference(image, other).split():
                keep = ImageChops.darker(keep, diff.point([255] + [0]*255))
        w, h = image.size
        def allowed(i, pixel):
            r,g,b,a = pixel
            if a != 255:
                return False
            y = i // w
            if self.actor == 'summoner':
                return c['dy'] + h - y - 1 < 37 and bytes(pixel[:3]) in SUMMON
            if part == 'body':
                return y * 100 >= h * 57 and b-r >= 22 and b-g >= 10
            return b >= r and b >= g
        raw = image.get_flattened_data() if hasattr(image, 'get_flattened_data') else image.getdata()
        mask = Image.frombytes('L', image.size, bytes(255 if allowed(i,p) else 0 for i,p in enumerate(raw)))
        return ImageChops.darker(keep, mask)


@lru_cache(maxsize=8)
def atlas(actor, key):
    return Atlas(actor, key)
