"""Project the native J47 facet rows in guard space. The grip does not follow blade length."""
from math import hypot
from source import blades, empty, J47_X, NEXT, load


def project(visual, row):
    src = row['source']
    if src.get('source','').startswith('H7/'):
        w = J47_X[int(src['source'][3:])]['weapons'][visual]
        return load(NEXT/'J47'/w['image']), w['tip']
    gx, gy = row['guard']
    px, py = row['pommel']
    tx, ty = row['tip']
    length = hypot(tx-gx, ty-gy)
    hilt = hypot(gx-px, gy-py)
    # Align the grip with the actual pommel and the edge with the measured tip.
    # The two projections differ by a pixel on short, foreshortened poses.
    ux, uy = (tx-gx)/length, (ty-gy)/length
    hx, hy = (gx-px)/hilt, (gy-py)/hilt
    ox, oy = 64, 96
    axis = dict(Guard=[ox,oy], Pommel=[ox-round(hilt),oy], Tip=[ox+round(length),oy])
    source, end = blades.strike(visual, axis, -1)
    ink = source.load()
    blade = end[0]-ox
    reach = min(blade, (179-gy)/uy) if uy > 0 else blade
    tip = [round(gx+reach*ux),round(gy+reach*uy)]
    out = empty()
    dest = out.load()
    # Turn the top bevel with the blade; read each stepped row at native scale.
    sense = -1 if ux < 0 else 1
    for y in range(min(gy,py,tip[1])-12, max(gy,py,tip[1])+13):
        for x in range(min(gx,px,tip[0])-12, max(gx,px,tip[0])+13):
            dx,dy = x-gx,y-gy
            u = dx*ux + dy*uy
            if u < -2:
                u,v = dx*hx+dy*hy, dy*hx-dx*hy
            else:
                v = dy*ux-dx*uy
            if abs(v) > 9 or u < -hilt-12 or u > reach+.5: continue
            if u > 5: u = 5+(u-5)*(blade-5)/(reach-5)
            color = ink[ox+round(u),oy+round(v*sense)]
            if color[3] and y<180:
                assert 0 < x < 255 and 0 < y < 192, (row['key'],x,y)
                dest[x,y] = color
    dest[tuple(tip)] = blades.INK['k']
    for p in (row['gripMain'], row['gripOff'], row['pommel'], row['guard']):
        assert p is None or dest[tuple(p)][3] == 255, (row['id'], visual, p)
    return out, tip
