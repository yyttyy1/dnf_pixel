"""Blender background probe. The shared H4 model, upper-body controllers and camera are read only."""
from pathlib import Path
import json, runpy, sys, hashlib
from math import sin,cos,pi,sqrt,hypot

HERE=Path(__file__).resolve().parent
RAW=HERE/'capture'
RAW.mkdir(exist_ok=True)
W=runpy.run_path(str(HERE.parent/'walk-v3'/'walk.py'),run_name='h4_reader')
R=W['R']
E,D,Z,H,N=(R[k] for k in ('E','D','Z','H','N'))
idle=R['idle']
data=json.loads((HERE/'samples.json').read_text())
upper0=W['transition'](160)[0]


def controls(p):
    t=p['phase_ms']
    angle=p['legs_ms']*2*pi/440.
    b=p['blend']
    fade=W['ease']((b-.57)/.43)
    height=30 + b*(-1.4 + 1.3*sin(angle)**2)
    hy=52-11*fade*cos(angle)
    if b<.57:
        g=W['transition'](160*b/.57)[0]
        dz=Z*(height-30)
        for k in ('pelvis','chest','grip','tip','guard','pommel','main','off'): g[k]=g[k]+dz
        for s in ('R','L'):
            for k in ('shoulder','hand','wrist','elbow','elbowPole'): g[s][k]=g[s][k]+dz
        g['hy']=hy
    else:
        src=W['cycle'](t)
        def blend(k): return upper0[k].lerp(src[k],fade)
        lean=blend('chest')-blend('pelvis')
        g=W['body'](height*Z + .6*fade*sin(angle)*D,lean-Z*lean.z,hy,
                    upper0['cy']*(1-fade)+src['cy']*fade,blend('grip')-blend('chest'),
                    blend('axis'),blend('width'))
    feet={}
    for side,sg in W['sides']:
        x,y,lift=p['feet'][side]
        # Fixed game camera: screen y relative to the origin is (H*d - z)/N.
        # Each boot gets a *virtual* ground height to reproduce that 2-D contact.
        d=sg*5.5
        virtual=x*E+d*D+(H*d-y*N)*Z
        feet[side]=W['shoe'](virtual,idle[side]['direction'],0,lift*N)
    g=W['legs'](g,feet,0.)
    return g


def probe():
    report=dict(poses=0,ik_poses=0,hip_low=100,hip_high=0,ankle_reach=0,max_ik=0,grip=0,
                sole_error=0,virtual_abs_z=0,tip_min_z=1000,renders=0,
                rig_sha256=hashlib.sha256(W['SOURCE'].read_bytes()).hexdigest())
    frames={}
    for key,seq in data.items():
        scene,route=key.split(':')
        chosen=route in ('up','down','turn','ne','se','blocked') or (scene=='town' and route=='right')
        times=list(range(0,int(seq[-1]['t'])+1,20))
        frames[key]=[min(range(len(seq)),key=lambda i:abs(seq[i]['t']-ms)) for ms in times] if chosen else []
        for i,p in enumerate(seq):
            try: g=controls(p)
            except Exception:
                print(key,i,p,flush=True)
                raise
            report['poses']+=1
            report['hip_low']=min(report['hip_low'],g['pelvis'].z)
            report['hip_high']=max(report['hip_high'],g['pelvis'].z)
            report['tip_min_z']=min(report['tip_min_z'],g['tip'].z)
            for s,sg in W['sides']:
                j=g[s]
                report['ankle_reach']=max(report['ankle_reach'],(j['hip']-j['ankle']).length)
                report['virtual_abs_z']=max(report['virtual_abs_z'],abs(j['ankle'].z-5))
                if sg==1 or p['blend']>=.57:
                    report['grip']=max(report['grip'],(j['hand']-g['grip']-sg*4*g['axis']).length)
            if '--dry' in sys.argv: continue
            render = ('--render' in sys.argv and i in frames[key])
            if not render and i%6: continue
            report['ik_poses']+=1
            ev=R['pose'](g)
            err=max(R['residuals'](g).values())
            report['max_ik']=max(report['max_ik'],err)
            side=p['support']
            foot=ev['heel.'+side].lerp(ev['ball.'+side],3/11)
            target=p['plant']
            delta=(p['root'][0]+p['face']*p['scale']*E.dot(foot)-target[0],
                   p['root'][1]-p['scale']*R['A'].dot(foot)-target[1])
            report['sole_error']=max(report['sole_error'],hypot(*delta))
            if render:
                out=RAW/f'{scene}-{route}-{i:03d}.png'
                if '--resume' not in sys.argv or not out.exists(): R['render'](out,'game',2)
                report['renders']+=1
        print(key,report,flush=True)
    assert report['ankle_reach']<35 and report['max_ik']<.025 and report['sole_error']<.025
    assert report['hip_low']>=28.59 and report['grip']<1e-4
    if '--render' in sys.argv:
        (HERE/'rig.json').write_text(json.dumps(report,indent=2)+'\n')
        (HERE/'playback.json').write_text(json.dumps(frames,separators=(',',':'))+'\n')


probe()
