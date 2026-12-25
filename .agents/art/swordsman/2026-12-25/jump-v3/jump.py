"""H5 | One-handed jump. Run with Blender in background mode, in a fresh process.
Uses the H0 source directly, without opening, saving or modifying the upstream master.
"""
from pathlib import Path
from math import sin, cos, radians, sqrt
import hashlib, json, runpy, sys
import bpy

OUT = Path(__file__).resolve().parent
SOURCE = OUT.parent/'horizontal-draw-v2'/'model'/'v03'/'build.py'
SOURCE_HASH = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
rig = runpy.run_path(str(SOURCE), run_name='rig_module')
E,D,A,C,Z,N = (rig[k] for k in ('E','D','A','C','Z','N'))
idle, ik, basis, sword, orient = (rig[k] for k in ('idle','ik','basis','sword','orient'))
SIDES = [('R',1),('L',-1)]
# t, pelvis Z, weight shift, spine lean, hip turn, chest turn, head, foot turn blend
BODY = [
    (  0,30, 0,  0, 52,51, 0,0),
    ( 20,24,-1,  4, 48,45,-2,0),
    ( 60,32, 0,1.5, 40,37,-3,.18),
    (100,35, 1,  1, 33,35,-4,.42),
    (180,31, 1,  4, 21,32,-6,.8),
    (260,30, 0,  5, 19,27,-8,1),
    (320,30, 0,  5, 17,25,-8,1),
    (400,31, 0,  5, 21,31,-6,.82),
    (480,33, 1,  2, 36,39,-3,.43),
    (520,32, 1,  1, 46,44,-2,.16),
    (560,28, 0,  3, 50,46,-2,0),
    (600,21,-2,  7, 47,42,-3,0),
    (640,26,-1,  3, 50,47,-1,0),
    (700,30, 0,  0, 52,51, 0,0),
]
# R and L: neutral sole center in screen-right E and depth D, lift of ball, toe pitch.
# The leading L knee tucks early; R leg extends then folds back later.
FEET = [
    (  0, -9.5,5.5,0,  0,  11.3,-5.5, 0,  0),
    ( 20, -9.5,5.5,0,  0,  11.3,-5.5, 0,  0),
    ( 60,  -11,6,  0, -7,    12,-6,   1, -6),
    (100,  -16,7,  0,-20,    13,-7,   5,-13),
    (180,  -23,7,  3,-36,    15,-7,  10,-17),
    (260,  -27,8,  7,-40,    17,-8,  12,-15),
    (320,  -27,8,  8,-41,    18,-8,  11,-11),
    (400,  -23,8,  6,-36,    18,-7,   8, -6),
    (480,  -16,7,  3,-22,    15,-6,   2, -4),
    (520,  -11,6,  1,-10,    12,-6,   0, -3),
    (560, -9.5,5.5,0,  0,  11.3,-5.5, 0,  0),
    (700, -9.5,5.5,0,  0,  11.3,-5.5, 0,  0),
]
# R palm displacement from rest (relative to chest), projected blade to tip, L palm, forearm tilt.
ARMS = [
    (  0,  0, 0,  0,  26,34,  0, 0,  0,  0),
    ( 20, -2,-1,  2,  23,30,  1,-1,  2, 10),
    ( 60, -4,-1, -2,  17,33,  2,-3,  4, 18),
    (100, -7,-3, -1,   6,35,  5,-4,  8, 26),
    (180,-10,-6,  3, -20,30, 10,-8, 13, 46),
    (260,-12,-9,  6, -39,22, 13,-9, 15, 56),
    (320,-11,-9,  7, -43,19, 14,-9, 15, 56),
    (400, -9,-6,  5, -35,24, 11,-7, 12, 44),
    (480, -5,-3,  2, -13,31,  6,-4,  7, 27),
    (520, -3,-1,  0,   7,34,  3,-2,  4, 16),
    (560, -1, 0,  0,  21,32,  1,-1,  1,  6),
    (600, -4,-2,  1,  29,25,  3,-2,  2, 10),
    (640, -1,-1,  1,  28,29,  1,-1,  1,  5),
    (700,  0, 0,  0,  26,34,  0, 0,  0,  0),
]


