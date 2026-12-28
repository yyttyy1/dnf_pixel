"""Compare unmodified Windows player captures; all generated files stay in p4-battlecompare."""
from argparse import ArgumentParser
import csv
from functools import lru_cache
from hashlib import sha256
import json
from math import floor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


TMP = Path(__file__).resolve().parents[4] / 'tmp'
OUT = TMP / 'p4-battlecompare'
OLD = TMP / 'p4-fightfilm/take-cj0x5h70'
TOWN = TMP / 'p4-towncapture/town-6nhmljpq/day-A.png'
ATLAS = TMP / 'p4-townbuild/run-town02/Project/Assets/Resources/P4/j51/battle'
DATA = json.loads((ATLAS / 'index.json').read_bytes())
CLIPS = {c['id']: c['frames'] for c in DATA['clips']}
W, H, SCALE = 1280, 720, 720 / 672
BYTES = W * H * 3
# Old film has no TSV. Identified by matching the visible hands and sword from J51
# to the unmodified RGB capture. Index, slot, rounded ground x, facing.
SAMPLES = {
    'combatIdle': [(0, 0, 280, 1)],
    'A': [(604, 1, 520, 1), (607, 4, 520, 1), (609, 8, 610, 1),
          (611, 11, 610, -1), (617, 15, 610, -1), (627, 23, 610, -1)],
    'S': [(631, 0, 608, -1), (637, 5, 608, -1), (647, 12, 608, -1),
          (649, 15, 608, -1), (651, 18, 608, -1), (664, 28, 608, -1)],
}
CAPTIONS = {'A': ['起手', '压身', '突进', '回斩', '带剑', '收势'],
            'S': ['起手', '提剑', '蓄力', '挥落', '下劈', '收势']}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_frame(take, i):
    with (take / 'frames.rgb').open('rb') as source:
        source.seek(i * BYTES)
        data = source.read(BYTES)
    require(len(data) == BYTES, (take, i))
    # Unity RGB24 has bottom row first, unlike PNG.
    return Image.frombytes('RGB', (W, H), data, 'raw', 'RGB', 0, -1), sha256(data).hexdigest()


def read_new(take):
    require(take.parent == TMP / 'p4-battlefilm' and take.name.startswith('take-'), take)
    info = json.loads((take / 'inputs.json').read_bytes())
    require(json.loads((take / 'exit.json').read_bytes()) ==
            dict(exit=0, source=info['source'], raw=info['raw']), 'take not completed')
    with (take / 'frames.tsv').open(encoding='utf-8-sig') as src:
        rows = list(csv.DictReader(src, delimiter='\t'))
    require(len(rows) >= 1200 and (take / 'frames.rgb').stat().st_size == len(rows) * BYTES, 'short take')
    require(all(i == int(r['index']) and int(rows[0]['frame']) + i == int(r['frame'])
                for i, r in enumerate(rows)), 'discontinuous frame numbers')
    return rows


def match_new(rows, clip, index, slot, x, face):
    y = 500 if clip == 'combatIdle' else 516
    # Pause before the first input shifts capture indices, not the actions. Keep
    # matching within this one combo; reject a different position, pose or facing.
    candidates = [r for r in rows if r['clip'] == clip and r['paused'] == 'False'
                  and int(r['slot']) == slot and int(r['facing']) == face
                  and round(float(r['x'])) == x and round(float(r['y'])) == y
                  and abs(int(r['age']) - index) <= 2]
    require(candidates, ('missing paired frame', clip, index, slot, x, face))
    return min(candidates, key=lambda r: abs(int(r['age']) - index))


@lru_cache(None)
def page(n):
    return Image.open(ATLAS / f'page{n}.png').convert('RGBA')


@lru_cache(None)
def tile(n):
    require(n > 0, n)
    c = DATA['cells'][n - 1]
    p = page(c['page'])
    x, y = c['x'], p.height - c['y'] - c['h']
    return c, p.crop((x, y, x + c['w'], y + c['h']))


