"""Rebuild the original first chapter's six-row Unity character atlases, plus previews."""
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ART = HERE.parents[2] / 'art/production-v1'
E1, E2, E3 = ART / 'E1/edge-v02', ART / 'E2', ART / 'E3'
OUTPUT = HERE / 'Resources/P4/beast1'
ROWS = ['idle', 'move', 'warning', 'active', 'recover', 'stagger']
THROW = [0, 90, 180, 285, 380, 450, 540, 675]
EXTRA = ['p2_phase', 'p1_bell', 'p2_bell', 'p1_hurt', 'p2_hurt', 'p2_wall_stun']
sys.path.insert(0, str(E3 / 'source'))
import poses as gate

# Use the original, individually keyed E1 and E2 joints. These files have the same
# basename as E3's module, so load the two separately, without changing sys.modules.
from importlib.util import module_from_spec, spec_from_file_location


def poses(folder):
    sys.path.insert(0, str(folder / 'source'))
    spec = spec_from_file_location('pose_' + folder.name, folder / 'source/poses.py')
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.clips


WATCHER = poses(E1.parent)
LYNX = poses(E2)
GUARD = {f'p{n}_{key}': segments for n in [1, 2] for key, segments in gate.actions(n)}
MOVES = {r['Id']: tuple(int(r[k + 'Ms']) for k in ['Warning', 'Active', 'Recovery'])
         for r in csv.DictReader((HERE.parents[3] / 'Config/EnemyAttack.csv').read_text('utf-8-sig').splitlines())}
REPORT = {}
SHEETS = {}
FIRED = dict(zip('osnmtv', ['#231e36', '#362c47', '#543f58', '#765468', '#bd8072', '#f0ab82']))


def load(path):
    with Image.open(path) as img:
        return img.convert('RGBA')


def row(title, frames, indices, duration):
    assert len(indices) == 8
    return dict(title=title, duration=duration, indices=indices, frames=frames)


def lamp(img, center, power, cool=True):
    """The head of the mechanical pin; light walks around its locked ring."""
    x, y = center
    d = ImageDraw.Draw(img)
    core, rim, dark = (('#e4fff1', '#55e1c6', '#175665') if cool
                       else ('#fff8bc', '#ffb041', '#8a3525'))
    d.polygon([(x-4, y-1), (x-1, y-4), (x+1, y-4), (x+4, y-1),
               (x+4, y+1), (x+1, y+4), (x-1, y+4), (x-4, y+1)], '#262338')
    track = [(-3, 1), (-3, -1), (-1, -3), (1, -3), (3, -1), (3, 1), (1, 3), (-1, 3), (-3, 1)]
    track = [(x + i, y + j) for i, j in track]
    d.line(track, dark, 1)
    if power:
        d.line(track[:1 + power], rim, 1)
    d.polygon([(x-1, y), (x, y-1), (x+1, y), (x, y+1)], core if power >= 6 else rim)
    if power >= 7:
        d.line(track[1:4], core)


def watcher():
    clips = json.loads((E1 / 'frames.json').read_text('utf8'))['clips']
    # Keep both mid-air frames of the two 250 ms strides. Retain every stance
    # in the strong startup and brake, even when the source hold is very short.
    picks = [[0, 0, 1, 2, 2, 3, 4, 5], list(range(8)), [0, 1, 2, 2, 3, 4, 4, 5],
             [0, 1, 2, 4, 5, 6, 7, 9], list(range(8)), [1, 2, 3, 4, 4, 5, 6, 7]]
    for key, indices in zip(ROWS, picks):
        frames = []
        for col, i in enumerate(indices):
            img = load(E1 / clips[key][i]['file'])
            if key in ('warning', 'active', 'recover'):
                x, y = WATCHER[key][i][1][5][0]
                light = col+1 if key == 'warning' else (8 if key == 'active' else max(0, 5-col*2))
                if light:
                    lamp(img, (x-3 + 6*(key == 'active'), y+1 - 2*(key == 'active')), light)
            if key == 'active':
                assert img.getbbox()[0] == 40
                assert img.transpose(Image.Transpose.FLIP_LEFT_RIGHT).getbbox()[2] == 88
            frames.append(img)
        yield row(key, frames, indices, sum(item['hold_ms'] for item in clips[key]))


def thrower():
    timings = defaultdict(list)
    for item in csv.DictReader((E2 / 'timing.csv').read_text('utf-8-sig').splitlines()):
        state = {'Warning': 'warning', 'Attacking': 'active', 'Recovering': 'recover'}.get(item['state'], item['state'])
        timings[state].append(item)
    stone = load(E2 / 'props/stone_00.png')
    picks = [[0, 0, 1, 2, 3, 4, 5, 6], list(range(8)), [0, 2, 4, 6, 8, 10, 12, 14],
             [0]*8, [0, 1, 1, 2, 2, 3, 3, 4], list(range(8))]
    for key, indices in zip(ROWS, picks):
        frames = []
        for col, i in enumerate(indices):
            entry = timings[key][i]
            img = load(E2 / entry['source_frame'])
            if key == 'warning':
                t = THROW[col]
                assert t == int(entry['start_ms'])
                assert bool(entry['thumb']) == (90 <= t < 450)
                elbow = LYNX['attack'][i][2]['elbow']
                if t < 675:
                    lamp(img, elbow, [1, 3, 5, 7, 8, 6, 2][col], cool=False)
                if entry['thumb']:
                    img.alpha_composite(stone, (int(entry['rock_x']) - 14, int(entry['rock_y']) - 14))
                    img.alpha_composite(load(E2 / entry['thumb']))
            frames.append(img)
        yield row(key, frames, indices, sum(int(item['hold_ms']) for item in timings[key]))


