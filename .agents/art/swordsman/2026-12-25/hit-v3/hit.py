"""H6 | Grounded recoil and defeat still. Run in a fresh Blender process only."""
import csv, hashlib, json, runpy, sys
from math import sin, cos, sqrt, radians
from pathlib import Path
import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
MASTER = OUT.parent/'horizontal-draw-v2'/'model'/'v03'/'build.py'
SOURCE_HASH = hashlib.sha256(MASTER.read_bytes()).hexdigest()
api = runpy.run_path(str(MASTER), run_name='rig_module')
E,D,A,C,Z = (api[k] for k in ('E','D','A','C','Z'))
idle,ik,basis,sword,orient = (api[k] for k in ('idle','ik','basis','sword','orient'))
sc, rig, pb = api['sc'],api['rig'],api['pb']
SIDES = [('R',1),('L',-1)]
# root is always (0,0,0). The rule has already displaced it at PlayerHurt.
# time, hips x/z, lean, hip/chest yaw, head yaw/tilt, right palm dx/depth/dz,
# projected sword dx/dy from palm, left palm dx/depth/dz, left wrist pitch
KEYS = [
    (  0,  0,30,   0,52,51,  0,  0,   0, 0, 0, 26,34,   0,  0, 0, 0),
    ( 20, -1,29,  -6,53,59, -3,  2,   5,-2, 3, 32,31,   3, -5, 5,14),
    ( 50, -4,26, -11,55,65, -7, 14,   7,-6, 6, 43,23,   6, -9,13,34),
    ( 80, -6,24,  -8,56,62, -5, 17,   4,-7, 8, 50,14,   3, -9,20,52),
    (110, -6,23,  -4,54,56,  0,  9,  -3,-7, 9, 48,12,  -2, -6,20,48),
    (150, -5,21,   3,49,41,  7, -4,  -7,-9, 8, 38,17,  -7, -2,13,38),
    (190, -4,21,   7,47,37, 10,-12,  -7,-9, 3, 28,22, -10, -1,10,29),
    (230, -3,23,   6,48,40,  7,-10,  -5,-8, 2, 21,24,  -9, -2, 7,20),
    (290, -1,28,   2,51,48,  2, -4,  -1,-3, 1, 22,32,  -4, -1, 2, 8),
    (330,  0,30,  .3,52,51,  0,  0,   0, 0, 0, 25,34,  -1,  0, 0, 1),
    (360,  0,30,   0,52,51,  0,  0,   0, 0, 0, 26,34,   0,  0, 0, 0),
]
# A branch on Defeated, never part of the timed clip and never lent to RetryRoom.
DEFEAT = (None,-6,18,10,49,39,9,-24, -5,-9,4, 21,19, -12,-1,9,22)
STAGES = {0:'contact',20:'snap',50:'recoil',80:'follow',110:'reverse',150:'sink',190:'brace',
          230:'hold',290:'rise',330:'settle',360:'idle'}


def expression_controls():
    """Only the local copy gets a relative key for the involuntary blink."""
    shapes=[]
    for obj in api['parts']['02 Expression'].objects:
        name=obj.name
        if name.startswith('Nose'): continue
        obj.shape_key_add(name='Basis')
        key=obj.shape_key_add(name='Flinch')
        shapes.append(key)
        for point in key.data:
            v=point.co
            x,y=64+E.dot(v),115.5-A.dot(v)
            if name.startswith(('Iris','Pupil','Glint','Sclera')):
                mid=49.2 if x<71 else 48.4
                point.co=v+.94*(y-mid)*A-6*C
            elif name.startswith('Lid'):
                mid,u=(49.2,x-63) if x<71 else (48.4,(78.6-x)/.76)
                point.co=v-(3.65-.19*u-.12*u*u)*A+1.15*C
            elif name.startswith('Brow'):
                u=x-63 if x<71 else (78.6-x)/.76
                point.co=v-(1.5-.1*u)*A+1.1*C
            elif name.startswith('Mouth'):
                point.co=v+(57.6-y)*A*.94+(x-71)*E*.32+.3*C
            else: raise KeyError(name)
    return shapes


SHAPES=expression_controls()


def wince(t):
    a=1 if t is None else max(0,min(1,t/24,(200-t)/65))
    return a*a*(3-2*a)


def controls(t):
    if t is None: return DEFEAT[1:]
    # Shape-preserving slopes keep broad stops, but do not pause at every key.
    def slope(i,j):
        if i in (0,len(KEYS)-1): return 0
        l,m,r = KEYS[i-1:i+2]
        a,b=m[0]-l[0],r[0]-m[0]
        x,y=(m[j]-l[j])/a,(r[j]-m[j])/b
        return 0 if x*y<=0 else 3*(a+b)/((2*b+a)/x+(2*a+b)/y)
    for i,(a,b) in enumerate(zip(KEYS,KEYS[1:])):
        if a[0] <= t <= b[0]:
            h=b[0]-a[0]; u=(t-a[0])/h
            return [a[j]+(b[j]-a[j])*u*u*(3-2*u)+h*u*(1-u)*(
                (1-u)*slope(i,j)-u*slope(i+1,j)) for j in range(1,len(a))]
    raise ValueError(t)


