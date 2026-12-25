"""Pack semantic layers into four external atlases. Check a relocated copy with Tiled."""
from pathlib import Path
from xml.etree import ElementTree as ET
import json
import shutil
import subprocess

from PIL import Image, ImageChops

from planes import APPROVED, FILES, LAYERS, PACK, SIZE, compose, load, require

TILE = 8
COLS, ROWS = (v // TILE for v in SIZE)
MAP = 'DuskTown.tmx'
BANKS = {'terrain': range(6), 'buildings': range(6, 10),
         'props': range(10, 15), 'states': range(15, 22)}

# Reuse the original packer's GID, external atlas and XML functions in this
# process only. Neither its publisher nor its 640×360 scaffold is executed.
asm = load('town_v2_packer', PACK/'assembly/assemble.py')
require(asm.LAYERS == LAYERS and list(asm.sc.EXPORTS) == list(FILES.values()), 'Layer contract changed')
asm.COLS, asm.ROWS, asm.SIZE, asm.GRID = COLS, ROWS, SIZE, (COLS, ROWS, TILE, TILE)
asm.SHEETS['terrain'] = 'terrain'


def points(report):
    return {
        '90_objects_anchors': report['pinArt'],
        '91_camera_sites': {s['id']: [s['x'], s['y']] for s in report['sites']},
        '92_lamp_centers': {f'{group}_{n:02d}': xy for group in ('gate', 'street')
                            for n, xy in enumerate(report[group+'LampCenters'], 1)},
    }


def pack(folder, layers, report):
    for name in ('tilesets', 'tiles'):
        (folder/name).mkdir(parents=True)
    root = ET.Element('map', version='1.10', tiledversion='1.12.2', orientation='orthogonal',
                      renderorder='right-down', width=str(COLS), height=str(ROWS),
                      tilewidth=str(TILE), tileheight=str(TILE), infinite='0')
    props = ET.SubElement(root, 'properties')
    for name, value in {'layoutVariant': 'A-ring-street-districts-v02', 'approvedSourceSha256': APPROVED,
                        'artStatus': 'Layer candidate, no collision or gameplay data',
                        'anchorConvention': 'Structure feet except bridge = bay upper left'}.items():
        ET.SubElement(props, 'property', name=name, value=value)
    grids = {key: [0]*(COLS*ROWS) for key in LAYERS}
    images = dict(zip(LAYERS, layers, strict=True))
    tiles = []
    for bank, indices in BANKS.items():
        asm.pack(folder, root, bank, indices, images, grids, tiles)
    for i, key in enumerate(LAYERS):
        layer = ET.SubElement(root, 'layer', name=key, id=str(i+1), width=str(COLS), height=str(ROWS),
                              visible='1' if i < 15 or i == 16 else '0')
        ET.SubElement(layer, 'data', encoding='csv')
        asm.set_csv(layer, grids[key])
    next_id, layer_id = 1, len(LAYERS)+1
    for name, anchors in points(report).items():
        group = ET.SubElement(root, 'objectgroup', id=str(layer_id), name=name, visible='0')
        ET.SubElement(ET.SubElement(group, 'properties'), 'property', name='doNotExportToRuntime',
                      type='bool', value='true')
        layer_id += 1
        for name, (x, y) in anchors.items():
            obj = ET.SubElement(group, 'object', id=str(next_id), name=name, x=str(x), y=str(y))
            ET.SubElement(obj, 'point')
            next_id += 1
    root.set('nextlayerid', str(layer_id))
    root.set('nextobjectid', str(next_id))
    asm.write_xml(root, folder/MAP)


def run(exe, *args):
    result = subprocess.run([exe, *args], capture_output=True, timeout=45,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    require(result.returncode == 0 and not result.stderr.strip(),
            f'{exe.name} failed: {result.stderr.decode(errors="replace")}')


def verify(folder, tmp, cli, expected, report):
    # Only TMX, four TSX and four PNGs are copied. No project working directory
    # is needed for JSON export, rasterization, or independent GID reconstruction.
    clone = tmp/'isolated'
    shutil.copytree(folder, clone)
    require(sum(p.is_file() for p in clone.rglob('*')) == 9, 'Unexpected Tiled dependencies')
    root = ET.parse(clone/MAP).getroot()
    asm.check_map(root)
    tiles, ranges = [], {}
    for ts, bank in zip(root.findall('tileset'), BANKS, strict=True):
        first, ref = int(ts.get('firstgid')), ts.get('source')
        require(first == len(tiles)+1 and ref == f'tilesets/{bank}.tsx', bank)
        tiles.extend(asm.atlas(clone/ref))
        ranges[bank] = [first, len(tiles)]
    run(cli/'tiled.exe', '--export-map', 'json', clone/MAP, tmp/'parsed.json')
    data = json.loads((tmp/'parsed.json').read_bytes())
    groups = points(report)
    require([entry['name'] for entry in data['layers']] == LAYERS + list(groups), 'Tiled layer order')
    for entry in data['layers'][len(LAYERS):]:
        actual = {p['name']: (p['x'], p['y']) for p in entry['objects'] if p['point']}
        require(not entry['visible'] and actual == {k: tuple(v) for k, v in groups[entry['name']].items()},
                entry['name'])
    rendered, occupied = [], {}
    for i, (layer, target) in enumerate(zip(root.findall('layer'), expected, strict=True)):
        entry = data['layers'][i]
        gids = asm.read_csv(layer)
        lo, hi = next(ranges[k] for k, v in BANKS.items() if i in v)
        require(gids == entry['data'] and all(not gid or lo <= gid <= hi for gid in gids), LAYERS[i])
        require(entry['visible'] == (i < 15 or i == 16), LAYERS[i])
        occupied[LAYERS[i]] = sum(bool(gid) for gid in gids)
        im = asm.render(gids, tiles)
        require(occupied[LAYERS[i]] and im.tobytes() == target.tobytes(), f'Tile mismatch: {LAYERS[i]}')
        rendered.append(im)
    report.update(tiledVersion=data['tiledversion'], gidRanges=ranges, occupied=occupied)
    outputs = {i: (compose(rendered[:15]) if i == 0 else rendered[i]) for i in FILES}
    raster = cli/'tmxrasterizer.exe'
    refs = {'initial': compose([outputs[0], outputs[16]])}
    refs.update({name: outputs[i] for i, name in FILES.items()})
    errors = {}
    for name, image in refs.items():
        args = ['--no-smoothing', '--hide-object-layers']
        if name != 'initial':
            args.append('--ignore-visibility')
            for layer in asm.sc.EXPORTS[name]:
                args.extend(('--show-layer', layer))
        run(raster, *args, clone/MAP, tmp/'raster.png')
        with Image.open(tmp/'raster.png') as rasterized:
            require(rasterized.size == SIZE and rasterized.mode == 'RGBA', name)
            require(rasterized.getchannel('A').tobytes() == image.getchannel('A').tobytes(), name)
            diff = ImageChops.difference(image.convert('RGBa'), rasterized.convert('RGBa'))
            errors[name] = max(v for _, v in diff.getextrema())
            require(errors[name] <= (0 if name in ('initial', FILES[0]) else 1),
                    f'Tiled raster difference: {name}, {errors[name]}')
    report['tiledMaxPremultipliedChannelError'] = errors
    return outputs
