"""H4. Drive the shared v03 Blender model. No assets or output go to the model folder."""
import csv
import hashlib
import json
import runpy
import sys
from math import asin, cos, degrees, pi, radians, sin, sqrt
from pathlib import Path

import bpy
from mathutils import Vector as V

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'AGENTS.md').exists())
SOURCE = OUT.parent / 'horizontal-draw-v2' / 'model' / 'v03' / 'build.py'
R = runpy.run_path(str(SOURCE), run_name='rig_module')
E, D, X, Z, H, K, N = (R[n] for n in ('E','D','X','Z','H','K','N'))
xyz, basis, ik, orient, sword = (R[n] for n in ('xyz','basis','ik','orient','sword'))
idle, low = R['idle'], R['low']
speed, period, half = .29, 440, 220
travel, width = speed * half / 2, 5.5
sides = (('R',1),('L',-1))
yaw0 = -degrees(asin(K))  # travel parallel to projected horizontal, no camera drift
home = orient(X + H*K*Z, Z)
wrists = {s:home.transposed()@(low[s]['wrist']-low[s]['hand']) for s,_ in sides}


def ease(x):
    u = min(1.,max(0.,x))
    return u*u*(3-2*u)


def shoe(center, direction, angle, lift=0.):
    """center = on-ground footprint directly below the flat ankle, NOT the rotating ankle."""
    a = radians(angle)
    axis = cos(a)*direction + sin(a)*Z
    up = cos(a)*Z - sin(a)*direction
    pivot = -3 if angle > 0 else 8
    base = center + (direction-axis)*pivot + lift*Z
    ankle = base + up*5
    return dict(ankle=ankle, toe=ankle+8*axis-2*up, direction=axis, foot_up=up,
                heel=base-3*axis, ball=base+8*axis)


def contact(u):
    # Plant the heel first, then both ends, then roll over a stationary ball of the foot.
    angle = 34*(1-ease(u/.22)) - 25*ease((u-.66)/.34)
    return travel*(1-2*u), angle, 0.


def swing(u):
    # Match zero world velocity at each contact without overshooting the 35-unit leg.
    lag = sin(pi*u)**2
    x = travel*(-1 + 2*ease(u) - 2*u*(1-u)*(1-2*u)**5) - 12*lag
    tilt = -25 + 59*ease((u-.26)/.66)
    return x, tilt, 6*lag


def legs(g, feet, blend=1.):
    fwd, across = basis(g['hy'])
    for s, sign in sides:
        j, foot = g[s], feet[s]
        hip = g['pelvis'] + across*sign*6
        pole = (D-E*.09*sign).lerp(fwd + across*.34*sign + Z*.05, blend)
        try:
            knee = ik(hip, foot['ankle'], pole, 18, 17)
        except AssertionError:
            print('LEG REACH', s, (hip-foot['ankle']).length, hip, foot['ankle'])
            raise
        j.update(foot, hip=hip, knee=knee, kneePole=hip+18*pole)
    return g


def body(pelvis, lean, hy, cy, grip, axis, blade_up, blend=1.):
    chest = pelvis + lean + sqrt(22**2 - lean.length_squared)*Z
    g = dict(pelvis=pelvis, chest=chest, hy=hy, cy=cy, **sword(chest+grip, axis, blade_up))
    front, side = basis(cy)
    rot = orient(g['axis'],g['width'])
    for s,sign in sides:
        shoulder = chest + side*10*sign
        hand = g['main' if sign==1 else 'off']
        offset = wrists[s]
        wrist = hand + rot @ offset
        if s=='L' and blend<1:
            # The free hand travels from IdleV2 to the off grip, keeping wrist length fixed.
            start = idle[s]['hand']-idle['chest']+chest
            hand = start.lerp(hand,ease((blend-.17)/.83)) - 9*sin(pi*blend)*D
            wrist = hand + Z.lerp((rot@offset).normalized(),ease(blend*1.55)).normalized()*offset.length
        pole = (-.38*front+1.1*side-.72*Z if sign==1 else .72*front-side-.88*Z)
        pole = (-E*sign*.85-Z*.46).lerp(pole,blend)
        if sign==1 and 0 < blend < 1:
            pole += (wrist-hand).normalized()*min(1.,10*blend)*(1-blend)*2.25
        elbow = ik(shoulder,wrist,pole,18,18)
        g[s] = dict(shoulder=shoulder, hand=hand, wrist=wrist,
                    elbow=elbow, elbowPole=shoulder+18*pole)
    return g


