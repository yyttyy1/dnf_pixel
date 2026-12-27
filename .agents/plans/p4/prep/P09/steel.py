"""B1 cel blade profiles. Draw in the projected blade plane, at pixel centres."""
from math import hypot, floor
from source import NEXT, blank, idle_transform, idle_point, load, module, J53

REF = module('p09profiles', NEXT/'J47/blades.py')
INK = REF.INK


def row(name, u, length, edge):
    # The spine and the cutting edge follow different curves. J47's narrow
    # edge-on highlight is used while thrusting; the wide faces turn out in S/D.
    t = u/length
    rest = length - u
    if name == 'worn_sword':
        notch = .29 < t < .35 or .6 < t < .65
        mid = 0
        keys = 'kWmrk' if edge else ('kWmrsfk' if t < .53 else 'kmWrnfk')
        if notch:
            keys = keys[:-2]+'k'
        if rest < 8:
            keys = 'kWmk' if rest > 4 else 'kWk'
    elif name == 'watchman_blade':
        # The belly widens before turning up for the last third of the edge.
        mid = min(length/42, 1) * (6*t*(1-t)-4*t**4)
        keys = 'kWmtfk' if edge else 'kWmtrnfk'
        if .33 < t < .71 and not edge:
            keys = 'kmWmtlsfk'
        if rest < 9:
            keys = 'kWmtk' if rest > 4 else 'kWtk'
    elif name == 'tempered_blade':
        mid = min(length/50, 1) * 8*t*(1-t)
        keys = 'kmWk' if edge else ('kWmrtk' if t < .4 else 'kmWrak')
        if rest < 7:
            keys = 'kWk'
    else:
        mid = 0
        keys = 'kWmrsbgk' if edge else 'kWmrsfnbgk'
        if .17 < t < .27 and not edge:
            keys = 'kmWrsfngyk'
        if rest < 10:
            # The angled crosscut finishes on the heavy gold spine.
            width = max(3, round(2 + rest*(len(keys)-2)/10))
            mid = (len(keys)-width)*.4
            keys = 'k' + keys[-width+1:]
    if rest < 2:
        keys = 'k' if rest < .7 else 'kWk'
    return mid, keys


def blade(name, clip, t, pose):
    if clip == 'idle':
        f, = [f for f in J53['frames'] if f['ms'] == t]
        art = f['weapons'][name]
        return idle_transform(load(NEXT/'J53'/art['image'])), idle_point(art['tip']), idle_point(art['pommel'])
    gx, gy = pose['guard']
    tx, ty = pose['tip']
    px, py = pose['pommel']
    projected = hypot(tx-gx, ty-gy)
    ux, uy = (tx-gx)/projected, (ty-gy)/projected
    vx, vy = (-uy, ux) if clip != 'run' else (uy, -ux)
    ratio, grip, guard, tail = REF.PROFILES[name]
    length = projected*ratio
    if uy > 0:
        length = min(length, (max(181, ty)-gy)/uy)
    out = blank()
    pixels = out.load()
    edge = clip == 'A'
    tip = None
    furthest = -1
    # Inverse-map each pixel once, including the crossguard, tassels and wrap.
    # This keeps tight diagonals continuous without rotating a scaled bitmap.
    cap_x, cap_y = gx+length*ux, gy+length*uy
    hx, hy = gx-px, gy-py
    handle = hypot(hx, hy)
    hx, hy = hx/handle, hy/handle
    for y in range(int(min(py, gy, cap_y))-12, int(max(py, gy, cap_y))+13):
        for x in range(int(min(px, gx, cap_x))-12, int(max(px, gx, cap_x))+13):
            u, v = (x-gx)*ux + (y-gy)*uy, (x-gx)*vx + (y-gy)*vy
            if abs(v) > 10:
                continue
            h, r = (x-px)*hx + (y-py)*hy, (y-py)*hx - (x-px)*hy
            key = None
            if -.5 <= h <= handle+.5 and -2.5 <= r < 2.5:
                j = round(h)
                key = ('k'+grip[j%6]+grip[(j+1)%6]+'nk')[floor(r+2.5)]
            if -.5 <= u <= length+.45:
                shift, colors = row(name, max(0, u), length, edge)
                i = floor(v-shift+len(colors)*.5)
                if 0 <= i < len(colors):
                    key = colors[i]
                    if u > furthest:
                        tip, furthest = [x, y], u
            if key:
                pixels[x, y] = INK[key]

    def stamp(origin, pattern):
        x0, y0 = origin
        left, top, art = pattern
        rows = art.strip().splitlines()
        for y in range(y0-12, y0+13):
            for x in range(x0-12, x0+13):
                u = round((x-x0)*ux+(y-y0)*uy)-left
                v = round((x-x0)*vx+(y-y0)*vy)-top
                if 0 <= v < len(rows) and 0 <= u < len(rows[v]) and rows[v][u] != '.':
                    pixels[x, y] = INK[rows[v][u]]

    if handle >= 8:
        stamp((px, py), tail)
    stamp((gx, gy), guard)
    assert tip and furthest >= length-1.5, (name, clip, t, furthest, length)
    return out, tip, [px, py]