def projected(ident, cx, cy, face, scale):
    # Sample solid texels at pixel centres using the captured point filter.
    c, sprite = tile(ident)
    a, b = sorted((cx + face * c['dx'] * scale, cx + face * (c['dx'] + c['w']) * scale))
    top = cy - (c['dy'] + c['h']) * scale
    for x in range(floor(a), floor(b) + 1):
        u = floor(face * (x + .5 - cx) / scale) - c['dx']
        if not 0 <= u < c['w']:
            continue
        for y in range(floor(top), floor(top + c['h'] * scale) + 1):
            v = floor((y + .5 - top) / scale)
            if 0 <= v < c['h']:
                pixel = sprite.getpixel((u, v))
                if pixel[3] == 255:
                    yield x, y, pixel[:3]


def grip(raw, slot, cx, cy, face, scale, moved):
    # Search each rigid layer independently. Pairwise offsets are measured, not
    # inferred from the new pose keys. Weapon score excludes pixels behind hands.
    px = raw.load()
    radius = 10 if moved else 1
    hand = list(projected(slot['hands'][0], cx, cy, face, scale))
    hidden = {(x, y) for x, y, _ in hand}
    weapon = [(x, y, rgb) for x, y, rgb in projected(slot['weapon'][0], cx, cy, face, scale)
              if (x, y) not in hidden]

    def fit(points):
        n, _, dx, dy = max((sum(px[x + i, y + j] == c for x, y, c in points), -abs(i) - abs(j), i, j)
                           for i in range(-radius, radius + 1) for j in range(-radius, radius + 1))
        return dict(offset=[dx, dy], hits=n, total=len(points), fit=round(n / len(points), 3))

    hands, sword = fit(hand), fit(weapon)
    miss = max(abs(i - j) for i, j in zip(hands['offset'], sword['offset']))
    return dict(hand=hands, sword=sword, offset_difference=miss)


def colors(s):
    return {tuple(bytes.fromhex(hexcode)) for hexcode in s.split()}


HAIR = colors('443f4b 6e6b83 b9b5ca dfddee')
BOOTS = colors('2c3249 413f5d 585d71 242333 9b9cb0')
PANTS = colors('0838a1 3152a7 375fb5 03227d 011d70')


def body_marks(raw, cx, cy, face, scale, slot, idle):
    x0, y0 = round(cx), round(cy)
    if idle:
        # First and last screen rows can be partially covered by the sprite edge.
        # Check both against the adjacent background and the unblended atlas colour.
        points = list(projected(slot['body'][0], cx, cy, face, scale))
        bounds = []
        for direction in [-1, 1]:
            y = direction * max(direction * j for _, j, _ in points)
            matches = 0
            for i, j, color in points:
                if j != y:
                    continue
                bg = raw.getpixel((i, j + direction))
                actual = raw.getpixel((i, j))
                err = min(max(abs(v - (t * a + (1 - t) * b)) for v, a, b in zip(actual, color, bg))
                          for t in (.25, .5, .75, 1))
                matches += err <= 4 and max(abs(v - b) for v, b in zip(actual, bg)) > 5
            require(matches >= 3, ('idle boundary', y, matches))
            bounds.append(y)
        return *bounds, {}
    points = [(x, y, raw.getpixel((x, y))) for x in range(x0 - 70, x0 + 71)
              for y in range(y0 - 155, y0 + 3)]
    hair = [(x, y) for x, y, c in points if c in HAIR and y < cy - 60 * scale]
    boots = [(x, y) for x, y, c in points if c in BOOTS and y > cy - 19 * scale]
    pants = [(x, y) for x, y, c in points if c in PANTS and cy - 48 * scale < y < cy - 9 * scale]
    require(hair and boots and pants, ('obscured actor', cx, cy))
    top = min(y for x, y in hair)
    bottom = max(y for x, y in boots)
    middle = lambda pts: round(face * (sum(x + .5 for x, y in pts) / len(pts) - cx), 1)
    return top, bottom, dict(hair_center=middle(hair), trousers_center=middle(pants),
                             boot_span=max(x for x, _ in boots) - min(x for x, _ in boots) + 1)