def forge(img, pose, phase, power, mode):
    """A run of inlaid glass flanking the lock doubles as the shield's tell."""
    x, y, angle = pose['guard']
    draw = ImageDraw.Draw(img)
    tile = gate.local(draw, x, y, angle)
    if phase == 2:
        # Fired ceramic keys open from underneath the main crack. The fissures
        # point back to the bell; the ochre middle is always the contact core.
        for track in [(1, -20, -7, -20, -13, -24, -18, -23),
                      (-7, 14, -1, 17, 5, 15, 11, 18), (-10, 21, -13, 22, -15, 20)]:
            tile('-k4', *track)
            tile('-e2', *track)
            tile('-L', *track[:6])
        # The heated gills remain visible above the gauntlets in the folded pose.
        shoulder = gate.local(draw, pose['x'] + pose['lean'] + 26, pose['y']-73, pose['roll'])
        for i in range(3):
            u = 9 + 3*i
            shoulder('-k3', u, -9+i, u+3, -4+i)
            if pose['eye']:
                shoulder('-e2', u, -9+i, u+3, -4+i)
                shoulder('-L', u, -9+i, u+2, -6+i)
    if not power:
        return
    # Hinged bar, three angular studs on either side. Red double bars for the
    # wall charge. Regular charge lights in cold, ascending chevrons.
    for side, base in [(-1, -18), (1, 12)]:
        for n, v in enumerate([13, -12, -20]):
            if n * 2 >= power:
                continue
            u = base - side * (1 if n == 0 else 0)
            coords = (u+2*side, v-3, u, v, u-5*side, v+2)
            if mode == 'gate_slam':
                coords = (u, v-3, u-4*side, v+1, u, v+3)
            elif mode == 'gate_wall_charge':
                coords = (u, v-3, u-3*side, v+2)
            tile('-o5', *coords)
            tile('-t3' if mode == 'gate_charge' else '-e3', *coords)
            tile('-v2' if mode == 'gate_charge' else '-L2', *coords)
            if power >= 6:
                tile('-W', *coords)
    if power > 4:
        tile('-L2', -11, 4, 3, 4)
        tile('-W2', -7, 3, -6, -4, -4, -6)


def boss_row(clip, segment, indices):
    phase, mode = int(clip[1]), clip[3:]
    keys = GUARD[clip][segment]
    frames = []
    for col, idx in enumerate(indices):
        pose = keys[idx][1]
        img, _ = gate.render(phase=phase, **pose)
        if phase == 2:
            # Oxidised green plates turn fire-scorched violet when the kiln
            # opens. The switch starts at the shield and propagates on phase.
            mapping = {ImageColor.getrgb(gate.colors[k]) + (255,): ImageColor.getrgb(value) + (255,)
                       for k, value in FIRED.items()}
            if mode == 'phase' and col < 4:
                mapping = {k: v for n, (k, v) in enumerate(mapping.items()) if n < col * 2}
            img.putdata([mapping.get(v, v) for v in img.get_flattened_data()])
        power = {'warning': [0, 1, 2, 3, 4, 5, 7, 8], 'active': [8]*8,
                 'recovery': [6, 4, 3, 1, 0, 0, 0, 0]}.get(segment, [0]*8)[col]
        forge(img, pose, phase, power, mode)
        frames.append(img)
    return row(clip + '/' + segment, frames, indices, sum(ms for ms, _ in keys))


def guardian(phase, skill):
    prefix = f'p{phase}_'
    yield boss_row(prefix+'idle', 'loop', [0, 0, 1, 2, 3, 3, 4, 5])
    yield boss_row(prefix+'move', 'loop', list(range(8)))
    slam = skill == 'gate_slam'
    yield boss_row(prefix+skill, 'warning', [0, 1, 2, 3, 3, 4, 5, 6])
    yield boss_row(prefix+skill, 'active', [0]*4 + [1]*4 if slam else [0, 1, 3, 4, 6, 7, 9, 10])
    yield boss_row(prefix+skill, 'recovery', [0, 1, 2, 2, 3, 4, 4, 5])
    yield boss_row(prefix+'break', 'stagger', [0, 1, 2, 3, 4, 5, 6, 7])


