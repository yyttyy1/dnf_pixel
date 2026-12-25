"""Offline design aid: look for an unobstructed fixed wrist around an exact grip."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import chase,check,animate as a,view as vis
from math import dist
a.sc.render.threads=2
test=check.Audit()
ctl=chase.controls
def point(p,k,s):return (*chase.project(p[k][s])[:2],0.)
def params(t):
    vals=list(ctl(t)); vals[7]+=lower;vals[9]+=pitch;vals[6]+=across
    return vals
chase.controls=params
for t in [128.5,149,175,200,236,280,340,380]:
    best=[]
    for r in range(-15,56,5):
        for lower in (-7,-5,-3,0):
            for pitch in (0,4):
                for across in (0,2):
                    try:q=chase.pose(t,True,r)
                    except ValueError:continue
                    h=point(q,'palm',-1)
                    gap=chase.basic.segment_distance(point(q,'elbow',1),point(q,'wrist',1),h,h)
                    best.append((round(gap,2),r,lower,pitch,across))
    ok=[]
    for gap,r,lower,pitch,across in sorted(best,reverse=True):
        a.pose=lambda ms,two:chase.pose(ms,two,r)
        a.place(t);hits,palms=test.sample()
        if not hits and len(palms)==2:
            visibility=vis.visibility(test.xyz)
            ok.append((gap,r,lower,pitch,across,round(visibility['game.L']['percent'])))
        if len(ok)>=5:break
    print(t,ok,flush=True)
