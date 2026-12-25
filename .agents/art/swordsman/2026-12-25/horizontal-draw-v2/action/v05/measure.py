"""H3 readback adapted from draw-review-v3/v04/measure.py for this baked file.
No rig construction or pose imports. Additional attachment data stay separate.
"""
import sys
sys.dont_write_bytecode=True
from collections import Counter
from hashlib import sha256
from pathlib import Path
from math import degrees, atan2, hypot, dist, ceil, floor
import json, bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

BASE=Path(__file__).resolve().parent
SRC=BASE.parent.parent
MODEL=SRC/'model/v03'
ACT=SRC/'action/v05'
BLEND=ACT/'horizontal-draw.blend'
OUT=BASE/'readback'
OUT.mkdir(exist_ok=True)
def digest(p): return sha256(p.read_bytes()).hexdigest()
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def snapshot():
    paths=[MODEL/n for n in ('calibration.json','build.py','hero-master-v03.blend')]
    paths += [ACT/n for n in ('pose.py','animate.py','rig-check.json','horizontal-draw.blend')]
    return {p.relative_to(SRC).as_posix():digest(p) for p in paths}
fingerprint=snapshot()
assert fingerprint['action/v05/horizontal-draw.blend']==sys.argv[sys.argv.index('--')+1], 'input changed while opening'
rig_check=load(ACT/'rig-check.json')
assert rig_check['source_sha256']==digest(MODEL/'build.py')
assert rig_check['pose_sha256']==digest(ACT/'pose.py')
assert rig_check['samples']['249']['world']['Pelvis'][2]>30

cal=load(MODEL/'calibration.json')
sc=bpy.context.scene
sc.render.threads=2
assert Path(bpy.data.filepath).resolve()==BLEND
assert (sc.frame_start,sc.frame_end,sc.render.fps/sc.render.fps_base)==(0,520,1000)
rig,=[o for o in sc.objects if o.type=='ARMATURE']
assert len(rig.data.bones)==len(cal['bones'])==42
def xyz(v):return (v.x,-v.y,v.z)
for b in rig.data.bones:
    ref=cal['bones'][b.name]
    assert (b.parent.name if b.parent else None)==ref['parent']
    assert dist(xyz(b.head_local),ref['head'])<.001 and dist(xyz(b.tail_local),ref['tail'])<.001,b.name
objects={o.name:o for o in sc.objects if o.type=='MESH' and not o.hide_render}
assert len(objects)==140 and objects.keys()==cal['meshes'].keys()
for n,o in objects.items():
    assert [o['driver'],o['section']]==cal['meshes'][n]
    assert o.parent==rig
cams={o.name.split(' ')[0].lower():o for o in sc.objects if o.type=='CAMERA'}
inverse={}
for n in ('game','top','side'):
    c=cams[n]; meta=cal['cameras'][n]
    assert c.data.type=='ORTHO' and c.data.ortho_scale==meta['width']==256
    assert max(dist(row,ref) for row,ref in zip(c.matrix_world,meta['world']))<.001
    inverse[n]=c.matrix_world.inverted()
def project(q,view):
    p=inverse[view]@q
    return (128+p.x,96-p.y)
def center(v): return sum(v,V())/len(v)
def yaw(v): return degrees(atan2(-v.y,v.x))
def pitch(v): return degrees(atan2(v.z,hypot(v.x,v.y)))
def flat(v): return degrees(atan2(hypot(v.x,v.y),abs(v.z)))
def compact(v):
    if isinstance(v,float): return round(v,6)
    if isinstance(v,(tuple,list)):return [compact(x) for x in v]
    if isinstance(v,dict):return {k:compact(x) for k,x in v.items()}
    return v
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

others=[n for n in objects if n not in sword]
limb=[n for n in others if objects[n]['driver'].startswith(('Hand.','Forearm.','UpperArm.'))]