def extra():
    for clip, indices in zip(EXTRA, [[0, 1, 2, 3, 4, 5, 6, 7],
                                   [0, 2, 4, 5, 6, 7, 10, 12], [0, 2, 4, 5, 6, 7, 10, 12],
                                   [0, 1, 1, 2, 2, 3, 3, 3], [0, 1, 1, 2, 2, 3, 3, 3],
                                   [1, 3, 4, 5, 6, 7, 9, 10]]):
        yield boss_row(clip, 'flash' if clip.endswith('hurt') else 'stagger', indices)


def save(name, animations, attack=None):
    rows = list(animations)
    w, h = rows[0]['frames'][0].size
    assert len(rows) == 6
    if attack:
        assert tuple(r['duration'] for r in rows[2:5]) == MOVES[attack]
    atlas = Image.new('RGBA', (8*w, 6*h))
    for r, item in enumerate(rows):
        assert len(item['frames']) == 8
        for c, img in enumerate(item['frames']):
            assert img.size == (w, h)
            atlas.paste(img, (c*w, r*h))
    path = OUTPUT / (name+'.png')
    atlas.save(path)
    check = load(path)
    assert check.size == (w*8, h*6) and {v for _, v in check.getchannel('A').getcolors()} == {0, 255}
    unique = set()
    for r, item in enumerate(rows):
        for c, img in enumerate(item['frames']):
            test = check.crop((c*w, r*h, (c+1)*w, (r+1)*h))
            assert test.tobytes() == img.tobytes()
            left, top, right, bottom = test.getbbox()
            assert min(left, top, w-right, h-bottom) > 0, (name, r, c, test.getbbox())
            unique.add(hashlib.sha256(test.tobytes()).hexdigest())
    SHEETS[name] = rows
    REPORT[name] = dict(frame=[w, h], foot=[w//2, h-12], unique=len(unique),
                        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                        rows=[{k: v for k, v in item.items() if k != 'frames'} for item in rows])
    print(name, check.size, len(unique), 'unique frames')


def preview():
    # Native-size comparison. Foot position is fixed even on the dash attacks.
    names = ['watcher_guard', 'stone_thrower', 'gatekeeper', 'gatekeeper_slam', 'gatekeeper_p2_wall']
    titles = ['01   RIDGE SCOUT', '02   QUARRY LYNX', '03   BELL  /  BRACE',
              '04   BELL  /  SLAM', '05   CINDER  /  RAM']
    widths = [160, 160, 256, 256, 256]
    font = ImageFont.load_default(size=14)
    base = Image.new('RGB', (sum(widths), 250), '#e9dabe')
    d = ImageDraw.Draw(base)
    for i, title in enumerate(titles):
        x, width = sum(widths[:i]), widths[i]
        if i % 2 == 0:
            d.rectangle((x, 0, x+width-1, 249), '#e1cdac')
        d.rectangle((x, 0, x+width-1, 29), ['#252939', '#333748'][i % 2])
        d.text((x+width//2, 15), title, '#ffe6a4', font, anchor='mm')
        radius = 31 if i < 2 else 64
        d.ellipse((x+width//2-radius, 229, x+width//2+radius, 241), '#b3a187')

    def panel(pairs):
        stage = base.copy()
        for i, (r, c) in enumerate(pairs):
            img = SHEETS[names[i]][r]['frames'][c]
            stage.paste(img, (sum(widths[:i])+(widths[i]-img.width)//2, 247-img.height), img)
        return stage

    still = Image.new('RGB', (base.width, 250*4))
    for i, (r, col) in enumerate([(0, 0), (2, 3), (3, 0), (5, 2)]):
        still.paste(panel([(r, col)]*5), (0, i*250))
    still.save(HERE / 'lineup.png')

    def at(name, elapsed):
        for r in [0, 2, 3, 4, 0, 5]:
            duration = SHEETS[name][r]['duration']
            if elapsed < duration:
                if name == 'stone_thrower' and r == 2:
                    return r, max(idx for idx, start in enumerate(THROW) if start <= elapsed)
                return r, elapsed*8//duration
            elapsed -= duration
        return 0, 0

    samples = [panel([at(name, t) for name in names]) for t in range(0, 5600, 40)]
    samples[0].save(HERE / 'moves.webp', save_all=True, append_images=samples[1:], duration=40,
                    lossless=True, method=2, loop=0)
    with Image.open(HERE / 'moves.webp') as gif:
        assert gif.is_animated
        gif.seek(gif.n_frames-1)
        gif.load()


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    save('watcher_guard', watcher(), 'watcher_charge')
    save('stone_thrower', thrower(), 'thrower_stone')
    for suffix, phase, attack in [('', 1, 'gate_charge'), ('_p2', 2, 'gate_charge'),
                                  ('_slam', 1, 'gate_slam'), ('_p2_slam', 2, 'gate_slam'),
                                  ('_p2_wall', 2, 'gate_wall_charge')]:
        save('gatekeeper'+suffix, guardian(phase, attack), attack)
    save('gatekeeper_extra', extra())
    data = dict(ppu=32, facing=-1, columns=8, throwWarningMs=THROW, sheets=REPORT)
    (HERE / 'atlas.json').write_text(json.dumps(data, indent=2)+'\n', 'utf8')
    preview()


if __name__ == '__main__':
    main()