def recoil(t):
    x,z,lean,hy,cy,yaw,pitch,rx,rd,rz,bx,by,lx,ld,lz,tilt=controls(t)
    pelvis=x*E+z*Z
    chest=pelvis+lean*E+sqrt(22**2-lean**2)*Z
    delta=chest-idle['chest']
    palm=idle['R']['hand']+delta+rx*E+rd*D+rz*Z
    axis=(bx*E-by*A+sqrt(66**2-bx**2-by**2)*C)/66
    g=dict(pelvis=pelvis,chest=chest,hy=hy,cy=cy,head_yaw_delta=yaw,pitch=pitch,wince=wince(t),
           **sword(palm-4*axis,axis,by*E+bx*A))
    turn=orient(g['axis'],g['width']) @ orient(idle['axis'],idle['width']).transposed()
    for s,k in SIDES:
        ref=idle[s]
        shoulder=chest+basis(cy)[1]*10*k
        offset=ref['wrist']-ref['hand']
        if s=='R':
            hand=g['main']; wrist=hand+turn@offset
        else:
            hand=ref['hand']+delta+lx*E+ld*D+lz*Z
            wrist=hand+offset.length*(cos(radians(tilt))*Z-sin(radians(tilt))*E)
        ep=-E*k*.85-Z*.46
        if s=='R':
            # Lift the drawing elbow away from the pommel while the blade rolls up.
            lift=1 if t is None else min(1,t/18,(360-t)/88)
            lift=lift*lift*(3-2*lift)
            ep+=Z*(lift*(1.1+.065*rz))
        hip=pelvis+basis(hy)[1]*6*k
        kp=D-E*k*(.09+(30-z)*.017)
        j=g[s]={p:ref[p].copy() for p in ['ankle','toe','direction','heel','ball']}
        j.update(shoulder=shoulder,wrist=wrist,hand=hand,elbowPole=shoulder+18*ep,
                 hip=hip,kneePole=hip+18*kp,foot_up=Z)
        for start,end,pole,lower,name in [(shoulder,wrist,ep,18,'elbow'),(hip,j['ankle'],kp,17,'knee')]:
            try: j[name]=ik(start,end,pole,18,lower)
            except AssertionError:
                print('Reach exceeded:',t,s,name,(end-start).length,flush=True)
                raise
    return g


def apply(g):
    for key in SHAPES: key.value=g.get('wince',0)
    measured=api['pose'](g)
    # Add a secondary head nod about the neck joint, not the world origin.
    m=pb['Head'].matrix.copy()
    tipped=Matrix.Rotation(radians(g['pitch']),4,D)@m
    tipped.translation=m.translation
    pb['Head'].matrix=tipped
    api['update']()
    measured['crown']=pb['Hair'].tail.copy()
    measured['neck']=pb['Head'].head.copy()
    return measured


def xy(p): return [round(128+E.dot(p),5),round(179.5-A.dot(p),5)]


def collision():
    # Object coordinates are in the same rest space; evaluated armature modifiers move the vertices.
    graph=bpy.context.evaluated_depsgraph_get()
    bounds={}
    for obj in api['objs']:
        box=obj.evaluated_get(graph).bound_box
        bounds[obj]=tuple((min(v[i] for v in box),max(v[i] for v in box)) for i in range(3))
    conflicts=[]
    for blade,box in bounds.items():
        if blade['driver']!='Sword_CTRL': continue
        tree=None
        for obj,other in bounds.items():
            if obj['driver']=='Sword_CTRL': continue
            if (obj['driver']=='Hand.R' and obj.name.startswith(('Palm','Fingers','Thumb'))
                    and blade.name.startswith(('Hilt','Guard'))): continue
            if any(l>b or a>r for (l,r),(a,b) in zip(box,other)): continue
            if tree is None: tree=BVHTree.FromObject(blade,graph)
            if tree.overlap(BVHTree.FromObject(obj,graph)): conflicts.append(blade.name+' / '+obj.name)
    return conflicts