def controls(table,t):
    """Time-weighted, shape-preserving Hermite controls. No overshoot below the ground."""
    def tangent(i,j):
        if i == 0 or i == len(table)-1: return 0
        a,b,c = table[i-1:i+2]
        m,n = b[0]-a[0], c[0]-b[0]
        x,y = (b[j]-a[j])/m, (c[j]-b[j])/n
        return 0 if x*y <= 0 else 3*(m+n)/((m+2*n)/x+(2*m+n)/y)
    for i,(a,b) in enumerate(zip(table,table[1:])):
        if a[0] <= t <= b[0]:
            span = b[0]-a[0]; u = (t-a[0])/span
            return [a[j]+(b[j]-a[j])*u*u*(3-2*u)+span*u*(1-u)*(
                    (1-u)*tangent(i,j)-u*tangent(i+1,j)) for j in range(1,len(a))]
    raise ValueError(t)


def jump(t):
    z,shift,lean,hy,cy,head,turn = controls(BODY,t)
    feet = controls(FEET,t)
    px,pd,pz,bx,by,lx,ld,lz,tilt = controls(ARMS,t)
    pelvis = z*Z+shift*E
    chest = pelvis+lean*E+sqrt(22**2-lean**2)*Z
    R = idle['R']; L = idle['L']
    palm = R['hand']-idle['chest']+chest+px*E+pd*D+pz*Z
    # 66 is the invariant main palm → tip length. Projected shortening occurs in depth only.
    axis = (bx*E-by*A+sqrt(66**2-bx**2-by**2)*C)/66
    g = dict(pelvis=pelvis,chest=chest,hy=hy,cy=cy,head_yaw_delta=head,
             **sword(palm-4*axis,axis,by*E+bx*A))
    rot = orient(g['axis'],g['width']) @ orient(idle['axis'],idle['width']).transposed()
    for i,(s,k) in enumerate(SIDES):
        shoulder = chest + basis(cy)[1]*10*k
        if s=='R':
            hand = g['main']; wrist = hand+rot@(R['wrist']-R['hand'])
        else:
            hand = L['hand']-idle['chest']+chest+lx*E+ld*D+lz*Z
            wrist = hand+(L['wrist']-L['hand']).length*(Z*cos(radians(tilt))-E*sin(radians(tilt)))
        ep = -E*k*.85-Z*.46-turn*D*.35
        if s=='R':
            # Let the elbow drop as the hilt comes back, leaving the pommel clear of the cuff.
            weight=controls([(0,0),(20,.58),(60,.65),(120,.85),(180,1),(460,1),(500,.87),(560,.38),(700,0)],t)[0]
            ep=ep.lerp(.45*E-Z,weight)
        elbow = ik(shoulder,wrist,ep,18,18)
        x,d,h,pitch = feet[4*i:4*i+4]; a=radians(pitch)
        flat = idle[s]['direction'].lerp(E,turn).normalized()
        fwd = cos(a)*flat+sin(a)*Z; up = cos(a)*Z-sin(a)*flat
        ball = x*E+d*D+h*Z+8*flat
        ankle = ball-8*fwd+5*up
        hip = pelvis+6*k*basis(hy)[1]
        kp = (D-.09*k*E).lerp(E+.32*k*D+Z*.05,turn)
        knee = ik(hip,ankle,kp,18,17)
        g[s] = dict(shoulder=shoulder,elbow=elbow,wrist=wrist,hand=hand,elbowPole=shoulder+18*ep,
                    hip=hip,knee=knee,kneePole=hip+18*kp,ankle=ankle,heel=ball-11*fwd,ball=ball,
                    toe=ankle+8*fwd-2*up,direction=fwd,foot_up=up)
    return g


def xy(v):
    return [round(128+E.dot(v),5),round(179.5-A.dot(v),5)]


def gap(p,a,b):
    axis=b-a
    return (p-a-axis*max(0,min(1,axis.dot(p-a)/axis.length_squared))).length


