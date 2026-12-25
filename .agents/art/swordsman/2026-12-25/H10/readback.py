"""Read the saved H10 scene; do not evaluate design curves from guard.py."""
from pathlib import Path
from math import degrees,atan2,hypot,dist
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy, json, hashlib, sys, itertools, collections

OUT=Path(__file__).resolve().parent
meta=json.loads((OUT/'source.json').read_text())
assert all(hashlib.sha256((OUT.parent/n).read_bytes()).hexdigest()==v for n,v in meta['sources'].items())
bpy.ops.wm.open_mainfile(filepath=str(OUT/'guard.blend'))
sc=bpy.context.scene
sc.render.threads_mode='FIXED';sc.render.threads=2
rig,=[o for o in sc.objects if o.type=='ARMATURE']
objects={o.name:o for o in sc.objects if o.type=='MESH' and not o.hide_render}
assert (len(objects),len(rig.data.bones),sc.frame_start,sc.frame_end,sc.render.fps)==(140,42,0,410,1000)
cal=json.loads((OUT.parent/'horizontal-draw-v2/model/v03/calibration.json').read_text())
cams={o.name.split(' ')[0].lower():o for o in sc.objects if o.type=='CAMERA'}
for key,o in cams.items():
    assert o.data.ortho_scale==256 and o.data.type=='ORTHO'
    assert max(dist(a,b) for a,b in zip(o.matrix_world,cal['cameras'][key]['world']))<.001
inv=cams['game'].matrix_world.inverted()
def project(p):
    q=inv@p;return (128+q.x,96-q.y)
def xyz(p):return (p.x,-p.y,p.z)
def compact(v):
    if isinstance(v,(list,tuple)):return [compact(x) for x in v]
    if isinstance(v,dict):return {k:compact(x) for k,x in v.items()}
    return round(v,6) if isinstance(v,float) else v
def driver(n):return objects[n]['driver']
sword=[n for n in objects if driver(n)=='Sword_CTRL']
body=[n for n in objects if n not in sword]
arms=[n for n in body if driver(n).startswith(('UpperArm.','Hand.','Forearm.'))]
faces={n:[p.vertices[:] for p in o.data.polygons] for n,o in objects.items()}
def nonjoint(n,m):
    a,b=driver(n),driver(m)
    if m in arms and (a[-1]==b[-1] or n>m):return False
    if a.startswith('UpperArm.') and b in ('Spine','Chest','Neck') and n.startswith(('Shoulder','Upper arm')): return False
    return True
pairs=[(n,m) for n,m in itertools.product(arms,body) if nonjoint(n,m)]
pairs+=list(itertools.product(sword,body))
# Separate opposite knees and boots, not the shared garment and hip seals.
legs=lambda s:[n for n in body if driver(n) in [p+'.'+s for p in ('Thigh','Shin','Foot','Toe')] and not n.startswith('Shorts')]
pairs+=list(itertools.product(legs('L'),legs('R')))

