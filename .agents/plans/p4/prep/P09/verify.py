"""Read back all output assets, the hero atlas clock, and the original source cels."""
from collections import Counter
from hashlib import sha256
import json
import subprocess
from PIL import ImageOps, ImageChops as C
from preview import DATA, SKIN, LOOK, EQUIP, png, tint
from source import (HERE, SIZE, ANCHORS, HERO, GROUP, CLIPS, TIMING, J53, NEXT, actor,
                    alpha, blank, delta, idle_point, idle_transform, load, poses, read, stack)
from skin import decode, J55, PALETTE


def connected(im, guard):
    x0, y0, x1, y1 = im.getbbox()
    a = alpha(im).load()
    left = {(x,y) for x in range(x0,x1) for y in range(y0,y1) if a[x,y]}
    queue = [tuple(guard)]
    while queue:
        x, y = queue.pop()
        if (x,y) in left:
            left.remove((x,y))
            queue.extend((x+i,y+j) for i in (-1,0,1) for j in (-1,0,1))
    return not left


def assert_palette(f, expr, path, label):
    im = png(path)
    runs = SKIN['masks']['swordsman']['P09/'+path]
    assert len(runs)%2 == 0
    mask = decode(runs)
    assert not C.subtract(mask, alpha(im)).getbbox()
    if expr is not None:
        assert not C.multiply(mask, expr).getbbox()
        if im.getbbox():
            x0, y0, x1, y1 = im.getbbox()
            data, marks, exclude = im.load(), mask.load(), expr.load()
            for y in range(y0, y1):
                for x in range(x0, x1):
                    rgb = data[x,y][:3]
                    assert bool(marks[x,y]) == (rgb in PALETTE and not exclude[x,y]), (path, x,y)
    else:
        j53 = next(entry for entry in J53['frames'] if entry['ms'] == f['ms'])
        other = j53[label] if '-' not in label else j53['sleeves'][label.split('-')[0]][label.split('-')[1]]
        src = decode(J55['masks']['swordsman']['J53/'+other])
        assert mask.tobytes() == idle_transform(src).tobytes()
    if label in ('hands','body'):
        assert runs, (path, label)
    for tone in LOOK:
        dyed = tint(path, tone)
        assert not C.subtract(delta(dyed, im), mask).getbbox(), (path, tone)
        assert alpha(dyed).tobytes() == alpha(im).tobytes()
        if tone != 'original' and runs:
            assert dyed.tobytes() != im.tobytes(), (path, tone)
    return sum(runs[1::2])


def timing(frames):
    assert DATA['ground'] == [128,180] and DATA['pivot'] == [128,192] and DATA['ppu'] == 32
    assert (DATA['width'], DATA['height']) == SIZE
    assert [(f['clip'],f['ms']) for f in frames] == [(r['clip'],r['ms'])
            for r in read(HERO/'poses.json')['frames'] if r['clip'] in CLIPS]
    assert Counter(f['clip'] for f in frames) == CLIPS
    assert [f['key'] for f in frames] == list(ANCHORS)
    assert len({f['id'] for f in frames}) == len(frames)
    clock = Counter()
    for f in frames:
        clip, ms = f['clip'], f['ms']
        assert ms == clock[clip] and f['holdMs'] == f['durationMs'] > 0
        clock[clip] += f['holdMs']
        if clip in TIMING:
            p, = [r for r in TIMING[clip]['poses'] if r['ms'] == ms]
            assert p['available'] and p['hold'] == f['holdMs']
            assert p['measured']['Grip_Main'] == f['gripMain'] and p['measured']['Grip_Off'] == f['gripOff']
    assert clock == dict(idle=1680, walk=1200, run=420, jump=700, hurt=360, A=380, S=600, D=410)
    assert [(f['clip'], f['ms'], f['hitstopMs']) for f in frames if f['hitstopMs']] == [('A',128.5,55),('S',343,90)]
    return clock