def draw():
    (OUT/'render').mkdir(exist_ok=True)
    positions = {}
    qa = dict(sha256_v03=SOURCE_HASH, blender=bpy.app.version_string, max_ik_error=0,
              max_palm_error=0, max_blade_length_error=0, min_tip_z=999,
              min_ball_or_heel_z=999, max_landed_slip=0, max_idle_error=0,
              min_pommel_to_forearm_axis=999,min_cuff_to_handle_axis=999)
    true_idle = rig['pose'](idle)
    # Every ms of the analytic controls; every 5 ms of actual Blender IK, including recovery.
    for t in range(701):
        g=jump(t)
        qa['min_tip_z']=min(qa['min_tip_z'],g['tip'].z)
        if t%5: continue
        m=rig['pose'](g)
        wrist,elbow=m['wrist.R'],m['elbow.R']
        qa['min_pommel_to_forearm_axis']=min(qa['min_pommel_to_forearm_axis'],gap(m['Pommel'],wrist,elbow))
        qa['min_cuff_to_handle_axis']=min(qa['min_cuff_to_handle_axis'],gap(wrist.lerp(elbow,.3),m['Pommel'],m['Guard']))
        qa['max_ik_error']=max(qa['max_ik_error'],max(rig['residuals'](g).values()))
        qa['max_palm_error']=max(qa['max_palm_error'],(m['hand.R']-m['Grip_Main']).length)
        qa['max_blade_length_error']=max(qa['max_blade_length_error'],abs((m['Tip']-m['Pommel']).length-80))
        for key in ('heel.R','heel.L','ball.R','ball.L'):
            qa['min_ball_or_heel_z']=min(qa['min_ball_or_heel_z'],m[key].z)
            if t>=560 or t==0:
                qa['max_landed_slip']=max(qa['max_landed_slip'],(m[key]-true_idle[key]).length)
        if t in [0,700]:
            qa['max_idle_error']=max(qa['max_idle_error'],max((v-true_idle[k]).length for k,v in m.items()))
        if t%20==0:
            positions[t] = {k:{'xyz':rig['val'](v),'screen':xy(v)} for k,v in m.items()}
    print(json.dumps(qa),flush=True)
    assert qa['max_ik_error']<.03 and qa['max_palm_error']<.01
    assert qa['max_blade_length_error']<.01 and qa['min_tip_z']>0
    assert qa['min_ball_or_heel_z']>-.01 and qa['max_landed_slip']<.01 and qa['max_idle_error']<.01
    (OUT/'skeleton.json').write_text(json.dumps(positions,indent=1)+'\n',encoding='utf8')
    (OUT/'rig-qa.json').write_text(json.dumps(qa,indent=2)+'\n',encoding='utf8')
    if '--measure' in sys.argv: return
    assert all(len(rig['parts'][p].objects) for p in ('01 Head','02 Expression','03 Upper','04 Lower','05 Sword'))
    select = (0,20,100,280,480,560,600) if '--test' in sys.argv else positions
    for t in select:
        rig['pose'](jump(t))
        rig['render'](OUT/'render'/f'{t:03d}.png','game',4)
    if '--test' not in sys.argv: save_action(positions)


def save_action(positions):
    """Save independently editable IK controls. Frame 1 + (ms / 20); root movement remains external."""
    sc=rig['sc']; sc.render.fps=50; sc.render.fps_base=1
    sc.frame_start,sc.frame_end=1,len(positions)
    sc.render.filepath='//render/'
    controls=['COG','Pelvis','Spine','Chest','Head','Sword_CTRL','HandTarget.L']
    controls+=[k+'.'+s for k in ('FootTarget','KneePole','ElbowPole') for s in 'RL']
    last={}
    for i,t in enumerate(positions,1):
        rig['pose'](jump(t))
        for name in controls:
            b=rig['pb'][name]
            q=b.rotation_quaternion
            if name in last and last[name].dot(q)<0: q.negate()
            last[name]=q.copy()
            for path in ('location','rotation_quaternion'):
                b.keyframe_insert(data_path=path,frame=i,group=name)
    rig['rig'].animation_data.action.name='H5 | Jump · local only · 50 fps'
    for t,label in [(0,'Input'),(20,'Load'),(100,'Extend'),(280,'Apex'),(560,'Land'),(600,'Absorb'),(700,'Idle')]:
        sc.timeline_markers.new(label,frame=1+t//20)
    worst=0
    for i,t in enumerate(positions,1):
        sc.frame_set(i); rig['update']()
        worst=max(worst,max(rig['residuals'](jump(t)).values()))
    print('Blender keyframe replay max error',worst)
    assert worst<.03
    sc.frame_set(15)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'jump-v3.blend'),compress=True)


if __name__=='__main__': draw()