def read(t,inspect=False):
    sc.frame_set(t)
    graph=bpy.context.evaluated_depsgraph_get()
    pb=rig.evaluated_get(graph).pose.bones
    def loc(n,tail=False):return rig.matrix_world@(pb[n].tail if tail else pb[n].head)
    joints={n:loc(n) for n in ('Pelvis','Chest','Grip_Main','Grip_Off','Guard','Pommel','Tip','Sword_CTRL')}
    for s in 'RL':
        for k,n in [('shoulder','UpperArm'),('elbow','Forearm'),('wrist','Hand'),('hand','Hand'),('hip','Thigh'),('knee','Shin'),('ankle','Foot'),('ball','Ball'),('heel','Heel'),('toe','Toe')]:
            joints[k+'.'+s]=loc(n+'.'+s,k=='hand')
    js=joints
    pts={}
    for n,o in objects.items():
        ev=o.evaluated_get(graph);mx=ev.matrix_world
        pts[n]=[mx@v.co for v in ev.data.vertices]
    blade=pts['Blade | fullered steel'];guard=pts['Guard | steel']
    width=blade[12]-blade[8]
    crossbar=center(guard[-12:])-center(guard[:12])
    # Opposite edge midpoints define the centerline; bevel subdivisions are asymmetric.
    axis=(blade[32]+blade[36])-(blade[0]+blade[4]);axis.normalize()
    normal=axis.cross(width).normalized()
    projection=[p.dot(axis) for n in sword for p in pts[n]]
    row=dict(ms=t,yaw=yaw(axis),elevation=pitch(axis),face=flat(normal),guard_pitch=pitch(crossbar),
             guard_to_width=degrees(atan2(width.cross(crossbar).length,abs(width.dot(crossbar)))),
             mesh_length=max(projection)-min(projection),blade_width=width.length,
             min_z=min(p.z for n in sword for p in pts[n]),
             world={n:xyz(p) for n,p in js.items()},game={n:project(p,'game') for n,p in js.items()})
    sh=js['shoulder.R']-js['shoulder.L'];hip=js['hip.R']-js['hip.L']
    row['chest_yaw']=yaw(sh)-90;row['hip_yaw']=yaw(hip)-90
    for s,name in [('R','Grip_Main'),('L','Grip_Off')]:
        palm=js['hand.'+s];wrist=js['wrist.'+s];ankle=js['ankle.'+s];knee=js['knee.'+s]
        row['grip_'+s]=(palm-js[name]).length
        row['px_'+s]=dist(project(palm,'game'),project(js[name],'game'))
        row['sole_'+s]=min(p.z for p in pts['Boot | outsole.'+s])
        row['knee_flex_'+s]=180-degrees((ankle-knee).angle(js['hip.'+s]-knee))
        row['wrist_roll_'+s]=degrees(atan2((wrist-palm).dot(normal),(wrist-palm).dot(width.normalized())))
    # Restrict BVH tests only by exact mesh bounding boxes. No sampled point approximation.
    box={n:tuple((min(vals),max(vals)) for vals in zip(*ps)) for n,ps in pts.items()}
    cache={};contacts=set();clashes=[]
    def surface(n):
        if n not in cache:cache[n]=BVHTree.FromPolygons(pts[n],faces[n])
        return cache[n]
    for n in sword:
        for m in objects:
            if m in sword or any(b<c or d<a for (a,b),(c,d) in zip(box[n],box[m])):continue
            if not surface(n).overlap(surface(m)):continue
            if n.startswith('Hilt') and m.startswith(('Palm.','Fingers.','Thumb.')):
                if m.startswith('Palm.'):contacts.add(m[-1])
            else:clashes.append([n,m])
    def bodygroup(n):
        driver=objects[n]['driver']
        if driver.startswith(('Hand.','Forearm.','UpperArm.')):return driver
        return objects[n]['section']
    body=[]
    for n in limb:
        a=bodygroup(n)
        for m in others:
            b=bodygroup(m)
            if m in limb and (a[-1]==b[-1] or m<n):continue
            if b=='03 Upper' and a.startswith('UpperArm.'):continue
            if any(v<w or z<u for (u,v),(w,z) in zip(box[n],box[m])):continue
            if surface(n).overlap(surface(m)):body.append((n,m))
    row['body_clashes']=body
    # Upper arm -> shirt/vest is an intentional attachment on this rigid rig.
    # Report how far along the arm it extends; do not drop it from diagnostics.
    # Maximum of intersecting edge endpoints would report 18 for every contact
    # on this long triangular shaft. Instead intersect all edges in both meshes.
    attachments={}
    for s in 'RL':
        origin=js['shoulder.'+s]
        axis_arm=(js['elbow.'+s]-origin).normalized()
        for n in ['Elbow.'+s,'Upper arm.'+s,'Shoulder.'+s]:
            for m in others:
                if bodygroup(m)!='03 Upper':continue
                if any(v<w or z<u for (u,v),(w,z) in zip(box[n],box[m])):continue
                overlap=surface(n).overlap(surface(m))
                if not overlap:continue
                extent=[]
                for i,(a,b) in enumerate(((n,m),(m,n))):
                    for key in {pair[i] for pair in overlap}:
                        poly=faces[a][key]
                        for start,end in zip(poly,poly[1:]+poly[:1]):
                            v,w=pts[a][start],pts[a][end]
                            hit=surface(b).ray_cast(v,(w-v).normalized(),(w-v).length)[0]
                            if hit is not None:extent.append((hit-origin).dot(axis_arm))
                attachments[n+' / '+m]=max(extent) if extent else None
    row['upper_attachments']=attachments
    # Distance of an internal vertex to the other closed shell; conservative sample,
    # not a minimum translation vector. Require both normal and ray tests to agree.
    def vertex_depth(a,b):
        target=surface(b);depth=0
        for v in pts[a]:
            if any(v[i]<lo or v[i]>hi for i,(lo,hi) in enumerate(box[b])):continue
            q,normal,_,gap=target.find_nearest(v)
            if normal.dot(v-q)>=0 or gap<=depth:continue
            direction=V((.371,.593,.873)).normalized()
            probes=[target.ray_cast(v,direction*sign) for sign in (-1,1)]
            if all(hit[1] and hit[1].dot(sign*direction)>0 for sign,hit in zip((-1,1),probes)):
                depth=gap
        return depth
    row['body_depths']=[max(vertex_depth(n,m),vertex_depth(m,n)) for n,m in body]
    row['apparent_blade']=dist(row['game']['Guard'],row['game']['Tip'])
    row.update(held=sorted(contacts),intersections=clashes)
    if inspect:row['visibility']=visibility(pts)
    return compact(row)

