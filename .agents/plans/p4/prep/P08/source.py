"""Read the original single-hand paint stack, including everything behind the steel."""
from functools import lru_cache
from itertools import chain, islice
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
NEXT = OUT.parents[1] / 'next'
DAY = OUT.parents[3] / 'art/swordsman/2026-12-25'
TOWN = DAY / 'outfit-motion-v01'
SIZE = (256, 192)
sys.path[:0] = [str(TOWN), str(NEXT / 'J47')]
import poses


def read(path):
    return json.loads(path.read_bytes())


def load(path):
    with Image.open(path) as image:
        return image.copy()


DATA = read(TOWN / 'manifest.json')
TEMPLATE = read(NEXT / 'J47/index.json')
SKINS = read(NEXT / 'J55/palette.json')
SWORDS = [w['id'] for w in TEMPLATE['weapons'] if w['id'] != 'none']
SLEEVES = [s['id'] for s in TEMPLATE['sleeves']]
KEY = 'swordsman/town/'
FEET = tuple(TEMPLATE['frames'][0]['feet'])
NAMES = dict(w='行走', r='跑动', s='起步', p='停步', a='加速', b='刹车')


def poses_in_order():
    # Keep the six town idle keys with J53, never export them here.
    yield from chain(islice(poses.main_poses(), 38), poses.links())


def alpha(im):
    return im.getchannel('A')


def stack(*layers):
    result = Image.new('RGBA', SIZE)
    for layer in layers:
        result.alpha_composite(layer)
    return result


def cut(im, mask):
    result = Image.new('RGBA', SIZE)
    result.paste(im, mask=mask)
    return result


def delta(a, b):
    r, g, b, t = ImageChops.difference(a, b).split()
    light = ImageChops.lighter
    return light(light(r, g), light(b, t)).point([0] + [255] * 255)


@lru_cache(maxsize=6)
def sheet(path):
    return load(TOWN / path)


def cell(name, slot):
    page, index = divmod(slot, DATA['pageSize'])
    row, col = divmod(index, DATA['columns'])
    path = name + (f'-{page}' if page else '') + '.png'
    x, y = col * SIZE[0], row * SIZE[1]
    return sheet(path).crop((x, y, x + SIZE[0], y + SIZE[1]))


def group(code):
    if code[0] in 'wr':
        return code[0], int(code[1:])
    # The first digits of p, a and b are the incoming gait phase, NOT elapsed ms.
    return code[:-1].rstrip('_'), int(code[-1]) - 1