def measure():
    ref=apply(dict(idle,pitch=0))
    report=dict(blender=bpy.app.version_string,model_sha256=SOURCE_HASH,clip_ms=360,root_px=[0,0],
                max_bone_error=0,max_ik_error=0,max_foot_drift=0,max_contact_abs_z=0,max_grip_error=0,
                min_tip_z=999,min_sword_ground=999,max_idle_join_error=0,max_sword_length_error=0,
                max_sole_abs_z=0,sword_overlap_except_gripping_fingers={},sampled_1ms=361,blender_5ms=73,defeat_stills=1)
    rows=[]
    for t in [*range(361),None]:
        g=recoil(t)
        for side,_ in SIDES:
            j=g[side]
            for p,q,n in [('hip','knee',18),('knee','ankle',17),('shoulder','elbow',18),('elbow','wrist',18)]:
                report['max_bone_error']=max(report['max_bone_error'],abs((j[p]-j[q]).length-n))
        report['min_tip_z']=min(report['min_tip_z'],g['tip'].z)
        if t is not None and t%5: continue
        m=apply(g)
        report['max_ik_error']=max(report['max_ik_error'],max(api['residuals'](g).values()))
        report['max_grip_error']=max(report['max_grip_error'],(m['hand.R']-m['Grip_Main']).length)
        report['max_sword_length_error']=max(report['max_sword_length_error'],abs((m['Tip']-m['Pommel']).length-80))
        for key in ('heel.R','ball.R','heel.L','ball.L'):
            report['max_contact_abs_z']=max(report['max_contact_abs_z'],abs(m[key].z))
            report['max_foot_drift']=max(report['max_foot_drift'],(m[key]-ref[key]).length)
        if t in (0,360):
            report['max_idle_join_error']=max(report['max_idle_join_error'],max((v-ref[k]).length for k,v in m.items()))
        for key in collision(): report['sword_overlap_except_gripping_fingers'].setdefault(key,[]).append(t)
        graph=bpy.context.evaluated_depsgraph_get()
        for o in api['parts']['04 Lower'].objects:
            if o.name.startswith('Boot | outsole.'):
                sole_z=min(v.co.z for v in o.evaluated_get(graph).data.vertices)
                report['max_sole_abs_z']=max(report['max_sole_abs_z'],abs(sole_z))
        report['min_sword_ground']=min(report['min_sword_ground'],min(v.co.z for o in api['parts']['05 Sword'].objects
                                      for v in o.evaluated_get(graph).data.vertices))
        rows.append(dict(clip='defeat' if t is None else 'hurt',t_ms=t,root_px=0,
                         hip_yaw_deg=g['hy'],chest_yaw_deg=g['cy'],head_tilt_deg=g['pitch'],wince=g['wince'],
                         local_xyz={k:api['val'](p) for k,p in m.items()},evaluated_px={k:xy(p) for k,p in m.items()}))
    print({k:v for k,v in report.items() if not isinstance(v,dict)},flush=True)
    print('Intersections:',{k:(v[0],v[-1],len(v)) for k,v in report['sword_overlap_except_gripping_fingers'].items()},flush=True)
    assert all(v<.01 for k,v in report.items() if k.startswith('max_'))
    assert report['min_tip_z']>0 and report['min_sword_ground']>0
    assert not report['sword_overlap_except_gripping_fingers']
    spec=dict(canvas=[256,192],pixel_origin=[128,179.5],pixels_per_unit=32,
              axes='X forward; Y anatomical right; Z up. World placement belongs to BattleSimulation.',samples=rows)
    (OUT/'samples.json').write_text(json.dumps(spec,separators=(',',':'))+'\n',encoding='utf-8')
    return report


def capture():
    dest=OUT/'render'
    dest.mkdir(exist_ok=True)
    for t in [*range(0,361,20),50,110,150,190,230,290,330,None]:
        apply(recoil(t))
        f='defeat' if t is None else f'{t:03d}'
        api['render'](dest/f'{f}.png','game',4)
        if t in (0,50,80,190,290,None):
            api['render'](dest/f'top-{f}.png','top',2)
            api['render'](dest/f'side-{f}.png','side',2)


def bake():
    sc.render.fps=1000; sc.render.fps_base=1.
    sc.frame_start=0; sc.frame_end=359
    for t,label in [*STAGES.items(),(400,'DEFEATED | still outside clip')]:
        sc.timeline_markers.new(label,frame=t)
    keys=['COG','Pelvis','Spine','Chest','Head','Sword_CTRL','HandTarget.L']
    keys.extend(f'{kind}.{s}' for kind in ('ElbowPole','KneePole','FootTarget') for s,_ in SIDES)
    rotations={}
    times=[*range(0,361,5),400]
    for t in times:
        sc.frame_set(t)
        apply(recoil(None if t==400 else t))
        for k in keys:
            bone=pb[k]
            q=bone.rotation_quaternion.copy()
            if k in rotations and q.dot(rotations[k])<0: q.negate()
            bone.rotation_quaternion=rotations[k]=q
            for prop in ('location','rotation_quaternion'):
                bone.keyframe_insert(data_path=prop,frame=t,group=k)
        for key in SHAPES: key.keyframe_insert(data_path='value',frame=t)
    rig.animation_data.action.name='H6 | Hurt 0-359 ms; 360 idle; 400 defeat still'
    err=0
    for t in times:
        sc.frame_set(t)
        g=recoil(None if t==400 else t)
        err=max(err,max(api['residuals'](g).values()),max(abs(k.value-g['wince']) for k in SHAPES))
    assert err<.01,err
    sc.frame_set(80); sc.camera=api['cams']['game']; api['shaded']()
    sc.render.resolution_x,sc.render.resolution_y=1024,768
    sc.render.filepath='//preview/'
    rig.show_in_front=False
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.region_3d.view_perspective='CAMERA'
            view.shading.color_type='MATERIAL';view.overlay.show_overlays=False;view.clip_end=2500
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'hit-v3.blend'),compress=True)
    return err


if __name__=='__main__':
    report=measure()
    if '--capture' in sys.argv:
        capture()
        report['max_baked_key_error']=bake()
        (OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
