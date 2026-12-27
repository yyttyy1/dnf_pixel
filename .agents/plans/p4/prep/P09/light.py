"""Rebind original F1 to equipped tips. Draw no sword or edge light on an empty grip."""
import io
import json
import subprocess
from PIL import Image, ImageDraw, ImageChops as C
from source import F1, SIZE, TIMING, alpha, blank


def center(point):
    return [p+.5 for p in point]


def paths(frames, visual):
    result = {}
    for clip in 'ASD':
        poses = []
        for f in frames:
            if f['clip'] != clip:
                continue
            sword = f['weapons'][visual]
            poses.append(dict(ms=f['ms'], tip=center(sword['tip']), guard=center(sword['guard'])))
        result[clip] = dict(poses=poses)
    # Preserve H9's measured 1 ms trajectory between exposures. Interpolate
    # only the *difference* between the skin tip and the reference tip.
    track = TIMING['S']['sweep']
    sweep = result['S']['sweep'] = {}
    poses = result['S']['poses']
    for a, b in zip(poses, poses[1:]):
        x, y = a['ms'], b['ms']
        if x < 280 or y > 420:
            continue
        for t in range(x, y+1):
            f = (t-x)/(y-x)
            sweep[t] = [track[str(t)][i] + (a['tip'][i]-track[str(x)][i])*(1-f)
                        + (b['tip'][i]-track[str(y)][i])*f for i in (0, 1)]
    return result


def empty_guard(frame):
    # Bare-handed D keeps the perfect/normal windows readable. A crescent and
    # a lozenge sit above the knuckles; no diagonal stroke connects to the hand.
    back, front = blank(), blank()
    t = frame['ms']
    if frame['clip'] == 'D' and t < 310:
        x, y = frame['gripMain']
        x, y = x+8, y-11
        k = 1 if t < 150 else .7
        r = int(11+min(1, t/80)*(9 if t < 150 else 6))
        for layer, radius, color, width in [(back, r+1, (50,124,174,84), 4),
                                            (back, r+3, (77,187,227,140), 1),
                                            (front, r, (143,235,255,235), 1)]:
            around = x-radius, y-radius, x+radius, y+radius
            ImageDraw.Draw(layer).arc(around, 282, 73, color[:3]+(round(k*color[3]),), width)
        px = x+r
        ImageDraw.Draw(front).polygon([(px-3,y),(px,y-4),(px+3,y),(px,y+4)],
                                     (57,130,181,207), (215,248,255,round(255*k)))
    return back, front


def attach(frames, protect, store):
    for visual in frames[0]['weapons']:
        if visual != 'none':
            data = json.dumps(paths(frames, visual)).encode()
            raw = io.BytesIO(subprocess.run(['node', F1.parent/'source/light.mjs'],
                             input=data, capture_output=True, check=True).stdout)
        for frame in frames:
            if frame['clip'] not in 'ASD':
                continue
            if visual == 'none':
                back, front = empty_guard(frame)
            else:
                back, front = (Image.frombytes('RGBA', SIZE, raw.read(256*192*4)) for _ in range(2))
                # Include *all* formerly hidden clothes, cheek and hair, even
                # when the equipped blade is shorter or narrower than H9's.
                blocked = protect[frame['id']].copy()
                draw = ImageDraw.Draw(blocked)
                for x, y in map(center, (frame['gripMain'], frame['gripOff'])):
                    draw.ellipse((x-8,y-8,x+8,y+8), fill=255)
                front.putalpha(C.subtract(alpha(front), blocked))
            frame['weapons'][visual]['fx'] = {z: store(im, f"fx/{frame['id']}/{visual}-{z}.png")
                                               for z, im in [('back', back), ('front', front)]}
        if visual != 'none':
            assert not raw.read()