def measure(take, rows, clip, sample):
    index, slot, x, face = sample
    idle = clip == 'combatIdle'
    y = 500 if idle else 516
    cx, cy = 640 + (x - 597) * SCALE, y * SCALE
    if rows:
        row = match_new(rows, clip, *sample)
        index = int(row['index'])
    scale = SCALE * (.68 if rows else 1)
    raw, frame_hash = read_frame(take, index)
    pose = CLIPS[clip][slot]
    top, bottom, markers = body_marks(raw, cx, cy, face, scale, pose, idle)
    stats = dict(index=index, rgb_sha256=frame_hash, clip=clip, slot=slot, foot=[round(cx), round(cy)],
                 face=face, crown_row=top, sole_row=bottom, height=bottom - top + 1,
                 sole_clearance=round(cy) - 1 - bottom, **markers,
                 **grip(raw, pose, cx, cy, face, scale, rows and not idle))
    if rows:
        stats.update(age=int(row['age']), ms=float(row['ms']))
    return raw, stats


def town():
    require(digest(TOWN) == 'faa7f1b4cae1c80597d12d3d5736c8d3deac19160b4f81d0ea08c8f44b4af2ac', TOWN)
    raw = Image.open(TOWN).convert('RGB')
    # Hair outline and rear boot are cooler than the sand-coloured spawn area.
    contour = [y for x in range(628, 636) for y in range(345, 455)
               if raw.getpixel((x, y))[2] > raw.getpixel((x, y))[1]]
    top, bottom = min(contour), max(contour)
    require((top, bottom) == (354, 447), (top, bottom))
    return raw, dict(foot=[640, 448], crown_row=top, sole_row=bottom, height=bottom - top + 1,
                     png_sha256=digest(TOWN))


