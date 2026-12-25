"""Read back posed v03 surfaces. Check blade/garment, cuff/hilt and actual boot-to-floor clearance."""
import bpy, json, math
from pathlib import Path
from mathutils.bvhtree import BVHTree

out=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(out/'jump-v3.blend'))
scene=bpy.context.scene
assert scene.render.fps==50 and scene.frame_end==36
objects={o.name:o for o in bpy.data.objects if o.type=='MESH' and 'section' in o}
assert all(name in objects for name in ('Cuff | base.R','Pommel','Blade | fullered steel','Boot | outsole.R','Boot | outsole.L'))
stats={'sha256_v03':json.loads((out/'rig-qa.json').read_text())['sha256_v03'],'sample_ms':5,
       'overlaps':{},'min_boot_z':999.,'max_landed_boot_z':0.}
for t in range(0,701,5):
    scene.frame_set(t//20+1,subframe=t%20/20)
    graph=bpy.context.evaluated_depsgraph_get()
    tree={}
    def bvh(n):
        if n not in tree: tree[n]=BVHTree.FromObject(objects[n],graph)
        return tree[n]
    for n,o in objects.items():
        if o['driver']=='Sword_CTRL': continue
        for name,part in objects.items():
            if part['driver']!='Sword_CTRL': continue
            if o['driver'].startswith('Hand.') and name.startswith(('Hilt','Guard')): continue
            if bvh(n).overlap(bvh(name)):
                stats['overlaps'].setdefault(n+' vs '+name,[]).append(t)
        if n.startswith('Boot | outsole.'):
            floor=min(v.co.z for v in objects[n].evaluated_get(graph).data.vertices)
            lift=48*math.sin(math.pi*t/560) if t<560 else 0
            stats['min_boot_z']=min(stats['min_boot_z'],floor+lift)
            if t>=560: stats['max_landed_boot_z']=max(stats['max_landed_boot_z'],abs(floor))
print(stats)
(out/'mesh-qa.json').write_text(json.dumps(stats,indent=1)+'\n')
assert not stats['overlaps'] and stats['min_boot_z']>-.01 and stats['max_landed_boot_z']<.01
