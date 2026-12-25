"""Build M3 foot masks in world pixel coordinates; never invoke the district writer."""
from pathlib import Path
import csv
import hashlib
import json
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'districts-v02'
ROOT = next(p for p in HERE.parents if (p / 'AGENTS.md').exists())
WORLD_SHA = '87c6f6bdc1cfb89871cd8b73b74e921f880f3588d04b06414b85cf5380ea2123'
sys.dont_write_bytecode = True
sys.path.insert(0, str(SOURCE))
import build as scene

W, H = scene.size
SPAWN = (720, 728)
MASKS = {'broken': 'walk-broken.png', 'repaired': 'walk-repaired.png'}
# The focus of the 40 px trigger is distinct from a demonstrated standing point.
FOCUS = {
    'dojo':         ((408, 207), (408, 222)),
    'notice_board': ((635, 351), (635, 364)),
    'workshop':     ((850, 195), (850, 214)),
    'storage':      ((1052, 213), (1052, 234)),
    'inn':          ((1100, 586), (1100, 604)),
    'gate':         ((720, 764), (720, 748)),
    'bridge':       ((228, 466), (252, 466)),
    'clock':        ((1304, 303), (1304, 324)),
    'cracked_wall': ((1385, 567), (1353, 559)),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def point(x, y):
    return {'x': x, 'y': y}


def metadata():
    config = ROOT / 'Config' / 'WorldInteractable.csv'
    with config.open(encoding='utf-8-sig', newline='') as fh:
        rows = [r for r in csv.DictReader(fh) if r['Area'] == 'dusk_town']
    assert [r['Id'] for r in rows] == list(FOCUS)
    records = []
    for r in rows:
        (x, y), approach = FOCUS[r['Id']]
        records.append(dict(id=r['Id'], label=r['Name'], type=r['Kind'], x=x, y=y,
                            approach=point(*approach), prompt=r['Prompt'],
                            outcomeValue=r['OutcomeValue'], outcomeKind=r['OutcomeKind'],
                            outcomeFlag=r['OutcomeFlag']))
    return dict(width=W, height=H, spawn=point(*SPAWN), masks=MASKS,
                interactables=records, area='dusk_town', worldSha256=WORLD_SHA,
                configSha256=sha(config), origin='top-left', yAxis='down',
                maskSampling='floor', passValue=255, footRadiusIncluded=7,
                movement=dict(horizontalPxPerSecond=112, depthMultiplier=0.68,
                              frameCapMs=50, axisOrder=['x', 'y'], maxStepPx=1),
                rules=dict(maxDistanceSquaredExclusive=1600, ties='first',
                           hideClueForEvent='hidden.lamplighter',
                           repairedMaskIf={'town.bridge': 'repaired'},
                           repairPrompts=dict(selected='查看已修通地标与路线',
                                              locked='查看本局已封锁的另一处修复选择')))


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def opaque(image):
    return image.getchannel('A').point(lambda v: 255 if v >= 128 else 0)


def grow(binary, pixels=6):
    # M3 allows tangency; a contact 7 px away from an occupied sample is valid.
    return binary.filter(ImageFilter.MaxFilter(2 * pixels + 1))


def read_scene():
    assert sha(SOURCE / 'world.png') == WORLD_SHA
    base = scene.ground()
    state = scene.rng.getstate()
    scene.river(base)
    scene.rng.setstate(state)
    hydro = scene.empty()
    scene.river(hydro)
    # This layer also paints dry stair treads and decorative curbing. Isolate
    # the two water bodies and retain their rocky bank, reeds and lilies.
    water = scene.mask()
    for box in [(0, 0, 236, 640), (0, 640, 307, H), (1140, 680, 1370, 818)]:
        water.paste(opaque(hydro).crop(box), box)
    actors, fixed = scene.empty(), scene.empty()
    scene.grove(actors)
    grove = opaque(actors)
    scene.verges(base, actors)
    scene.decor(fixed)
    scene.main_structures(fixed)
    # Replay on the actual actor stack, avoiding an extra alpha rounding.
    scene.decor(actors)
    scene.main_structures(actors)
    base.alpha_composite(actors)
    assert base.tobytes() == Image.open(SOURCE / 'world.png').tobytes()
    return dict(roads=scene.streets.point(lambda v: 255 if v >= 128 else 0),
                water=water, grove=grove,
                fixed=opaque(fixed), actors=opaque(actors))


def reachable(image, origin):
    work = image.copy()
    assert work.getpixel(origin) == 255
    ImageDraw.floodfill(work, origin, 127)
    return work.point(lambda v: 255 if v == 127 else 0)


def masks(layers):
    roads = layers['roads'].copy()
    # The loose gravel shoulder runs between the well and the wall, off the
    # main paving. Only allow its actual clear grass strip, never the wall.
    scene.trail(roads, [(1290, 497), (1305, 521), (1327, 531),
                        (1350, 534), (1353, 566)], 13, 10)
    # Solid town fixtures carry M3's 7 px square foot. Tree crowns and low
    # sprigs are silhouettes, not walls: preserve clear foot centres under eaves.
    solid = layers['fixed'].copy()
    # The west shore rail's three post caps project seven pixels above the crossbar.
    # Keep the whole silhouette blocked; measure extra clearance from the bar.
    ImageDraw.Draw(solid).rectangle((71, 491, 125, 497), fill=0)
    hard = ImageChops.lighter(solid, layers['water'])
    blocked = ImageChops.lighter(grow(hard), grow(layers['grove'], 1))
    blocked = ImageChops.lighter(blocked, layers['actors'])
    allowed = ImageChops.subtract(roads, blocked)
    boundary = scene.mask()
    ImageDraw.Draw(boundary).rectangle((28, 34, W - 28, H - 34), fill=255)
    allowed = ImageChops.darker(allowed, boundary)
    # Trim isolated 1–4 px spurs; the operation cannot open an obstacle.
    allowed = grow(allowed.filter(ImageFilter.MinFilter(5)), 2)
    broken = reachable(allowed, SPAWN)
    # Only the plank floor is passable after repair. It spans y=455..478;
    # protect the bollards and outside edges. Dry land at both ends is required.
    repaired = allowed.copy()
    ImageDraw.Draw(repaired).rectangle((125, 462, 245, 471), fill=255)
    return dict(broken=broken, repaired=reachable(repaired, SPAWN))


if __name__ == '__main__':
    scene_layers = read_scene()
    for state, walk in masks(scene_layers).items():
        print(state, walk.getbbox(), walk.histogram()[255])
        print('blocked approaches:', [k for k, (p, a) in FOCUS.items() if not walk.getpixel(a)])
        walk.save(HERE / MASKS[state])
    save_json(HERE / 'nav.json', metadata())