@lru_cache(None)
def font(size, bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/msyh' + ('bd' if bold else '') + '.ttc', size)


BACKGROUND, WHITE, LIGHT, GOLD, MINT = '#151d29', '#fff8e7', '#bbc8d3', '#f0be75', '#77e0c9'


def place(sheet, x, y, frame, zoom=1):
    raw, stats = frame
    fx, fy = stats['foot']
    box = (fx - 110, fy - 158, fx + 110, fy + 24)
    piece = raw.crop(box)
    if zoom > 1:
        piece = piece.resize((220 * zoom, 182 * zoom), Image.Resampling.NEAREST)
    sheet.paste(piece, (x, y))
    draw = ImageDraw.Draw(sheet)
    for left, right in ((x - 6, x - 1), (x + piece.width, x + piece.width + 5)):
        for mark in (158, 158 - 94):
            yy = y + zoom * mark
            draw.rectangle((left, yy - 1, right, yy), MINT if mark == 158 else GOLD)


def print_metric(stats):
    return f"{stats['height']} px"


def save(sheet, dest):
    if not dest.exists():
        with dest.open('xb') as f:
            sheet.save(f, format='PNG')
    with Image.open(dest) as result:
        require(result.size == sheet.size and result.tobytes() == sheet.tobytes(), dest)
    return digest(dest)


def proportions(reference, before, after):
    sheet = Image.new('RGB', (1440, 562), BACKGROUND)
    d = ImageDraw.Draw(sheet)
    d.text((32, 16), '剑士   /   从站街到战斗', font=font(29, True), fill=WHITE)
    d.text((1408, 38), '1280 × 720 实机裁片   ·   统一放大 2 倍', font=font(20), fill=LIGHT, anchor='rm')
    for j, (label, item, accent) in enumerate([('城镇站街', reference, WHITE),
                                              ('原版战斗待机', before, GOLD),
                                              ('新版战斗待机', after, MINT)]):
        x = 32 + 468 * j
        d.text((x, 89), label, font=font(24, True), fill=accent, anchor='lm')
        d.text((x + 440, 89), print_metric(item[1]), font=font(24, True), fill=accent, anchor='rm')
        place(sheet, x, 122, item, 2)
    d.text((32, 510), '高度按原画面发顶到靴底计，不含剑尖。', font=font(20), fill=LIGHT)
    d.text((1170, 523), '━   站街发顶', font=font(19), fill=GOLD, anchor='rm')
    d.text((1408, 523), '━   脚底基准', font=font(19), fill=MINT, anchor='rm')
    return sheet


def action_sheet(before, after):
    sheet = Image.new('RGB', (1544, 1050), BACKGROUND)
    d = ImageDraw.Draw(sheet)
    d.text((32, 16), '剑士   /   出招与收势', font=font(28, True), fill=WHITE)
    d.text((1512, 36), '实机裁片   ·   原图 1∶1   ·   同一动作帧上下对照', font=font(20), fill=LIGHT, anchor='rm')
    for i, (clip, label) in enumerate([('A', '追斩'), ('S', '破势')]):
        y = 102 + i * 462
        d.text((54, y), label, font=font(23, True), fill=WHITE, anchor='mm')
        for j, title in enumerate(CAPTIONS[clip]):
            x = 102 + j * 238
            d.text((x + 110, y), title, font=font(20), fill=LIGHT, anchor='mm')
            for k, (version, name, color) in enumerate([(before, '原版', GOLD), (after, '新版', MINT)]):
                row = y + 31 + k * 198
                frame = version[clip][j]
                if j == 0:
                    d.text((54, row + 91), name, font=font(20, True), fill=color, anchor='mm')
                place(sheet, x, row, frame)
    d.text((32, 1018), '各格按角色脚点平移，保留实机转向与特效。', font=font(19), fill=LIGHT, anchor='lm')
    d.text((1300, 1018), '━   站街发顶', font=font(18), fill=GOLD, anchor='rm')
    d.text((1512, 1018), '━   脚底基准', font=font(18), fill=MINT, anchor='rm')
    return sheet


def run(take):
    require((OLD / 'frames.rgb').stat().st_size == 1677 * BYTES, 'old RGB size')
    reference = town()
    report = {'town': reference[1], 'atlas': digest(ATLAS / 'index.json')}
    dest = OUT / (take.name if take else 'baseline')
    dest.mkdir(parents=True, exist_ok=True)
    captures = []
    for source in ([OLD, take] if take else [OLD]):
        rows = read_new(source) if source == take else None
        frames = {clip: [measure(source, rows, clip, sample) for sample in samples]
                  for clip, samples in SAMPLES.items()}
        records = [record for group in frames.values() for _, record in group]
        for item in records:
            print(source.name, item['clip'], item['slot'], item['index'], item['height'],
                  item['sole_clearance'], item['hand']['fit'], item['sword']['fit'], item['offset_difference'])
            require(abs(item['sole_clearance']) <= 2 and item['offset_difference'] <= 1 and
                    min(item[k]['fit'] for k in ('hand', 'sword')) >= .3, item)
        report[source.name] = records
        captures.append(frames)
    if take:
        old, new = captures
        report['frames_tsv'] = digest(take / 'frames.tsv')
        report['images'] = {
            '站街与战斗待机.png': save(proportions(reference, old['combatIdle'][0], new['combatIdle'][0]),
                                      dest / '站街与战斗待机.png'),
            '追斩与破势.png': save(action_sheet(old, new), dest / '追斩与破势.png'),
        }
    else:
        sheet = Image.new('RGB', (1440, 410), BACKGROUND)
        for row, clip in enumerate(('A', 'S')):
            for j, frame in enumerate(captures[0][clip]):
                place(sheet, 10 + j * 240, 10 + row * 204, frame)
        save(sheet, dest / 'old-only.png')
    contents = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    path = dest / 'measurements.json'
    if not path.exists():
        with path.open('x', encoding='utf-8', newline='\n') as f:
            f.write(contents)
    require(path.read_text(encoding='utf-8') == contents, path)
    print(dest, digest(path))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('take', type=Path, nargs='?', help='BattleFilm take directory. Omit for baseline only.')
    args = parser.parse_args()
    run(args.take.resolve(strict=True) if args.take else None)
