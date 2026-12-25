"""Recover art planes by replaying the approved district painter, never its output()."""
from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location
import hashlib
import json
import sys
from unittest.mock import patch

from PIL import Image, ImageChops

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PACK = HERE.parent
DISTRICT = PACK / 'districts-v02'
APPROVED = '87c6f6bdc1cfb89871cd8b73b74e921f880f3588d04b06414b85cf5380ea2123'
SIZE = (1536, 864)
LAYERS = '''00_ground_base 01_ground_grass_detail 02_paths 03_plaza 04_path_edging
05_water 06_ground_shadow 07_buildings_back 08_buildings_main 09_buildings_front
10_props_back 11_props_main 12_foliage 13_lamps_and_lights 14_foreground_canopy
15_state_bridge_open 16_state_clock_stopped 17_state_clock_ringing 18_state_inn_open
19_state_lamps_gate_on 20_state_lamps_all_on 21_state_lamplighter_rescued'''.split()
FILES = {0: 'town_base.png', 15: 'town_bridge_open.png', 16: 'town_clock_stopped.png',
         17: 'town_clock_ringing.png', 18: 'town_inn_open.png', 19: 'town_lamp_gate_on.png',
         20: 'town_lamps_all_on.png', 21: 'town_lamplighter_rescued.png'}


def require(test, description):
    if not test:
        raise ValueError(description)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def canvas():
    return Image.new('RGBA', SIZE)


def changed(a, b):
    channels = ImageChops.difference(a, b).split()
    return ImageChops.lighter(ImageChops.lighter(*channels[:2]),
                              ImageChops.lighter(*channels[2:])).point(lambda x: 255 if x else 0)


def compose(images):
    result = images[0].copy()
    for image in images[1:]:
        result.alpha_composite(image)
    return result


def terrain(d, layers):
    # Observe the painter at its existing material transitions. It must consume
    # exactly the original RNG stream, including partially covered edge stones.
    field, border, tile = d.field, d.street.plaza_border, d.tile
    snapshots = {}

    def field_pass(prefix, *args):
        result = field(prefix, *args)
        if prefix == 'grass':
            snapshots['ground'] = result
            layers[0] = result.copy()
        elif prefix == 'blades':
            layers[1] = result
        return result

    def ring_pass():
        snapshots['paths'] = snapshots['ground'].copy()
        return border()

    def bank_pass(dst, motif, x, y):
        if motif.startswith(('edging', 'step')):
            tile(layers[4], motif, x, y)
        tile(dst, motif, x, y)

    with patch.object(d, 'field', field_pass), patch.object(d.street, 'plaza_border', ring_pass):
        base = d.ground()
    paths = snapshots['paths']
    layers[2].paste(paths, mask=changed(compose(layers[:2]), paths))
    layers[3].paste(base, mask=changed(paths, base))
    previous = base.copy()
    with patch.object(d, 'tile', bank_pass):
        d.river(base)
    layers[5].paste(base, mask=changed(Image.alpha_composite(previous, layers[4]), base))
    return base


