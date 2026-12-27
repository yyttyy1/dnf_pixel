"""Town swords, drawn in guard space. J47 owns the cord/guard/pommel designs."""
from math import hypot

from PIL import Image, ImageDraw

from source import SIZE
from blades import INK, PROFILES


def blade(which, u, v, length):
    """u: distance along steel, v: signed across it. A one-pixel ink boundary."""
    phase, end = u / length, length - u
    if which == 'worn_sword':
        # Compact diamond and two nicks on the trailing edge.
        width = min(3.35, 0.85 + end * .36)
        if v > 0 and (8 < u < 10 or 14 < u < 15.7):
            width -= 1.25
        ink = 'W' if v < -1 else 'm' if v < .35 else 'r' if v < 1.5 else 's'
        if 4 < u < 8 and -.8 < v < .6:
            ink = 'g'
    elif which == 'watchman_blade':
        # A willow-leaf belly with a turquoise back, narrowing at the root.
        curve = 4 * phase * (1 - phase)
        v -= 3 * curve * phase
        width = min(2.8 + 1.7 * curve, .85 + end * .36)
        ink = 'W' if v < -1.3 else 'm' if v < -.45 else 't' if v < 1.2 else 'f'
        if .2 < phase < .6 and -.45 <= v < .5:
            ink = 'l'
    elif which == 'tempered_blade':
        # A long slender edge with a blue fuller and a bright band near the point.
        width = min(3.15, .8 + end * .42)
        ink = 'W' if v < -.8 else 'm' if v < .05 else 'a' if v < 1.15 else 'f'
        if .61 < phase - .027 * v < .72 and v < .2:
            ink = 'W'
        if u < 11 and -.6 < v < 1:
            ink = 't'
    else:
        # Gatebreaker: square shoulder, stepped cut in the spine, gilt inlay.
        width = min(5.5 if phase < .26 or phase > .68 else 4.9, .85 + end * .62)
        if v > 0 and 7 < end < 10:
            width -= 2.4
        ink = 'W' if v < -2.5 else 'm' if v < -1.2 else 'r' if v < -.3 else 's'
        if v > 1.25:
            ink = 'g' if v > 2.4 else 'b'
        if u < 11 and abs(v) < 1.1:
            ink = 'y' if 6 <= u <= 8 else 'b'
    if abs(v) <= width:
        return 'k' if abs(v) >= width - 1.05 or end < 1 else ink


def ornament(chart, u, v):
    x0, y0, rows = chart
    y, x = round(v) - y0, round(u) - x0
    if 0 <= y < len(rows) and 0 <= x < len(rows[y]) and rows[y][x] != '.':
        return rows[y][x]


def draw(which, a):
    factor, cord, guard, pommel = PROFILES[which]
    guard, pommel = [(u, v, block.strip().splitlines()) for u, v, block in (guard, pommel)]
    gx, gy = a['Guard']
    px, py = a['Pommel']
    dx, dy = [x - g for x, g in zip(a['Tip'], a['Guard'])]
    span = hypot(dx, dy)
    # Foreshorten the whole family equally near the ground. No clipping, no knee warp.
    project = min(1., (177 - gy) / (1.12 * max(1, dy)))
    length = span * factor * project
    c, s = dx / span, dy / span
    tx, ty = round(gx + length * c), round(gy + length * s)
    im = Image.new('RGBA', SIZE)
    pixels = im.load()
    # Draw handle through the exact rounded grip instead of extrapolating a flat angle.
    line = [tuple(a[k]) for k in ('Pommel', 'Grip_Main', 'Guard')]
    pen = ImageDraw.Draw(im)
    pen.line(line, INK['k'], 5)
    pen.line(line, INK['n'], 3)
    for y in range(min(py, gy, ty) - 11, max(py, gy, ty) + 12):
        for x in range(min(px, gx, tx) - 11, max(px, gx, tx) + 12):
            u, v = (x-gx)*c + (y-gy)*s, (y-gy)*c - (x-gx)*s
            if abs(v) > 9:
                continue
            ink = None
            if -20 <= u < 0 and abs(v) < 1.35 and pixels[x, y][3]:
                ink = cord[round(u + .6*v) % len(cord)]
            if 0 <= u <= length:
                # Light always catches the upper edge in both running and walking poses.
                ink = blade(which, u, v if c >= 0 else -v, length)
            if u < -9:
                ink = ornament(pommel, (x-px)*c + (y-py)*s, (y-py)*c - (x-px)*s) or ink
            if -4 < u < 10:
                ink = ornament(guard, u, v) or ink
            if ink:
                pixels[x, y] = INK[ink]
    pixels[tx, ty] = INK['k']
    # A rotated ornament can leave a diagonal-only dark speck next to the cord.
    # Keep the four-connected component carrying all anchors and the full edge.
    connected = im.getchannel('A')
    ImageDraw.floodfill(connected, line[1], 127)
    assert connected.histogram()[255] <= 2
    im.paste((0, 0, 0, 0), (0, 0, *SIZE), connected.point(lambda n: 255 if n == 255 else 0))
    return im, [tx, ty]
