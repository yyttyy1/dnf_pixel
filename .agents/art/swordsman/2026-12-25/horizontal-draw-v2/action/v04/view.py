from pathlib import Path
import sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT))
import bpy,json,hashlib
from collections import Counter
from math import degrees, atan2, hypot, dist, ceil, floor
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
sc=bpy.context.scene
rig,=[o for o in sc.objects if o.type=='ARMATURE']
objects={o.name:o for o in sc.objects if o.type=='MESH' and not o.hide_render}
cams={o.name.split(' ')[0].lower():o for o in sc.objects if o.type=='CAMERA'}
inverse={k:v.matrix_world.inverted() for k,v in cams.items()}
def project(q,view):
    p=inverse[view]@q
    return (128+p.x,96-p.y)
faces={n:[p.vertices[:] for p in o.data.polygons] for n,o in objects.items()}
sword=[n for n,o in objects.items() if o['driver']=='Sword_CTRL']
palms={s:[n for n,o in objects.items() if o['driver']=='Hand.'+s and not n.startswith('Wrist')] for s in 'RL'}

def tree(points,names):
    vertices=[]; polys=[]; ids=[]
    for n in names:
        offset=len(vertices);vertices.extend(points[n]);ids.extend([n]*len(faces[n]))
        polys.extend([[i+offset for i in f] for f in faces[n]])
    return BVHTree.FromPolygons(vertices,polys),ids

def visibility(points):
    # First visible surface / unoccluded projected hand area at 4x4 samples per logical px.
    full,ids=tree(points,objects)
    result={}
    for side,names in palms.items():
        solo,_=tree(points,names)
        for view in ('game','top'):
            cam=cams[view].matrix_world
            ray=cam.to_3x3()@V((0,0,-1))
            x,y=zip(*(project(p,view) for n in names for p in points[n]))
            counts=Counter()
            for u in range(floor(min(x)*4),ceil(max(x)*4)):
                for v in range(floor(min(y)*4),ceil(max(y)*4)):
                    origin=cam@V(((u+.5)/4-128,96-(v+.5)/4,0))
                    if solo.ray_cast(origin,ray)[2] is None:continue
                    hit=full.ray_cast(origin,ray)[2]
                    label=ids[hit] if hit is not None else 'unresolved'
                    counts['visible' if label in names else label]+=1
            count=counts.total()
            result[view+'.'+side]=dict(area=count/16,percent=100*counts['visible']/count,cover=dict(counts.most_common()))
    return result

def probe(t):
    sc.frame_set(t)
    graph=bpy.context.evaluated_depsgraph_get()
    pb=rig.evaluated_get(graph).pose.bones
    def loc(n):return rig.matrix_world@pb[n].head
    width=(pb['Sword_CTRL'].matrix.to_3x3()@rest_width).normalized()
    axis=(loc('Tip')-loc('Guard')).normalized();normal=axis.cross(width).normalized()
    row=dict(yaw=degrees(atan2(-axis.y,axis.x)))
    for side in 'RL':
        palm=rig.matrix_world@pb['Hand.'+side].tail
        offset=loc('Hand.'+side)-palm
        row['roll_'+side]=degrees(atan2(offset.dot(normal),offset.dot(width)))
        row['gap_'+side]=(palm-loc('Grip_Main' if side=='R' else 'Grip_Off')).length
    if t not in watch and not full:return row
    points={}
    for n,o in objects.items():
        ev=o.evaluated_get(graph);mx=ev.matrix_world
        points[n]=[mx@v.co for v in ev.data.vertices]
    if full:
        surfaces={name:BVHTree.FromPolygons(points[name],faces[name]) for name in objects}
        hits=[(a,b) for a in sword for b in objects if b not in sword and surfaces[a].overlap(surfaces[b])]
        assert all(a.startswith('Hilt') and b in palms['L']+palms['R'] for a,b in hits),(t,hits)
        assert all(any(b=='Palm.'+s for a,b in hits) for s in 'RL'),(t,hits)
    if t in watch:
        data=row['visibility']=visibility(points)
        print(t,'R/L',[round(data['game.'+s]['percent'],1) for s in 'RL'],flush=True)
    return row
if '__main__'==__name__:
    watch=(0,145,190,200,210,220,235,249,260,270,285,300,315,328,340,350,362,368,373,392,420,520)
    full='--full' in sys.argv
    source=Path(bpy.data.filepath).resolve()
    assert source in [OUT/'horizontal-draw.blend',OUT.parent/'horizontal-draw.blend']
    blade=objects['Blade | fullered steel'];sc.frame_set(249)
    ev=blade.evaluated_get(bpy.context.evaluated_depsgraph_get());mx=ev.matrix_world
    rest_width=rig.pose.bones['Sword_CTRL'].matrix.to_3x3().inverted()@(mx@ev.data.vertices[12].co-mx@ev.data.vertices[8].co)
    records=[probe(t) for t in range(521)]
    swings={s:max(v['roll_'+s] for v in records)-min(v['roll_'+s] for v in records) for s in 'RL'}
    print('WRIST',swings,'GAP',max(v['gap_'+s] for v in records for s in 'RL'))
    dest='baseline.json' if source.parent==OUT.parent else 'visibility.json'
    (OUT/dest).write_text(json.dumps(dict(sha256=hashlib.sha256(source.read_bytes()).hexdigest(),full=full,swings=swings,records=records),indent=2),encoding='utf8')