class ActorStack:
    """Keep source order in the reference composite and separate masks for Tiled."""
    def __init__(self, layers):
        self.actors, self.owner = canvas(), Image.new('L', SIZE)
        self.layers = layers
        self.lights = []

    def put(self, key, pic, xy):
        self.actors.alpha_composite(pic, xy)
        self.layers[key].alpha_composite(pic, xy)
        self.owner.paste(key, xy + (xy[0]+pic.width, xy[1]+pic.height),
                         pic.getchannel('A').point(lambda x: 255 if x else 0))

    def scenery(self, d, base):
        calls = []

        class Sink:
            def alpha_composite(self, pic, xy=(0, 0)):
                calls.append((pic, xy))

        d.grove(Sink())
        shade, canopy = calls
        self.put(6, *shade)
        self.put(14, *canopy)
        # The foliage brush checks existing leaves before painting its edge.
        previous, plants = base.copy(), self.actors.copy()
        d.verges(base, plants)
        # Gravel on the tea garden path sits over the north lip of the pond.
        gravel = changed(previous, base)
        self.layers[4].paste(base, mask=gravel)
        self.layers[5].paste((0, 0, 0, 0), mask=gravel)
        flowers = canvas()
        flowers.paste(plants, mask=changed(plants, self.actors))
        self.put(12, flowers, (0, 0))
        calls.clear()
        d.decor(Sink())
        parts = {id(pic): name for name, pic in d.street_parts.items()}
        for shadow, (art, xy) in zip(calls[::2], calls[1::2], strict=True):
            self.put(6, *shadow)
            name = parts.get(id(art), '')
            if name == 'bell-lamp':
                key = 13
                self.lights.append((xy[0]+7, xy[1]+12))
            elif name.endswith(('-garden', '-bloom')):
                key = 12
            elif not name and (art.width >= 48 or art.height < 24):
                key = 10
            else:
                key = 11
            self.put(key, art, xy)

    def structures(self, d):
        records = {k: [] for k in d.pins}
        for folder in ('buildings', 'workshop', 'shops', 'landmarks', 'bridge'):
            for part in json.loads((PACK/folder/'placement.json').read_bytes()):
                if int(part['layer'][:2]) < 15:
                    records[part['file'].split('-')[0]].append(part)
        for key, (x, y) in d.pins.items():
            ax, ay = d.anchors[key]
            # The source painter appends the stopped bell after the tower. It
            # must be a switchable layer, leaving the empty belfry behind it.
            parts = d.groups[key][:-1] if key == 'tower' else d.groups[key]
            for (art, i, j), part in zip(parts, records[key], strict=True):
                require((i, j) == (part['x'], part['y']), part)
                self.put(LAYERS.index(part['layer']), art, (i+x-ax, j+y-ay))

    def normalize(self, base):
        # The drawing order (trees before buildings) differs from Tiled's 00–14.
        # Clip later planes where the original foreground occluded them. Resolve
        # exposed static shadows on their receiving surface once: Qt and Pillow
        # round translucent stacks differently. No state light is baked here.
        expected = Image.alpha_composite(base, self.actors)
        for n in range(6, 15):
            layer = self.layers[n]
            layer.paste((0, 0, 0, 0), mask=self.owner.point(lambda k: 255 if 0 < k < n else 0))
            layer.paste(expected, mask=self.owner.point(lambda k: 255 if k == n else 0))
        require(compose(self.layers[:15]).tobytes() == expected.tobytes(), 'Static layer order')


def states(d, layers, lights):
    # All positions are translations, never resampling. Gate wings move apart,
    # so their glows need two separate anchor transforms.
    def translate(slot, anchor, file, xy=(0, 0), crop=None):
        img = d.read(file)
        x, y = d.pins[anchor]
        a, b = d.anchors[anchor]
        if crop:
            img = img.crop(crop)
            xy = (xy[0]+crop[0], xy[1]+crop[1])
        layers[slot].alpha_composite(img, (xy[0]+x-a, xy[1]+y-b))

    translate(15, 'bridge', 'bridge/'+FILES[15])
    for n in (16, 17):
        translate(n, 'tower', 'states/'+FILES[n])
    inn = next(p for p in json.loads((PACK/'shops/placement.json').read_bytes())
               if p['layer'] == LAYERS[18])
    translate(18, 'inn', 'shops/'+inn['file'], (inn['x'], inn['y']))
    translate(19, 'west', 'states/'+FILES[19], crop=(0, 0, 320, 360))
    translate(19, 'east', 'states/'+FILES[19], crop=(320, 0, 640, 360))
    paint = load('state_art', d.source('states/paint.py'))
    source = d.read('states/'+FILES[20])
    require(source.tobytes() == paint.street_lights().tobytes(), 'Street light charts changed')
    # Copy each of the six handmade glass / spill recipes without the other
    # fixtures. No light is moved from the flattened town image.
    for i, (x, y) in enumerate(lights):
        a, b = paint.STREET[i % len(paint.STREET)]
        radius = 15
        fixture = source.crop((a-radius, b-radius, a+radius+1, b+radius+1))
        layers[20].alpha_composite(fixture, (x-radius, y-radius))
    translate(21, 'wall', 'states/'+FILES[21])


def create():
    require(digest(DISTRICT/'world.png') == APPROVED, 'Wrong district revision')
    sys.path.insert(0, str(DISTRICT))
    d = load('district_art', DISTRICT/'build.py')
    require(d.size == SIZE, 'Native dimensions changed')
    layers = [canvas() for _ in LAYERS]
    base = terrain(d, layers)
    stack = ActorStack(layers)
    stack.scenery(d, base)
    stack.structures(d)
    stack.normalize(base)
    states(d, layers, stack.lights)
    approved = Image.open(DISTRICT/'world.png').convert('RGBA')
    initial = compose(layers[:15] + [layers[16]])
    require(initial.tobytes() == approved.tobytes(), f'Initial pixel mismatch: {changed(initial, approved).getbbox()}')
    for name in ('build.py', 'ornaments.py', 'sites.json', 'world.png'):
        d.source('districts-v02/'+name)
    return layers, dict(sourceSha256RelativeToParent=d.sources, sites=d.data['sites'],
                        pinArt=d.pins, streetLampCenters=stack.lights,
                        gateLampCenters=[(657, 754), (783, 754)])
