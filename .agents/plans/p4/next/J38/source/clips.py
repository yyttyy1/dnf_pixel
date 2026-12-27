"""(pose, ground travel since previous pose), including both transition endpoints."""
from poses import FACES, TRAVEL, companion, neutral, pose, rabbit


def flight(data, point, phase):
    layers, j, extra = data
    return (layers[:-2]+rabbit(point,1 if point[0]<128 else -1,phase),
            dict(j,spirit=point),extra)


# Fly around, never through, the face. This curve does not move the body or
# delay locomotion. It ends in a free idle hold when stopping towards the right.
ARC = [(167,145),(173,118),(166,91),(149,76),(128,71),
       (106,76),(91,91),(83,116),(85,141)]


def bridge(side):
    return 4 if side == 1 else 0


def start_stop(side):
    t = bridge(side)
    home = neutral()
    a = pose('walk',side,t,.34)
    b = pose('walk',side,t,.67)
    contact = pose('walk',side,t)
    if side == -1:
        start = [(m,0) for m in (home,a,b,contact)]
        return start, start[::-1]
    start = [(home,0),(flight(a,ARC[1],1),0),(flight(b,ARC[2],2),0)]
    for n in range(6):
        i = (t+n)%8
        data = pose('walk',side,i)
        if n < 5:
            data = flight(data,ARC[n+3],n+3)
        start.append((data,TRAVEL['walk'][i-1] if n else 0))
    stop = [(contact,0),(flight(b,ARC[-2],7),0),(flight(a,ARC[-3],6),0)]
    stop.extend((flight(home,ARC[n],n),0) for n in range(5,0,-1))
    stop.append((home,0))
    return start, stop


def change(side, faster):
    # Each clip starts at double support (walk) or a landing (run). During
    # stance use the distance between the actual soles, including rounding.
    t = bridge(side) + (0 if faster else 4)
    clip = []
    for n in range(5):
        weight = n/4 if faster else 1-n/4
        k = ('near' if t%8==0 else 'far')+'Sole'
        data = pose('run' if weight>=.5 else 'walk',side,t+n,run_weight=weight)
        dx = 0 if n==0 else (clip[-1][0][1][k][0]-data[1][k][0] if n<3 else side*round(3.5+2.5*weight))
        clip.append((data,dx))
    return clip


def turn():
    # The far boot is the pivot in both orientations. The same keys read in
    # reverse for left -> right; never flip the world or move the root.
    keys = [pose('walk',1,4), pose('walk',1,4,.67), pose('walk',1,4,.34),
            neutral(), pose('walk',-1,0,.28), pose('walk',-1,0,.48),
            pose('walk',-1,0,.67), pose('walk',-1,0,.82), pose('walk',-1,0)]
    return [(m if n in (0,8) else flight(m, ARC[8-n],8-n),0) for n,m in enumerate(keys)]


def sequences():
    result = {}
    for action in ('walk','run'):
        for side,label in FACES.items():
            result[action+'-'+label] = [(pose(action,side,i),side*TRAVEL[action][i-1]) for i in range(8)]
    for side,label in FACES.items():
        result['start-'+label],result['stop-'+label] = start_stop(side)
        result['accelerate-'+label] = change(side,True)
        result['brake-'+label] = change(side,False)
    result['turn-right-to-left'] = turn()
    result['turn-left-to-right'] = result['turn-right-to-left'][::-1]
    return result