def sample(t):
    sc.frame_set(t); graph=bpy.context.evaluated_depsgraph_get(); pb=rig.evaluated_get(graph).pose.bones
    def p(n,tail=False):return rig.matrix_world@(pb[n].tail if tail else pb[n].head)
    j={n:p(n) for n in ('ROOT','Pelvis','Chest','Grip_Main','Grip_Off','Pommel','Guard','Tip','Sword_CTRL')}
    for s in 'RL':
        for n,b in [('shoulder','UpperArm'),('elbow','Forearm'),('wrist','Hand'),('palm','Hand'),('hip','Thigh'),('knee','Shin'),('ankle','Foot'),('toe','Toe'),('heel','Heel'),('ball','Ball')]:
            j[n+'.'+s]=p(b+'.'+s,n=='palm')
    pts={};box={};trees={}
    for n,o in objects.items():
        e=o.evaluated_get(graph); mat=e.matrix_world
        vs=pts[n]=[mat@v.co for v in e.data.vertices]
        box[n]=tuple((min(a),max(a)) for a in zip(*vs))
    def surface(n):
        if n not in trees:trees[n]=BVHTree.FromPolygons(pts[n],faces[n])
        return trees[n]
    hits=[];hands=set()
    for a,b in pairs:
        if any(u<l or h<v for (v,u),(l,h) in zip(box[a],box[b])):continue
        if not surface(a).overlap(surface(b)):continue
        if a.startswith('Hilt') and b.startswith(('Palm.','Thumb.','Fingers.')):
            if b.startswith('Palm.'):hands.add(b[-1])
        else:hits.append((a,b))
    blade=pts['Blade | fullered steel'];width=blade[12]-blade[8]
    axis=((blade[32]+blade[36])-(blade[0]+blade[4])).normalized()
    vertices=[v for n in sword for v in pts[n]];along=[v.dot(axis) for v in vertices]
    screen={k:project(v) for k,v in j.items()}
    data=dict(ms=t,world={k:xyz(v) for k,v in j.items()},screen=screen,
        sword_length=max(along)-min(along),blade_pitch=degrees(atan2(axis.z,hypot(axis.x,axis.y))),
        blade_projected_px=dist(screen['Tip'],screen['Guard']),width=width.length,
        guard_tip_y=screen['Tip'][1],lowest_sword_z=min(v.z for v in vertices),
        palm_contact=sorted(hands),intersections=hits)
    for s,grip in [('R','Grip_Main'),('L','Grip_Off')]:
        q=lambda n:j[n+'.'+s]
        w=q('wrist')-q('palm'); basis=(axis,width.normalized(),axis.cross(width).normalized())
        angle=lambda a,b,c:degrees((q(b)-q(a)).angle(q(c)-q(b)))
        data[s]=dict(hand_error=(q('palm')-j[grip]).length,hand_px=dist(screen[grip],screen['palm.'+s]),
            wrist_local_error=dist([w.dot(v) for v in basis],meta['grip_frame_local'][s]),
            elbow_flex=angle('shoulder','elbow','wrist'),wrist_flex=angle('elbow','wrist','palm'),
            knee_flex=angle('hip','knee','ankle'),palm_wrist=w.length,sole_z=box['Boot | outsole.'+s][2][0],
            support_error=max((q(n)-Vector(((-9 if s=='R' else 8)+offset,-7 if s=='R' else 7,0))).length for n,offset in [('heel',-3),('ball',8)]))
    return compact(data)

def check():
    rows=[sample(t) for t in (meta['stills'] if '--probe' in sys.argv else range(411))]
    print('clashes',collections.Counter(tuple(p) for r in rows for p in r['intersections']))
    print('lost contact', [r['ms'] for r in rows if r['palm_contact']!=['L','R']])
    bounds=lambda v:[round(min(v),6),round(max(v),6)]
    report=dict(n=len(rows),mesh_clashes=sum(len(r['intersections']) for r in rows),
        missing_contacts=sum(r['palm_contact']!=['L','R'] for r in rows),
        guard_pitch=bounds([r['blade_pitch'] for r in rows if r['ms']<310]),
        camera='v03 256x192, ground (128,179.5)',source_sha256=meta['sources']['H10/guard.blend'])
    for n in ('sword_length','blade_projected_px','lowest_sword_z','width'):report[n]=bounds([r[n] for r in rows])
    for s in 'RL':report[s]={k:bounds([r[s][k] for r in rows]) for k in rows[0][s]}
    print(report)
    if '--probe' in sys.argv:
        for r in rows:print(r['ms'],[round(r[s]['wrist_flex'],2) for s in 'RL'],r['intersections'][:4])
        return
    assert report['n']==411 and not report['mesh_clashes'] and not report['missing_contacts']
    assert max(abs(x-80) for x in report['sword_length'])<.08 and report['lowest_sword_z'][0]>0
    for s in 'RL':
        for k in ('hand_error','hand_px','support_error','sole_z','wrist_local_error'):
            assert max(map(abs,report[s][k]))<.01,(s,k)
    (OUT/'samples.json').write_text(json.dumps(rows,separators=(',',':')))
    (OUT/'checks.json').write_text(json.dumps(report,indent=2))

def render():
    for view,times in [('game',meta['stills']),('top',[0,80,150,270,310,350,410]),('side',[0,80,150,270,310,350,410])]:
        folder=OUT/'render'/view;folder.mkdir(exist_ok=True,parents=True)
        scale=3 if view=='game' else 2
        sc.camera=cams[view];sc.render.resolution_x=256*scale;sc.render.resolution_y=192*scale
        for o in objects.values():o.hide_render=view=='top' and o['section'] in ('01 Head','02 Expression')
        for t in times:
            sc.frame_set(t);sc.render.filepath=str(folder/f'{t:03}.png')
            bpy.ops.render.render(write_still=True)

if '--check' in sys.argv or '--probe' in sys.argv: check()
if '--render' in sys.argv: render()
