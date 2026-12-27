"""A second guard costume for J39's relief builder. Coordinates are native pixel indices."""
from pathlib import Path

AG = next(p for p in Path(__file__).resolve().parents if p.name == '.agents')
OUT = AG / 'plans/p4/prep/P62'
TMP = AG / 'tmp/p4-prep-p62'
REF = TMP / 'npc'
COUNT, TICK = 24, 120
CAST = {'06A': ('guard', '青棠', 756, 676, '提盾行礼', [0, 5, 8, 13, 17, 20])}


def plume(x, y):
    # Hard colour boundary of the red horsehair at the gold socket in layer 2.
    return y <= 18 and x < (28 if y <= 6 else 27 if y == 7 else 25 if y == 8
                             else 23 if y == 9 else 22 if y < 12 else 18 if y < 17 else 16)


SLOTS = {'06A': [
    ('shield', 0, 'shield', 22, 38), ('sword', 1, 'wrist', 48, 44),
    ('plume', 2, 'crest', 24, 9, plume),
    ('helm', 2, 'head', 32, 32, lambda x, y: not plume(x, y)),
    ('face', 3, 'head', 32, 32), ('cuirass', 4, 'torso', 32, 45),
    ('boot.L', 5, 'foot.L', 24, 56, lambda x, y: x < 32),
    ('boot.R', 5, 'foot.R', 39, 55, lambda x, y: x >= 32),
    ('cape', 6, 'mantle', 23, 35)]}
SOCKETS = {'06A': {
    'grip': ('sword', 48, 44), 'support': ('shield', 19, 42),
    'tip': ('sword', 54, 13), 'guard': ('sword', 50, 39),
    'wrist': ('cuirass', 46, 44), 'shoulder': ('shield', 24, 37),
    'bell': ('shield', 16, 44), 'plume': ('plume', 7, 15)}}


def pose(tag, f):
    # Head checks the road first. The shield rises into the check, then the sword
    # follows as the guard turns towards the arriving cart. The feet never key.
    assert tag == '06A' and 0 <= f <= COUNT

    def key(*knots):
        points = [(0, 0), *knots, (24, 0)]
        for (i, a), (j, b) in zip(points, points[1:]):
            if i <= f <= j:
                return a + (b - a) * (f - i) / (j - i)

    def p(x, y, roll=0):
        return round(x), round(y), round(roll, 2), 0, 0

    glance = key((1, 0), (4, -1), (7, -1), (10, 0), (12, 1), (16, 1), (19, 0))
    torso = key((2, 0), (5, 1), (7, 1), (9, 0), (12, -1), (15, -1), (19, 0))
    shield = key((2, 0), (5, -2), (8, -2), (12, -1), (14, -1), (17, 0), (19, 1), (21, 0))
    sword = key((3, 0), (6, 1), (8, 1), (10, 0), (13, -3), (15, -3), (18, 0), (20, 1), (22, 0))
    tilt = key((3, 0), (7, 3), (9, 3), (13, 0), (15, 0), (19, 2), (22, 0))
    reach = key((10, 0), (12, 1), (17, 1), (19, 0))
    flutter = key((3, 0), (6, 4), (9, 0), (13, -4), (16, -3), (19, 3), (22, 0))
    return dict(head=p(glance, torso), crest=p(glance, torso, flutter),
                torso=p(0, torso), shield=p(-shield * .5, shield),
                wrist=p(reach, sword, tilt), mantle=p(0, min(0, shield), -flutter * .55))