def verify():
    report = json.loads(subprocess.check_output(['node', HERE/'check.mjs']))
    frames = DATA['frames']
    report.update(clips=CLIPS, durationMs=timing(frames))
    used, masks = set(), set()
    counts, details = Counter(), []
    digest = sha256()

    def image(path):
        im = png(path)
        if path not in used:
            used.add(path)
            assert (HERE/path).resolve().is_relative_to(HERE)
            assert im.mode == 'RGBA' and im.size == SIZE
            if path.startswith('parts/'):
                assert sum(alpha(im).histogram()[1:255]) == 0
            if im.getbbox():
                x,y,r,b = im.getbbox()
                assert x>0 and y>0 and r<SIZE[0] and b<SIZE[1], path
            else:
                assert path == 'parts/none.png' and im.tobytes() == blank().tobytes()
        return im

    for f, (clip, t, hold, points, move) in zip(frames, poses(), strict=True):
        assert f['clip'] == clip and f['ms'] == t and f['holdMs'] == hold
        assert not f['weaponBehind'] and set(f['sleeves']) == {'base','sleeve'}
        assert set(f['weapons']) == set(EQUIP) and len(EQUIP) == 5
        key, code = f['key'], f['id']
        ref = ANCHORS[key]
        assert all(f[k] == ref[k] for k in ('foot', 'gripMain', 'gripOff'))
        assert bool(f['gripOff']) == (clip in 'ASD')
        assert all(xy == (idle_point(points[n]) if clip == 'idle' else points[n]) for n,xy in f['feet'].items())
        assert {'ball.R','ball.L'} <= set(f['feet'])
        # Replay the original draw order including its old sword (checked
        # inside actor), then compare *both* undressed bodies without it.
        base, looks, palm, expr = actor(clip, t, move)
        layers = {'body': f['body'], 'hands': f['hands']}
        for style, pair in f['sleeves'].items():
            layers.update({style+'-'+k:v for k,v in pair.items()})
        for label, path in layers.items():
            masks.add('P09/'+path)
            image(path)
            counts['maskedPixelsAcrossFrameLayers'] += assert_palette(f, expr, path, label)
        body, fingers = image(f['body']), image(f['hands'])
        grips = [pt for pt in (f['gripMain'], f['gripOff']) if pt is not None]
        assert all(fingers.getpixel(pt)[3] for pt in grips), code
        counts['handAnchors'] += len(grips)
        views = {}
        for style, pair in f['sleeves'].items():
            back, front = image(pair['back']), image(pair['front'])
            bare = stack(body, back, front, fingers)
            assert bare.tobytes() == stack(base, *looks[style].values(), palm).tobytes(), (code, style, 'bare')
            counts['unarmedBodies'] += 1
            visible = {}
            for name, w in f['weapons'].items():
                sword = image(w['image'])
                if name == 'none':
                    assert not sword.getbbox() and all(w[k] is None for k in ('guard','pommel','tip'))
                elif style == 'base':
                    assert w['guard'] == ref['guard'] and connected(sword, w['guard']), (code, name)
                    counts['connectedSwords'] += 1
                    mirror = ImageOps.mirror(sword)
                    for xy in [*grips,w['guard'],w['pommel'],w['tip']]:
                        x,y = xy
                        assert sword.getpixel(xy)[3] and mirror.getpixel((255-x,y)) == sword.getpixel(xy)
                        counts['axisPoints'] += 1
                behind, ahead = (image(w['fx'][z]) for z in ('back', 'front'))
                active = ((clip == 'D' and t < 310) or (name != 'none' and
                          ((clip == 'A' and 86 < t < 216) or (clip == 'S' and 215 < t < 420))))
                assert bool(behind.getbbox() or ahead.getbbox()) == active, (code,name)
                assert not C.multiply(alpha(ahead), alpha(bare)).getbbox(), (code,name,'front light')
                raw = stack(body, back, sword, front, fingers)
                difference = delta(raw, bare)
                assert not C.subtract(difference, alpha(sword)).getbbox()
                assert not C.multiply(difference, alpha(fingers)).getbbox()
                assert bool(difference.getbbox()) == (name != 'none')
                visible[name] = sha256(raw.tobytes()).hexdigest()
                planes = [behind, body, back, sword, front, fingers, ahead]
                right = stack(*planes)
                left = stack(*(ImageOps.mirror(im) for im in planes))
                assert left.tobytes() == ImageOps.mirror(right).tobytes(), (code,style,name,'mirror')
                digest.update(right.tobytes()); digest.update(left.tobytes())
                counts['mirrorPairs'] += 1
                if active:
                    counts['activeFxPairs'] += 1
            assert len(set(visible.values())) == 5, (code, style)
            views[style] = visible
        assert all(views['base'][k] != views['sleeve'][k] for k in EQUIP), code
        details.append(dict(key=key, handPixels=alpha(fingers).histogram()[255],
                            gripCount=len(grips), distinctLooks=len(set().union(*(v.values() for v in views.values())))))
    assert set(SKIN['masks']['swordsman']) == masks
    assert used == {p.relative_to(HERE).as_posix() for folder in ('parts','fx') for p in (HERE/folder).rglob('*.png')}
    assert all(row['distinctLooks'] == 10 for row in details)
    report.update(counts, png=len(used), fxPng=sum(path.startswith('fx/') for path in used),
                  sourceReplays=len(frames)-CLIPS['idle'], idleJ53=CLIPS['idle'], maskPaths=len(masks),
                  combinations=2*counts['mirrorPairs'], rgbaSha256=digest.hexdigest())
    print(report)
    report['frames'] = details
    (HERE/'verification.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8', newline='\n')


if __name__ == '__main__':
    verify()
