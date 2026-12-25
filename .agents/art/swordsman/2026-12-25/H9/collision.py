"""Actual evaluated mesh contacts; shared by initial fitting and baked re-read."""
import bpy
from mathutils.bvhtree import BVHTree

def inspect(view):
    graph=bpy.context.evaluated_depsgraph_get()
    pts={}
    for n,o in view['objects'].items():
        ev=o.evaluated_get(graph)
        pts[n]=[ev.matrix_world@v.co for v in ev.data.vertices]
    boxes={n:tuple((min(vals),max(vals)) for vals in zip(*ps)) for n,ps in pts.items()}
    def overlap(a,b):return all(lo<=y and hi>=x for (lo,hi),(x,y) in zip(boxes[a],boxes[b]))
    cache={};contacts=set();issues=[]
    def bvh(n):
        if n not in cache:cache[n]=BVHTree.FromPolygons(pts[n],view['faces'][n])
        return cache[n]
    groups={n:o['driver'] for n,o in view['objects'].items()}
    arms=('Hand.','Forearm.','UpperArm.')
    legs=('Thigh.','Shin.','Foot.','Toe.')
    names=list(groups)
    for i,n in enumerate(names):
        for m in names[i+1:]:
            a,b=groups[n],groups[m]
            if a==b:continue
            opposing=a.startswith(legs) and b.startswith(legs) and a[-1]!=b[-1]
            if not (opposing or 'Sword_CTRL' in (a,b) or a.startswith(arms) or b.startswith(arms)):continue
            if 'Sword_CTRL' not in (a,b):
                if 'UpperArm' in (a[:-2],b[:-2]) and any(k in ('Chest','Neck','Spine') for k in (a,b)):continue
                if a.startswith(arms) and b.startswith(arms) and a[-1]==b[-1] and 'Forearm' in (a[:-2],b[:-2]):continue
            if not overlap(n,m) or not bvh(n).overlap(bvh(m)):continue
            x,y=(n,m) if a=='Sword_CTRL' else (m,n)
            if x.startswith('Hilt') and y.startswith(('Palm.','Fingers.','Thumb.')):
                if y.startswith('Palm.'):contacts.add(y[-1])
            else:issues.append([x,y])
    return pts,sorted(contacts),issues

