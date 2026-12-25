"""Evaluate actual deformed surfaces, apart from intentional joint seams."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from itertools import product
from mathutils.bvhtree import BVHTree
import bpy

OUT=Path(__file__).resolve().parent
SOURCE=OUT.parent/'horizontal-draw-v2'/'action'/'v04'
sys.path[:0]=[str(OUT),str(SOURCE)]

class Audit:
    def __init__(self):
        self.objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
        self.faces={n:[p.vertices[:] for p in o.data.polygons] for n,o in self.objects.items()}
        def part(n,o):
            k=o['driver'];s=k[-1]
            if k=='Sword_CTRL':return 'Sword'
            if k in ('Hair','Head'):return 'Head'
            if k in ('Chest','Spine','Neck'):return 'Top'
            if k=='Pelvis':return 'Waist'
            if n.startswith('Shoulder.'):return 'Shoulder'+s
            if n.startswith('Elbow.'):return 'Elbow'+s
            if n.startswith(('Knee.','Patella.')):return 'Knee'+s
            if k.startswith('Toe.'):return 'Foot'+s
            return k.split('.')[0]+s
        self.groups={}
        for n,o in self.objects.items():self.groups.setdefault(part(n,o),[]).append(n)
        both=[b+s for s in 'RL' for b in ('Elbow','Forearm','Hand')]
        lower=[b+s for s in 'RL' for b in ('Thigh','Knee','Shin','Foot')]
        arms=[b+s for s in 'RL' for b in ('Shoulder','UpperArm')]+both
        pairs=list(product(['Sword'],set(self.groups)-{'Sword'}))
        pairs.extend(product(both,['Head','Top','Waist']))
        pairs.extend(product(arms,lower))
        pairs.extend(product([a for a in arms if a.endswith('L')],[a for a in arms if a.endswith('R')]))
        pairs.extend(product([a for a in lower if a.endswith('L')],[a for a in lower if a.endswith('R')]))
        pairs.extend(product(['KneeL','KneeR','ShinL','ShinR'],['Top','Waist']))
        pairs.extend(product(['UpperArmL','UpperArmR'],['Head','Waist']))
        pairs.extend(product(['ShoulderL','ShoulderR'],['Head']))
        self.pairs=[(a,b) for a,b in pairs if a in self.groups and b in self.groups]

    def sample(self):
        graph=bpy.context.evaluated_depsgraph_get()
        self.xyz={}
        for name,obj in self.objects.items():
            ev=obj.evaluated_get(graph);mx=ev.matrix_world
            self.xyz[name]=[mx@v.co for v in ev.data.vertices]
        def surface(n):return BVHTree.FromPolygons(self.xyz[n],self.faces[n])
        meshes={n:surface(n) for n in self.objects}
        hits=[];palms=set()
        # The proximal arm is a rigid insertion into the vest. Test the distal
        # half separately: the elbow end must never re-enter the torso.
        for s in 'RL':
            n='Upper arm.'+s;points=self.xyz[n];half=len(points)//2
            short=[points[i].lerp(points[i+half],4/9) for i in range(half)]+points[half:]
            distal=BVHTree.FromPolygons(short,self.faces[n])
            hits.extend((n+' distal',k) for k in self.groups['Top'] if distal.overlap(meshes[k]))
        for a,b in self.pairs:
            for j,k in product(self.groups[a],self.groups[b]):
                if not meshes[j].overlap(meshes[k]):continue
                if j.startswith('Hilt') and k.startswith(('Palm.','Fingers.','Thumb.')):
                    if k.startswith('Palm.'):palms.add(k[-1])
                    continue
                hits.append((j,k))
        return hits,sorted(palms)

if __name__=='__main__':
    import animate as a
    a.sc.render.threads=2
    test=Audit()
    print('Groups:',test.groups.keys())
    for t in [190,210,220,230,235,240,249,250,260,270,285,300,315,340,373,420,520]:
        a.place(t);hits,palms=test.sample()
        print(t,hits,palms,flush=True)
