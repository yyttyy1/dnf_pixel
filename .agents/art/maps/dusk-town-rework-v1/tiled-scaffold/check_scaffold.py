"""Check the editable DuskTown layout, never install or approve art."""

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
SOURCE = HERE / 'tiled' / 'DuskTown.tmx'
BASE = '''00_ground_base 01_ground_grass_detail 02_paths 03_plaza 04_path_edging
05_water 06_ground_shadow 07_buildings_back 08_buildings_main 09_buildings_front
10_props_back 11_props_main 12_foliage 13_lamps_and_lights 14_foreground_canopy'''.split()
STATES = {
    '15_state_bridge_open': 'town_bridge_open.png',
    '16_state_clock_stopped': 'town_clock_stopped.png',
    '17_state_clock_ringing': 'town_clock_ringing.png',
    '18_state_inn_open': 'town_inn_open.png',
    '19_state_lamps_gate_on': 'town_lamp_gate_on.png',
    '20_state_lamps_all_on': 'town_lamps_all_on.png',
    '21_state_lamplighter_rescued': 'town_lamplighter_rescued.png',
}
LAYERS = BASE + list(STATES)
EXPORTS = {'town_base.png': BASE, **{file: [name] for name, file in STATES.items()}}
GROUPS = {'90_objects_anchors': 10, 'obstacles_raw': 12, 'obstacles_expanded7': 12,
          'hud_safe': 3, 'walkable': 1}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def props(node):
    return {p.attrib['name']: p.get('value', p.text) for p in node.findall('properties/property')}


