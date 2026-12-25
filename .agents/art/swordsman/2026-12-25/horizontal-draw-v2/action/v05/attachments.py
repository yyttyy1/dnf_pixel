"""V04/V05: how far the arm centre, not its skin, extends into attached clothing."""
from pathlib import Path
import json, bpy, sys
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
BASE=Path(__file__).resolve().parent
report={}
for label in ('v04','v05'):
    bpy.ops.wm.open_mainfile(filepath=str(BASE.parent/label/'horizontal-draw.blend'),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    coats=[o for o in sc.objects if o.type=='MESH' and o.name.startswith(('Shirt','Vest','Neck','Collar'))]
    faces={o.name:[p.vertices[:] for p in o.data.polygons] for o in coats}
    report[label]=records={}
    for t in range(521):
        sc.frame_set(t)
        graph=bpy.context.evaluated_depsgraph_get()
        pb=rig.evaluated_get(graph).pose.bones
        records[t]=rec={}
        for o in coats:
            m=o.evaluated_get(graph);mx=m.matrix_world
            tree=BVHTree.FromPolygons([mx@v.co for v in m.data.vertices],faces[o.name])
            for arm in 'RL':
                bone=pb['UpperArm.'+arm]
                e=rig.matrix_world@bone.tail;h=rig.matrix_world@bone.head
                hit=tree.ray_cast(e,(h-e).normalized(),(h-e).length)[0]
                if hit is not None:rec[arm+' / '+o.name]=round((hit-h).length,5)
    for arm in 'RL':
        for kind in ('Shirt','Vest','Neck','Collar'):
            print(label,arm,kind,max(((d,t,n) for t,r in records.items() for n,d in r.items() if n.startswith(arm+' / '+kind)),default=None),flush=True)
(BASE/'readback/attachment-centres.json').write_text(json.dumps(report),encoding='utf8')
