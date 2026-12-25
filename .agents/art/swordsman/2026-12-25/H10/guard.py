"""H10 | D / Return wind. Run inside Blender with --factory-startup -t 2.
The only information extracted from H3's action is the wrist spacing in blade space.
"""
import sys, runpy, json, hashlib
from pathlib import Path
from math import cos, sin, radians, degrees, sqrt
import bpy

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
SRC=OUT.parent/'horizontal-draw-v2'
MODEL=SRC/'model/v03/build.py'
ACTION=SRC/'action/v04/pose.py'
M=runpy.run_path(str(MODEL),run_name='h10_rig')
A=runpy.run_path(str(ACTION),run_name='h10_hand_spacing')
sc,rig,bones,xyz,Z,ik,basis,orient=(M[k] for k in ('sc','rig','pb','xyz','Z','ik','basis','orient'))
sc.render.threads_mode='FIXED'; sc.render.threads=2
sc.render.fps=1000;sc.render.fps_base=1.;sc.frame_start=0;sc.frame_end=410
SIDES=(('R',1),('L',-1))
ref=A['pose'](249)
frame=orient(xyz(*ref['blade_axis']),xyz(*ref['blade_width']))
wrists={s:frame.transposed()@(xyz(*ref['wrist'][k])-xyz(*ref['palm'][k])) for s,k in SIDES}

# Times are absolute milliseconds; yaw is toward anatomical right, pitch above the floor.
# ms, hips x,z,yaw, shoulder yaw, lean x, grip from chest x/y/z, blade yaw,pitch,roll, head turn
KEYS=[
    (  0,  0, 36,  5,  4, 3,   24,-1,-11, -12,58,-49,-1),
    ( 40,  1, 35,  2, -1, 4,   29,-1, -5, -12,75,-49,-3),
    ( 80,  1, 34, -2, -5, 5,   30,-2, -3, -12,85,-49,-4),
    (110,  0, 34, -3, -4, 5,   29,-2, -4, -12,84,-49,-4),
    (150, -1, 34, -4,  0, 4,   29,-1, -5, -12,82,-49,-3),
    (200, -2, 34, -5,  3, 4,   28, 0, -6, -12,80,-49,-2),
    (270, -2, 34, -5,  4, 4,   28, 0, -7, -12,79,-49,-2),
    (310, -2, 34, -5,  4, 4,   28, 0, -7, -12,79,-49,-2),
    (340, -1, 35, -3,  3, 3,   26, 0, -9,  -9,68,-49,-2),
    (375,  0, 36,  1,  1, 3,   23, 1,-13,  -1,44,-49,-1),
    (410,  0, 36,  3,  0, 3,   22, 1,-14,   5,26,-49, 0),
]
# Reuse the pure time interpolator, never H3's motion keys or elbow planes.
interpolate=A['controls']
interpolate.__globals__.update(KEYS=KEYS,DURATION_MS=410)
STILLS=[0,20,40,60,80,110,130,150,180,210,240,270,310,330,350,370,390,410]
MARKS={0:'Perfect / sword already up',80:'Peak brace',150:'Guard',270:'Set',310:'Recovery / protection ends',410:'Exit / two-hand ready'}

def controls(t):
    x,z,hy,cy,lean,gx,gy,gz,yaw,pitch,roll,head=interpolate(t)
    pelvis=xyz(x,0,z);chest=pelvis+xyz(lean,0,sqrt(22*22-lean*lean))
    fwd,side=basis(yaw);p,r=radians(pitch),radians(roll)
    axis=cos(p)*fwd+sin(p)*Z
    up=cos(p)*Z-sin(p)*fwd
    width=-cos(r)*side-sin(r)*up
    g=M['sword'](chest+xyz(gx,gy,gz),axis,width)
    g.update(pelvis=pelvis,chest=chest,hy=hy,cy=cy,head_yaw_delta=head)
    rot=orient(axis,width)
    front,across=basis(cy);hipf,hips=basis(hy)
    for s,k in SIDES:
        shoulder=chest+10*k*across
        palm=g['main' if k==1 else 'off']
        wrist=palm+rot@wrists[s]
        # Each elbow stays on its own side of the trunk. No cross-body elbow turn.
        release=A['ease'](t,310,410) if s=='R' else 0
        epole=k*across-(.94-.5*release)*Z-.18*front
        elbow=ik(shoulder,wrist,epole,18,18)
        hip=pelvis+6*k*hips
        # H3 takeoff stance, two flat boots, rear R and forward L.
        ankle=xyz(-9 if k==1 else 8,7*k,5)
        kp=hipf+.48*k*hips+.05*Z
        knee=ik(hip,ankle,kp,18,17)
        g[s]=dict(shoulder=shoulder,hand=palm,wrist=wrist,elbow=elbow,elbowPole=shoulder+18*epole,
                  hip=hip,knee=knee,kneePole=hip+18*kp,ankle=ankle,direction=M['X'],foot_up=Z,
                  toe=ankle+xyz(8,0,-2),heel=ankle+xyz(-3,0,-5),ball=ankle+xyz(8,0,-5))
    return g

def place(t):
    g=controls(t); M['pose'](g)
    orig,now=M['idle']['R'],g['R']
    twist=orient(now['hand']-now['wrist'],g['axis'])@orient(orig['hand']-orig['wrist'],M['idle']['axis']).transposed()
    matrix=(twist@M['rest']['HandTarget.R'].to_3x3()).to_4x4();matrix.translation=now['wrist']
    bones['HandTarget.R'].matrix=matrix
    M['update']()
    return g

def bake():
    keys=['COG','Sword_CTRL','Pelvis','Spine','Chest','Head','HandTarget.L','HandTarget.R']
    keys += [n+'.'+s for n in ('ElbowPole','KneePole','FootTarget') for s,k in SIDES]
    prev={};errors=[]
    for t,lbl in MARKS.items():sc.timeline_markers.new(lbl,frame=t)
    for t in sorted(set(range(0,411,4))|set(STILLS)|{k[0] for k in KEYS}):
        g=place(t)
        errors.append(max(M['residuals'](g).values()))
        for name in keys:
            b=bones[name]
            if name in prev and prev[name].dot(b.rotation_quaternion)<0:b.rotation_quaternion.negate()
            prev[name]=b.rotation_quaternion.copy()
            for path in ('location','rotation_quaternion'):b.keyframe_insert(data_path=path,frame=t,group=name)
    print('Bake controls:',len(errors),'worst residual',max(errors))
    assert max(errors)<.01
    rig.animation_data.action.name='H10 | Return wind | 0 .. 410 ms'
    sc.frame_set(80);sc.camera=M['cams']['game'];sc.render.filepath='//render/'
    M['shaded']();rig.show_in_front=False
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            v=area.spaces.active;v.region_3d.view_perspective='CAMERA';v.shading.color_type='MATERIAL'
            v.overlay.show_overlays=False;v.clip_end=2500
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'guard.blend'),compress=True)
    stamp=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    (OUT/'source.json').write_text(json.dumps(dict(blender=bpy.app.version_string,keys=KEYS,stills=STILLS,
        grip_frame_local={k:list(v) for k,v in wrists.items()},samples=len(errors),max_IK_error=max(errors),
        sources={p.relative_to(OUT.parent).as_posix():stamp(p) for p in [MODEL,ACTION,Path(__file__).resolve(),OUT/'guard.blend']}),indent=2))

if __name__=='__main__':bake()