def run(exe, *args):
    result = subprocess.run([exe, *args], capture_output=True, timeout=20,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    require(result.returncode == 0 and not result.stderr.strip(),
            f'{exe.name} {result.returncode}: {result.stderr.decode(errors="replace")}')


def check_source(tiled, temp):
    root = ET.parse(SOURCE).getroot()
    require(root.get('orientation') == 'orthogonal' and root.get('infinite') == '0'
            and [int(root.get(k)) for k in ('width', 'height', 'tilewidth', 'tileheight')]
            == [80, 45, 8, 8], 'Expected a finite 80×45 orthogonal map on an 8 px grid')
    require(props(root)['conceptApproved'] == 'false', 'This checker is for unapproved studies only')
    refs = []
    atlases = {'terrain': 'terrain', 'buildings': 'landmarks', 'props': 'props', 'states': 'states'}
    for i, (name, sheet) in enumerate(atlases.items()):
        ref = root.findall('tileset')[i]
        expected = f'tilesets/{name}.tsx'
        first = 1 + i * 64
        require(ref.get('source') == expected and int(ref.get('firstgid')) == first, expected)
        path = SOURCE.parent / expected
        ts = ET.parse(path).getroot()
        require(ts.get('name') == name and props(ts)['placeholder'] == 'true', expected)
        require([int(ts.get(k, 0)) for k in ('tilewidth', 'tileheight', 'columns', 'tilecount',
                                             'margin', 'spacing')] == [8, 8, 8, 64, 0, 0], expected)
        image = ts.find('image')
        require(image.get('source') == f'../tiles/{sheet}.png' and image.get('width') == '64'
                and image.get('height') == '64', expected)
        with Image.open(path.parent / image.get('source')) as im:
            im.load()
            require((im.format, im.mode, im.size) == ('PNG', 'RGBA', (64, 64)), sheet)
            lo, hi = im.getchannel('A').getextrema()
            refs.append(f'| `{expected}` | `{image.get("source")}` | {first}–{first + 63} | {lo}–{hi} |')
    require(len(root.findall('tileset')) == len(refs), 'Unexpected atlas')

    # Tiled itself must parse the same cells and geometry as the XML reader.
    out = temp / 'roundtrip.json'
    run(tiled, '--export-map', 'json', SOURCE, out)
    data = json.loads(out.read_bytes())
    require(data['tiledversion'] == '1.12.2', 'Use Tiled 1.12.2 for the recorded baseline')
    layers = root.findall('layer') + root.findall('objectgroup')
    require([layer.get('name') for layer in layers] == LAYERS + list(GROUPS), 'Layer order')
    rows, objects = [], {}
    for layer, exported in zip(layers, data['layers'], strict=True):
        name = layer.get('name')
        require(exported['name'] == name and all(float(layer.get(k, 0)) == 0 for k in
                ('offsetx', 'offsety', 'x', 'y')) and exported['visible'] == (name in BASE), name)
        if name in GROUPS:
            require(props(layer)['doNotExportToRuntime'] == 'true', name)
            group = {obj.get('name'): obj for obj in layer.findall('object')}
            require(len(group) == len(exported['objects']) == GROUPS[name], name)
            for obj in exported['objects']:
                original = group[obj['name']]
                require(all(float(original.get(k, 0)) == obj[k] for k in
                            ('x', 'y', 'width', 'height', 'id')) and obj['rotation'] == 0, obj['name'])
            objects[name] = group
        else:
            require(layer.find('data').get('encoding') == 'csv', name)
            gids = list(map(int, layer.findtext('data').split(',')))
            require((exported['width'], exported['height']) == (80, 45) and len(gids) == 3600
                    and gids == exported['data'] and all(0 <= gid <= 256 for gid in gids), name)
            used = ', '.join(map(str, sorted(set(gids) - {0}))) or '空槽'
            rows.append(f'| `{name}` | {len(gids)} | {len(gids) - gids.count(0)} | {used} |')
    for tag, counter in [('.//object', 'nextobjectid'), ('./layer', 'nextlayerid')]:
        nodes = root.findall(tag) if counter == 'nextobjectid' else layers
        ids = {int(node.get('id')) for node in nodes}
        require(len(ids) == len(nodes) and 0 < min(ids) <= max(ids) < int(root.get(counter)), counter)
    require(props(root.find('objectgroup'))['interactionRadiusPx'] == '40', 'Interaction radius')
    return refs, rows, objects


def box(node):
    x, y, w, h = (int(node.get(k)) for k in ('x', 'y', 'width', 'height'))
    return x, y, x + w, y + h


def read_table(name):
    with (REPO / 'Config' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as src:
        return list(csv.DictReader(src))


def check_layout(objects):
    area, = [r for r in read_table('WorldArea') if r['Id'] == 'dusk_town']
    town = [r for r in read_table('WorldInteractable') if r['Area'] == area['Id']]
    points = {r['Id']: (int(r['X']), int(r['Y'])) for r in town}
    spawn = int(area['EntryX']), int(area['EntryY'])
    bounds = tuple(map(int, area['Bounds'].split('|')))
    require(bounds == (28, 34, 612, 326) and box(objects['walkable']['foot_bounds']) ==
            (bounds[0], 360 - bounds[3], bounds[2], 360 - bounds[1]), 'Foot bounds')
    anchors = objects['90_objects_anchors']
    require(len(points) == len(town) == 9 and set(anchors) == set(points) | {area['Id']}, 'Anchor IDs')
    for name, (x, y) in {area['Id']: spawn, **points}.items():
        o = anchors[name]
        p = props(o)
        kind = 'spawn' if name == area['Id'] else next(r['Kind'] for r in town if r['Id'] == name)
        require(o.find('point') is not None and o.get('type') == kind and p['gameId'] == name
                and (int(o.get('x')), int(o.get('y'))) == (x, 360 - y)
                and (float(p['gameX']), float(p['gameY'])) == (x, y), name)

    # Bind the static sample to the game's current rectangle list, not to a second hand-copied list.
    src = REPO / 'Assets/Scripts/Adventure'
    game = (src / 'M3TownGame.cs').read_text(encoding='utf-8-sig')
    section = game.split('private void RefreshTownObstacles()', 1)[1].split('walk.SetObstacles', 1)[0]
    fixed, bridge = section.split('if (World.Facility("town.bridge") != "repaired")')
    require('float bestDistance = 40f * 40f;' in game and 'distance >= bestDistance' in game,
            'Check FindNearby radius/ordering')
    walk = (src.parent / 'World/WorldService.cs').read_text(encoding='utf-8-sig')
    require(all(t in walk for t in ['const float radius = 7f;', 'Math.Max(28, Math.Min(612,',
            'Math.Max(34, Math.Min(326,', 'x + radius > row.minX', 'x - radius < row.maxX',
            'y + radius > row.minY', 'y - radius < row.maxY']), 'Recheck TownWalkController')
    expected = {}
    for text, condition in [(fixed, None), (bridge, 'town.bridge != repaired')]:
        for values in re.findall(r'Rect\((\d+), (\d+), (\d+), (\d+)\)', text):
            left, right, low, high = map(int, values)
            expected[left, low, right, high] = condition
    require(len(expected) == 12 and list(expected.values()).count(None) == 11, 'Runtime obstacles')
    blocks = {}
    for name, o in objects['obstacles_raw'].items():
        p = props(o)
        a, b, c, d = (int(p[k]) for k in ('gameXMin', 'gameYMin', 'gameXMax', 'gameYMax'))
        condition = expected.pop((a, b, c, d))
        require(box(o) == (a, 360 - d, c, 360 - b) and p.get('condition') == condition
                and (name == 'bridge_obstacle') == bool(condition), name)
        expanded = objects['obstacles_expanded7'][name + '_expanded7']
        q = props(expanded)
        require(q['source'] == name and q['expansionPx'] == '7' and q.get('condition') == condition
                and box(expanded) == (a - 7, 353 - d, c + 7, 367 - b), name + ' +7')
        blocks[name] = a - 7, b - 7, c + 7, d + 7
    require(blocks['west_bank_north'][1] > blocks['west_bank_south'][3], 'West bank orientation')

    hud = (src / 'M3TownHud.cs').read_text(encoding='utf-8-sig')
    rects = re.findall(r'Box\(new Rect\((\d+), (\d+), (W|\d+), (\d+)\)', hud)
    for name, values in zip(('hud_top', 'hud_bottom', 'interaction_prompt_safe'), rects[:3], strict=True):
        x, y, w, h = [640 if v == 'W' else int(v) // 2 for v in values]
        require(box(objects['hud_safe'][name]) == (x, y, x + w, y + h), name)
    return spawn, bounds, points, blocks


def flood(spawn, bounds, points, blocks, repaired):
    xmin, ymin, xmax, ymax = bounds
    rects = [r for name, r in blocks.items() if not repaired or name != 'bridge_obstacle']
    free = {(x, y) for y in range(ymin, ymax + 1) for x in range(xmin, xmax + 1)
            if not any(a < x < c and b < y < d for a, b, c, d in rects)}
    require(spawn in free, 'Blocked spawn')
    queue, reached, best = deque([spawn]), {spawn}, {}
    while queue:
        x, y = queue.popleft()
        for pos in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if pos in free and pos not in reached:
                reached.add(pos)
                queue.append(pos)
        # Strictly closer only, preserving CSV order on ties as in FindNearby.
        distance, target = 1600, None
        for name, (cx, cy) in points.items():
            squared = (cx - x) ** 2 + (cy - y) ** 2
            if squared < distance:
                distance, target = squared, name
        if target and (target not in best or distance < best[target][0]):
            best[target] = distance, (x, y)
    require(best.keys() == points.keys(), f'Unreachable: {points.keys() - best.keys()}')
    require(len(reached) == (74894 if repaired else 71862), 'M3 connected area changed')
    return reached, {k: v[1] for k, v in best.items()}


def rasterize(tool, source, output, names):
    layers = [arg for name in names for arg in ('--show-layer', name)]
    run(tool, '--no-smoothing', '--ignore-visibility', '--hide-object-layers', *layers, source, output)
    with Image.open(output) as image:
        require((image.format, image.mode, image.size) == ('PNG', 'RGBA', (640, 360)), output.name)
        return image.copy()


def check_export(tool, temp):
    # Copy just the nine named inputs; tests must not rely on adjacent project files.
    clone = temp / 'relocated' / SOURCE.name
    for path in [SOURCE, *SOURCE.parent.glob('tilesets/*.tsx'), *SOURCE.parent.glob('tiles/*.png')]:
        dest = clone.parent / path.relative_to(SOURCE.parent)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
    rows = []
    for file, names in EXPORTS.items():
        im = rasterize(tool, SOURCE, temp / file, names)
        copy = rasterize(tool, clone, temp / 'copy.png', names)
        require(im.tobytes() == copy.tobytes(), f'Relocation changed pixels: {file}')
        alpha = im.getchannel('A')
        lo, hi = alpha.getextrema()
        count = 640 * 360 - alpha.histogram()[0]
        bbox = alpha.getbbox() or '空'
        if file == 'town_base.png':
            require(lo == 255, 'Base must cover the canvas')
            base = im.tobytes()
        else:
            require(hi == 0, f'{file}: state art added; review it separately from scaffold checks')
        digest = hashlib.sha256(im.tobytes()).hexdigest()
        rows.append(f'| `{file}` | {lo}–{hi} | {count} | {bbox} | `{digest[:16]}` |')

    # Blank real slots alone cannot demonstrate isolation. Add seven distinct test cells only
    # to the disposable clone, all at once. Each exported overlay must contain only its cell.
    xml = ET.parse(clone)
    for i, name in enumerate(STATES):
        gids = ['0'] * 3600
        gids[(i + 1) * 80 + i + 2] = str(193 + i)
        xml.find(f"layer[@name='{name}']/data").text = ','.join(gids)
    xml.write(clone, encoding='utf-8')
    for i, name in enumerate(STATES):
        x, y = 8 * (i + 2), 8 * (i + 1)
        probe = rasterize(tool, clone, temp / 'probe.png', [name])
        alpha = probe.getchannel('A')
        require(alpha.getbbox() == (x, y, x + 8, y + 8)
                and alpha.histogram()[0] == 640 * 360 - 64, f'Layer isolation: {name}')
    require(rasterize(tool, clone, temp / 'probe.png', BASE).tobytes() == base,
            'Test cells leaked into base')
    return rows


def overlaps(reached):
    root = ET.parse(SOURCE)
    occupied = {i for name in BASE[7:10]
                for i, gid in enumerate(root.findtext(f"layer[@name='{name}']/data").split(','))
                if int(gid)}
    return {(x, 360 - y) for x, y in reached if (360 - y) // 8 * 80 + x // 8 in occupied}


def guide(objects, reached, nearest, overlap):
    image = Image.new('RGB', (640, 360), '#19273a')
    draw = ImageDraw.Draw(image)
    text = ImageFont.truetype('msyh.ttc', 11)
    title = ImageFont.truetype('msyhbd.ttc', 13)
    draw.point([(x, 360 - y) for x, y in reached], '#265655')
    draw.point(list(overlap), '#b24d4c')
    draw.rectangle(box(objects['walkable']['foot_bounds']), outline='#92ceb1')
    for o in objects['obstacles_raw'].values():
        rect = box(o)
        if 'condition' in props(o):
            draw.rectangle(rect, '#75502f', '#ffbe58')
        else:
            draw.rectangle(rect, '#36465e', '#8297ac')
    for o in objects['obstacles_expanded7'].values():
        draw.rectangle(box(o), outline='#f3b371' if 'condition' in props(o) else '#586780')
    names = {r['Id']: r['Name'] for r in read_table('WorldInteractable')}
    for name, o in objects['90_objects_anchors'].items():
        x, y = int(o.get('x')), int(o.get('y'))
        if name in nearest:
            for angle in range(0, 360, 12):
                draw.arc((x - 40, y - 40, x + 40, y + 40), angle, angle + 5, '#a1bfc4')
            a, b = nearest[name]
            draw.line((x, y, a, 360 - b), '#67edcf')
            draw.rectangle((a - 2, 358 - b, a + 2, 362 - b), '#67edcf')
        else:
            draw.rectangle((x - 2, y - 2, x + 2, y + 2), '#ffbe58')
        draw.ellipse((x - 5, y - 5, x + 5, y + 5), outline='#fffbda', width=1)
        draw.text((x, y + 13), names.get(name, '出生点'), '#fffbda', font=text, anchor='mm',
                  stroke_width=2, stroke_fill='#19273a')
    for o in objects['hud_safe'].values():
        x0, y0, x1, y1 = box(o)
        draw.rectangle((x0, y0, x1 - 1, y1 - 1), '#243964')
    draw.text((12, 16), '暮铃镇   /   脚底与障碍核对', '#edf4ff', font=title, anchor='lm')
    draw.text((627, 16), '断桥 · 救援前      640 × 360      仅供定位，概念待选', '#bfd8ff', font=text, anchor='rm')
    draw.text((320, 319), '交互提示区  ·  HUD', '#b3d2f6', font=text, anchor='mm')
    legend = [('#549c90', '可达'), ('#8297ac', '固定障碍'), ('#ffbe58', '断桥障碍'),
              ('#b24d4c', '建筑格压通路'), ('#67edcf', '最近站位'), ('#b3d2f6', 'HUD')]
    for x, (color, label) in zip([12, 94, 193, 297, 432, 545], legend):
        draw.rectangle((x, 345, x + 7, 352), color)
        draw.text((x + 13, 348), label, '#edf4ff', font=text, anchor='lm')
    return image


def validate(tiled_dir, temp, record):
    refs, rows, objects = check_source(tiled_dir / 'tiled.exe', temp)
    spawn, bounds, points, blocks = check_layout(objects)
    closed, before = flood(spawn, bounds, points, blocks, False)
    opened, after = flood(spawn, bounds, points, blocks, True)
    overlap = overlaps(closed)
    exports = check_export(tiled_dir / 'tmxrasterizer.exe', temp)
    print(f'Tiled 1.12.2: {len(rows)} layers, {len(refs)} atlases, {sum(GROUPS.values())} objects.')
    print(f'Reachable: {len(closed)}/{len(opened)}, 9/9 interactions in both states.')
    print('8/8 RGBA exports reproducible; 7/7 isolation probes passed. PLACEHOLDERS ONLY.')
    report = [
        '# 暮铃镇 · Tiled 脚手架检查', '',
        '由 `check_scaffold.py --record` 生成。**结构、几何与导出复现通过；概念未选、正式美术未通过。**', '',
        '## 布局与锚点', '',
        '![脚底、HUD、障碍与建筑格覆盖](layout-guide.png)', '',
        f'游戏坐标出生点 `{spawn}`，Tiled 为 `{(spawn[0], 360-spawn[1])}`。脚底含边界 X=28–612、Y=34–326。'
        '取 CSV 点与 `RefreshTownObstacles` 中 11 个固定、1 个条件矩形，在各边外扩 7 px 后，仅内部禁行。', '',
        f'以 1 px 四邻连通计算，断桥 **{len(closed):,}**、修桥 **{len(opened):,}** 个可达站位。'
        '按严格距离 <40 px、同距保留 CSV 首项计算，救人前均能触发九点。救人后游戏会跳过裂墙。', '',
        '| ID | 游戏中心 | Tiled 中心 | 断桥最近站位（游戏） | 修桥最近站位（游戏） |',
        '|---|---|---|---|---|',
        *[f'| `{key}` | {(x, y)} | {(x, 360-y)} | {before[key]} | {after[key]} |'
          for key, (x, y) in points.items()], '',
        '断桥从东岸触发；修桥后桥心可站。钟楼中心在旅馆扩展区内，保留东侧通道。山门双柱之间 X=286–350 可站。', '',
        f'红色：07–09 非空建筑格与可达脚底采样交集，断桥 **{len(overlap):,}** 点、修桥 **{len(overlaps(opened)):,}** 点。'
        '按 `(x//8, (360−y)//8)` 取格；这提示仓库下方等位置需对齐，不等于运行时新增碰撞。', '',
        '对象层仅作核对，默认隐藏：' + '、'.join(f'`{k}` × {len(v)}' for k, v in objects.items()) + '。', '',
        'HUD 安全区（左上原点，右下不含）：' + '、'.join(
            f'`{k}` {box(v)}' for k, v in objects['hud_safe'].items()) + '。', '',
        '## Tiled 1.12.2 解析', '',
        '固定正交 80×45、8 px；22 层 CSV 与 Tiled 导出 JSON 的每个 GID 一致。四张 64×64 RGBA 均为占位。', '',
        '| TMX → TSX | TSX → PNG | GID | Alpha |', '|---|---|---|---|', *refs, '',
        '| 层名 | 格数 | 非零格 | 使用 GID |', '|---|---:|---:|---|', *rows, '',
        '## 诊断导出', '',
        '原件与仅含地图、四个 TSX 和四个 PNG 的副本各导八图，640×360 RGBA 逐字节相同。'
        '另在临时副本同时置入七个不同测试格，七层各自只导出自身的 8×8，底图无变化。', '',
        '| 文件 | Alpha | 非零 Alpha 像素 | 包围盒 | RGBA SHA-256 前 16 位 |',
        '|---|---|---:|---|---|', *exports, '',
        '14–21 为空。七张全透明状态图仅证明空槽导出结果，正式验收必须拒收。未进行 Unity 导入、手感或图像质量验收。', '',
    ]
    text = '\n'.join(report)
    path = HERE / 'layout-report.md'
    manifest = HERE / 'provenance.json'
    source = json.loads(manifest.read_bytes())
    if record:
        guide(objects, closed, before, overlap).save(HERE / 'layout-guide.png')
        path.write_text(text, encoding='utf-8', newline='\n')
    else:
        require(path.read_text(encoding='utf-8') == text, 'Review differences before --record')
    files = []
    for record_path in source['files']:
        data = (HERE / record_path['path']).read_bytes()
        files.append(dict(path=record_path['path'], bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
    if record:
        source['files'] = files
        manifest.write_text(json.dumps(source, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    else:
        require(files == source['files'], 'Manifest stale; review source before --record')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tiled-dir', type=Path, default=Path('C:/Program Files/Tiled'))
    parser.add_argument('--record', action='store_true', help='Refresh the report, guide, and manifest')
    parser.add_argument('--keep-diagnostics', action='store_true', help='Keep eight local diagnostic PNGs')
    args = parser.parse_args()
    with TemporaryDirectory(dir=HERE) as work:
        validate(args.tiled_dir, Path(work), args.record)
        if args.keep_diagnostics:
            dest = HERE / 'diagnostic-export'
            dest.mkdir(exist_ok=True)
            require(dest.resolve().parent == HERE, 'Invalid diagnostic folder')
            for name in EXPORTS:
                require(not (dest / name).is_symlink(), name)
                shutil.copyfile(Path(work) / name, dest / name)
            print(dest)
    print('PASS scaffold checks')