def render(t,view,mode):
    folder=BASE/'frames'/mode;folder.mkdir(exist_ok=True,parents=True)
    sc.frame_set(t);sc.camera=cams[view];sc.render.filepath=str(folder/f'{t:03}.png')
    scale=3 if view=='game' else 2
    sc.render.resolution_x=256*scale;sc.render.resolution_y=192*scale
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGBA';sc.render.film_transparent=True
    sc.render.use_file_extension=True;sc.render.use_stamp=False
    bpy.ops.render.render(write_still=True)

times=[0,32,56,80,104,128,145,160,176,190,200,205,210,215,220,225,235,249,260,270,285,300,315,328,340,350,356,360,362,363,364,368,373,392,420,448,472,490,520]
rows={}
for t in range(521):
    rows[t]=read(t,t in times or 345<=t<=380)
    if t%50==0: print(f'Measured through {t} ms',flush=True)
for angle in (-90,0,90):
    t=min(rows,key=lambda t:abs(angle-rows[t]['yaw']))
    if t not in times:
        times.append(t);rows[t]=read(t,True)
times.sort()
assert snapshot()==fingerprint
report=dict(inputs=fingerprint,blender=bpy.app.version_string,markers={m.frame:m.name for m in sc.timeline_markers},
            render_times_ms=times,samples=rows)
(OUT/'samples.json').write_text(json.dumps(report,ensure_ascii=False),encoding='utf8')
if '--no-render' not in sys.argv:
    for t in times:
        render(t,'game','main');render(t,'top','top')
    for o in objects.values():o.hide_render=o['section'] in ('01 Head','02 Expression')
    for t in times:render(t,'top','top-clear')
    assert snapshot()==fingerprint
    frames={p.relative_to(BASE).as_posix():digest(p) for mode in ('main','top','top-clear') for t in times for p in [BASE/'frames'/mode/f'{t:03}.png']}
    frames['samples.json']=digest(OUT/'samples.json')
    (OUT/'fingerprints.json').write_text(json.dumps(frames,indent=2),encoding='utf8')
print('Readback complete',OUT,flush=True)
