"""Build a roomy, review-only 1280x720 variant from the selected A tilemap."""
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image

HERE = Path(__file__).resolve().parent
PRODUCTION = HERE.parents[1]
ASSEMBLY = PRODUCTION / 'assembly'
MAP = ASSEMBLY / 'tiled' / 'DuskTown.tmx'
OUT = HERE / 'town_roomier_1280x720.png'
SCALE = 2
CELL = 8
WIDTH, HEIGHT = 1280, 720


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_tiles(root):
    tiles = {}
    for ref in root.findall('tileset'):
        first = int(ref.get('firstgid'))
        ts_path = MAP.parent / ref.get('source')
        ts = ET.parse(ts_path).getroot()
        image_path = (ts_path.parent / ts.find('image').get('source')).resolve()
        sheet = Image.open(image_path).convert('RGBA')
        columns = int(ts.get('columns'))
        count = int(ts.get('tilecount'))
        for index in range(count):
            x = (index % columns) * CELL
            y = (index // columns) * CELL
            tiles[first + index] = sheet.crop((x, y, x + CELL, y + CELL))
    return tiles


def read_layers(root, tiles):
    result = {}
    for layer in root.findall('layer'):
        gids = list(map(int, layer.findtext('data').replace('\n', '').split(',')))
        canvas = Image.new('RGBA', (640, 360))
        for index, gid in enumerate(gids):
            if gid:
                x = index % 80 * CELL
                y = index // 80 * CELL
                canvas.alpha_composite(tiles[gid], (x, y))
        result[layer.get('name')] = (gids, canvas)
    return result


def add_art(canvas, art_dir, filename, x, y):
    art = Image.open(art_dir / filename).convert('RGBA')
    canvas.alpha_composite(art, (x, y))


def cluster_key(group, filename):
    stem = Path(filename).stem
    if group == 'buildings':
        return next(prefix for prefix in ('dojo', 'board') if stem.startswith(prefix))
    if group == 'shops':
        return next(prefix for prefix in ('warehouse', 'inn') if stem.startswith(prefix))
    if group == 'landmarks':
        return next(prefix for prefix in ('tower', 'west', 'east', 'wall') if stem.startswith(prefix))
    return group


def load_placements(inputs):
    groups = ('buildings', 'workshop', 'shops', 'landmarks', 'bridge', 'props')
    result = []
    for group_index, group in enumerate(groups):
        path = PRODUCTION / group / 'placement.json'
        entries = json.loads(path.read_bytes())
        inputs.add(path)
        for order, row in enumerate(entries):
            layer_index = int(row['layer'][:2])
            if not (6 <= layer_index <= 14):
                continue
            source = (path.parent / row['file']).resolve()
            if not source.is_relative_to(path.parent.resolve()):
                raise ValueError(f'Art source escapes its group: {source}')
            result.append({'layer': layer_index, 'group': group, 'groupOrder': group_index,
                           'order': order, 'source': source, 'x': row['x'], 'y': row['y']})
    return result


def place_clusters(canvas, placements, inputs):
    clusters = {}
    for row in placements:
        group = row['group']
        if group == 'props':
            continue
        key = cluster_key(group, row['source'].name)
        clusters.setdefault((group, key), []).append(row)
    for rows in clusters.values():
        origin_x = min(row['x'] for row in rows)
        origin_y = min(row['y'] for row in rows)
        for row in sorted(rows, key=lambda item: (item['layer'], item['groupOrder'], item['order'])):
            inputs.add(row['source'])
            art = Image.open(row['source']).convert('RGBA')
            position = (origin_x * SCALE + row['x'] - origin_x,
                        origin_y * SCALE + row['y'] - origin_y)
            canvas.alpha_composite(art, position)


def place_props(canvas, placements, inputs):
    props = PRODUCTION / 'props' / 'parts'
    for row in placements:
        if row['group'] != 'props':
            continue
        source = row['source']
        inputs.add(source)
        art = Image.open(source).convert('RGBA')
        stem = source.stem
        if stem in ('north-grove', 'leaf-shadow', 'waterside-herbs'):
            art = art.resize((art.width * SCALE, art.height * SCALE), Image.Resampling.NEAREST)
            position = (row['x'] * SCALE, row['y'] * SCALE)
        elif stem == 'western-bank':
            art = art.resize((art.width, HEIGHT), Image.Resampling.NEAREST)
            position = (0, 0)
        elif stem == 'east-canopy':
            art = art.resize((art.width, HEIGHT - 52), Image.Resampling.NEAREST)
            position = (WIDTH - art.width, 6)
        elif stem in ('southwest-canopy', 'southeast-canopy'):
            art = art.resize((art.width * SCALE, art.height * SCALE), Image.Resampling.NEAREST)
            position = (row['x'] * SCALE, HEIGHT - art.height)
        else:
            position = (row['x'] * SCALE, row['y'] * SCALE)
        canvas.alpha_composite(art, position)
    return props


def compose(layers, tiles):
    canvas = Image.new('RGBA', (WIDTH, HEIGHT))
    for name in [f'{i:02d}_' for i in range(6)]:
        key = next(key for key in layers if key.startswith(name))
        gids, _ = layers[key]
        for index, gid in enumerate(gids):
            if gid:
                x = index % 80 * CELL
                y = index // 80 * CELL
                tile = tiles[gid].resize((CELL * SCALE, CELL * SCALE), Image.Resampling.NEAREST)
                canvas.alpha_composite(tile, (x * SCALE, y * SCALE))

    inputs = {MAP}
    placements = load_placements(inputs)
    place_clusters(canvas, placements, inputs)
    props = place_props(canvas, placements, inputs)

    # Small, native-pixel accents occupy the newly opened street edges.
    additions = [
        ('bell-lamp.png', 271, 347),
        ('west-bank-bloom.png', 286, 440),
        ('river-seat.png', 206, 454),
        ('bell-lamp.png', 1005, 494),
        ('dojo-garden.png', 1008, 572),
    ]
    for filename, x, y in additions:
        add_art(canvas, props, filename, x, y)
        inputs.add(props / filename)

    states = PRODUCTION / 'states'
    state_manifest = states / 'placement.json'
    inputs.add(state_manifest)
    for row in json.loads(state_manifest.read_bytes()):
        if row['layer'] != '16_state_clock_stopped':
            continue
        source = states / row['file']
        inputs.add(source)
        art = Image.open(source).convert('RGBA')
        box = art.getchannel('A').getbbox()
        if box:
            art = art.crop(box)
            tower_origin = (552, 34)
            position = (tower_origin[0] * SCALE + box[0] - tower_origin[0],
                        tower_origin[1] * SCALE + box[1] - tower_origin[1])
            canvas.alpha_composite(art, position)

    return canvas, inputs


def main():
    root = ET.parse(MAP).getroot()
    tiles = load_tiles(root)
    layers = read_layers(root, tiles)
    image, inputs = compose(layers, tiles)
    image.save(OUT)
    report = {
        'status': 'independent review preview; not a runtime map',
        'worldPixels': [WIDTH, HEIGHT],
        'pixelScale': 1,
        'sourceMap': str(MAP.relative_to(PRODUCTION).as_posix()),
        'sourceSha256': {str(path.relative_to(PRODUCTION).as_posix()): digest(path)
                         for path in sorted(inputs)},
        'previewSha256': digest(OUT),
        'addedDecorations': [{'file': filename, 'x': x, 'y': y}
                             for filename, x, y in additions_for_report()],
    }
    (HERE / 'provenance.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n',
                                          encoding='utf-8')
    print(f'Wrote {OUT} ({image.width}x{image.height})')


def additions_for_report():
    return [
        ('bell-lamp.png', 271, 347),
        ('west-bank-bloom.png', 286, 440),
        ('river-seat.png', 206, 454),
        ('bell-lamp.png', 1005, 494),
        ('dojo-garden.png', 1008, 572),
    ]


if __name__ == '__main__':
    main()