def cycle(t):
    phase = (t%period)*2*pi/period
    c, s = cos(phase), sin(phase)
    # Counter-rotate hips/shoulders. The head remains steady under the rig's own head control.
    pel = (27 + 3.6*s*s - .65*sin(2*phase))*Z + 1.4*s*D
    lean = (3.5 + .3*sin(2*phase))*E
    grip = (18 - 1.4*c)*X + xyz(0, 4+1.1*s, -14.4+.6*sin(2*phase-.4))
    axis = basis(4+4*s)[0] - Z*(.24 + .025*sin(2*phase-.45))
    g = body(pel, lean, yaw0-24*c, -6+9*cos(phase-.38), grip, axis, Z)
    feet = {}
    for side,sign in sides:
        u = ((t+(0 if sign==1 else half)) % period) / half
        x, tilt, lift = contact(u) if u<=1 else swing(u-1)
        feet[side] = shoe(x*E + width*sign*D, E, tilt, lift)
    return legs(g,feet)


def transition(ms, stop=False):
    """0..340 ms. A pair of short, alternating reorientation steps, then the lead-in step.
    At stop use the other support leg; do not reverse the start clip or teleport the root.
    """
    t = 340-ms if stop else ms
    w = ease(t/160)
    u = min(1.,max(0.,(t-160)/180))
    a = ease(u)
    dst = cycle(0)
    pel = Z*(30-3*a)
    grip = (idle['grip']-idle['chest']).lerp(dst['grip']-dst['chest'],w)
    grip += xyz(9,7,0)*sin(pi*w)**2 + xyz(6,2,0)*sin(pi*max(0., (w-.55)/.45))**1.3
    grip += Z*(2.8*sin(pi*u)**2)
    axis = idle['axis'].lerp(dst['axis'],w).normalized()
    up = idle['width'].lerp(dst['width'],w)
    hy = 52 + (-12-52)*w + (dst['hy']+12)*a
    g = body(pel, E*3.5*w, hy, 51+(dst['cy']-51)*w, grip,axis,up,w)
    feet = {}
    for side,sign in sides:
        offset = -9.5 if sign==1 else 11.3
        q = min(1.,max(0.,(t-(80 if sign==1 else 0))/80))
        direction = idle[side]['direction'].lerp(E,ease(q)).normalized()
        x = offset + (travel*sign-offset)*a
        if (sign==1) == stop:
            tilt = 34*ease((u-.62)/.38) if stop else -25*ease((u-.60)/.40)
            lift = 0
        else:
            tilt = (-25 if stop else 34)*ease((u-.46)/.45)
            lift = 7*sin(pi*u)**2
        feet[side] = shoe(x*E + width*sign*D,direction,tilt,lift + 3*sin(pi*q)**2)
    distance = (travel+9.5)*(1-a) if stop else (travel+11.3)*a
    return legs(g,feet,w), distance


def proj(v):
    return [round(128+E.dot(v),5), round(179.5-R['A'].dot(v),5)]


def controls(g):
    names = ['pelvis','chest','grip','tip','guard','pommel','axis','width','main','off']
    vectors = {n:g[n] for n in names}
    vectors.update({k+'.'+s:v for s,_ in sides for k,v in g[s].items()})
    for s,_ in sides: vectors.setdefault('foot_up.'+s,Z)
    return vectors


def sample(kind,t):
    if kind=='walk': return cycle(t),speed*t
    return transition(t,kind=='stop')


def collect(kind, duration, report, rows):
    locks = {}
    for t in range(duration+1):
        g,dx = sample(kind,t)
        plant = {}
        for s,_ in sides:
            for k in ('heel','ball'):
                foot = g[s][k]; key = k+'.'+s
                assert foot.z>=-1e-4
                if foot.z>1e-6:
                    locks.pop(key,None)
                    continue
                world = foot+dx*E
                plant[key] = proj(world)
                drift = (world-locks.setdefault(key,world)).length
                report['max_world_slip'] = max(report['max_world_slip'],drift)
        assert plant,(kind,t)
        for s,sign in sides:
            j = g[s]
            for a,b,expected in [('shoulder','elbow',18),('elbow','wrist',18),('hip','knee',18),('knee','ankle',17)]:
                assert abs((j[a]-j[b]).length-expected)<1e-4
            reach = (j['hip']-j['ankle']).length
            report['max_hip_to_ankle'] = max(report['max_hip_to_ankle'],reach)
            if kind=='walk':
                assert (j['hand']-g['grip']-sign*4*g['axis']).length<1e-4
        report['min_tip_z'][kind] = min(report['min_tip_z'].get(kind,100),g['tip'].z)
        for k,offset in [('tip',70),('guard',9),('pommel',-10)]:
            assert (g[k]-g['grip']-offset*g['axis']).length<1e-4
        if t%10: continue
        measured = R['pose'](g)
        dg = bpy.context.evaluated_depsgraph_get()
        floor = min((o.matrix_world@v.co).z for o in R['parts']['04 Lower'].objects
                    for v in o.evaluated_get(dg).data.vertices)
        report['mesh_ground_error'] = max(report.get('mesh_ground_error',0.),abs(floor))
        assert abs(floor)<.01,(kind,t,floor)
        err = max(R['residuals'](g).values())
        report['max_rig_error'] = max(report['max_rig_error'],err)
        vectors = controls(g)
        rows.append(dict(clip=kind,t_ms=t,root_px=round(dx,5),hip_yaw_deg=round(g['hy'],5),
                         chest_yaw_deg=round(g['cy'],5),contacts_world_px=plant,
                         local_xyz={k:R['val'](v) for k,v in vectors.items()},
                         evaluated_px={k:proj(v) for k,v in measured.items()},
                         max_ik_error=err))


def save_data():
    report = dict(max_world_slip=0,max_rig_error=0,max_hip_to_ankle=0,min_tip_z={})
    rows = []
    for kind,duration in [('start',340),('walk',440),('stop',340)]:
        collect(kind,duration,report,rows)
    joins = [(idle,transition(0)[0]),(transition(340)[0],cycle(0)),(cycle(440),cycle(0)),
             (cycle(440),transition(0,True)[0]),(transition(340,True)[0],idle)]
    report['max_join_error'] = [max((v-controls(b)[k]).length for k,v in controls(a).items()) for a,b in joins]
    report['samples_1ms'] = 441+2*341
    report['sampled_blender_poses'] = len(rows)
    report['blender'] = bpy.app.version_string
    report['model_sha256'] = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    print('MEASUREMENTS:',report,flush=True)
    assert max(report['max_join_error'])<1e-4 and report['max_world_slip'] < .001
    assert report['max_rig_error']<.025
    spec = dict(canvas=[256,192],pixel_origin=[128,179.5],pixels_per_unit=32,
                axes='X forward, Y anatomical right, Z up; XYZ local to root; world_px includes preview translation',
                stride_px=period*speed,period_ms=period,samples=rows)
    (OUT/'samples.json').write_text(json.dumps(spec,separators=(',',':'))+'\n',encoding='utf-8')
    with (OUT/'frames.csv').open('w',encoding='utf-8',newline='') as f:
        w = csv.writer(f)
        w.writerow(['pose_id','source_ms','hold_ms','contacts','event','root_offset','travel_preview_only_px','lead_world_x','lead_world_y'])
        for i in range(4):
            row = next(r for r in rows if r['clip']=='walk' and r['t_ms']==110*i)
            side = 'R' if i<2 else 'L'
            plant = row['contacts_world_px']
            w.writerow([f'swordsman_walk_{i}',i*110,110,'|'.join(plant),side+('_passing' if i%2 else '_strike'),0,row['root_px'],*plant['heel.'+side]])
    (OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    save_data()


def bake():
    """Write cyclic 10 ms keys in a local copy. The closure key is outside playback."""
    sc, rig = R['sc'],R['rig']
    sc.render.fps,sc.render.fps_base = 100,1.
    sc.frame_start,sc.frame_end = 1,44
    control_names = ['COG','Pelvis','Spine','Chest','Head','Sword_CTRL','HandTarget.L']
    control_names.extend(f'{n}.{s}' for n in ('FootTarget','ElbowPole','KneePole') for s,_ in sides)
    qs = {}
    for i in range(45):
        sc.frame_set(1+i)
        R['pose'](cycle(i*10))
        for name in control_names:
            bone = rig.pose.bones[name]
            assert bone.rotation_mode == 'QUATERNION'
            q = bone.rotation_quaternion.copy()
            if name in qs and q.dot(qs[name]) < 0: q.negate()
            bone.rotation_quaternion = qs[name] = q
            for prop in ['location','rotation_quaternion']:
                bone.keyframe_insert(data_path=prop,frame=i+1,group=name)
        if i%11==0:
            sc.timeline_markers.new(['R contact','R support','L contact','L support','Check seam'][i//11],frame=1+i)
    rig.animation_data.action.name = 'H4 | Walk 440 ms | in place | 100 fps'
    err = 0.
    for i in range(45):
        sc.frame_set(i+1)
        err = max(err, max(R['residuals'](cycle(i*10)).values()))
    print('Baked rig playback error:',err,flush=True)
    assert err < .025
    sc.frame_set(1)
    sc.camera = R['cams']['game']
    sc.render.resolution_x,sc.render.resolution_y=1024,768
    sc.render.filepath='//preview/'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'walk-v3.blend'),compress=True)
    return err


def capture():
    assert any(o.name.startswith('Blade') for o in R['parts']['05 Sword'].objects)
    assert len([o for o in R['parts']['04 Lower'].objects if o.name.startswith('Boot | outsole')])==2
    raw = OUT/'render'
    raw.mkdir(exist_ok=True)
    for kind,duration in [('walk',440),('start',340),('stop',340)]:
        for t in range(0,duration+1,10):
            key = kind=='walk' and t%110==0
            if not key and t%20: continue
            g,_ = sample(kind,t)
            R['pose'](g)
            if key and t!=440:
                R['render'](raw/f'top-{t:03d}.png','top',2)
            R['render'](raw/f'{kind}-{t:03d}.png','game',4 if key else 2)
    report = json.loads((OUT/'checks.json').read_text())
    report['max_key_playback_error'] = bake()
    (OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__' and '--capture' in sys.argv:
    capture()
