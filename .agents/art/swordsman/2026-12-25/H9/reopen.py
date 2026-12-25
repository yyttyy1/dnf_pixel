"""Measure and render only the saved animation, no calls to the rig builder."""
from pathlib import Path
import bpy,sys,runpy,json,hashlib
from math import dist, degrees, atan2
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT))
from motion import REF, PLAY, MARKS, SIDES, angle, pose
from collision import inspect
view=runpy.run_path(str(REF/'action/v04/view.py'),run_name='h9_inspect')
sc,rig,cams,project=[view[k] for k in ('sc','rig','cams','project')]
sc.render.threads=2
source=OUT/'break.blend'
assert Path(bpy.data.filepath).resolve()==source
cal=json.loads((REF/'model/v03/calibration.json').read_text('utf8'))
assert len(rig.data.bones)==42 and len(view['objects'])==140
assert (sc.frame_start,sc.frame_end,sc.render.fps/sc.render.fps_base)==(0,600,1000)
for k,c in cams.items():
    m=cal['cameras'][k]
    assert c.data.ortho_scale==m['width']==256
    assert max(dist(a,b) for a,b in zip(c.matrix_world,m['world']))<.001

def xyz(v):return [v.x,-v.y,v.z]
def measure(t):
    sc.frame_set(t)
    pts,held,hits=inspect(view)
    pb=rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones
    def joint(k,tail=False):return rig.matrix_world@(pb[k].tail if tail else pb[k].head)
    js={n:joint(n) for n in ('ROOT','Pelvis','Chest','Sword_CTRL','Grip_Main','Grip_Off','Guard','Pommel','Tip')}
    for s in 'RL':
        for k,b in [('shoulder','UpperArm'),('elbow','Forearm'),('wrist','Hand'),('hand','Hand'),('hip','Thigh'),('knee','Shin'),('ankle','Foot'),('ball','Ball'),('heel','Heel'),('toe','Toe')]:
            js[k+'.'+s]=joint(b+'.'+s,k=='hand')
    world={n:xyz(p) for n,p in js.items()}
    game={n:project(p,'game') for n,p in js.items()}
    axis=(js['Tip']-js['Guard']).normalized()
    width=(pts['Blade | fullered steel'][12]-pts['Blade | fullered steel'][8]).normalized()
    normal=axis.cross(width).normalized()
    values=[v for n in view['sword'] for v in pts[n]]
    ext=[v.dot(axis) for v in values]
    expected=pose(t)
    r=dict(held=held,clashes=hits,mesh_length=max(ext)-min(ext),sword_min_z=min(v.z for v in values),
           pitch=expected['pitch'],world=world,game=game,axis=xyz(axis),edge=xyz(width))
    for s,anchor in [('L','Grip_Off'),('R','Grip_Main')]:
        def j(n):return world[n+'.'+s]
        w=js['wrist.'+s]-js['hand.'+s]
        r[s]=dict(sole=min(v.z for v in pts['Boot | outsole.'+s]),
            elbow=angle(j('shoulder'),j('elbow'),j('wrist')),wrist=angle(j('elbow'),j('wrist'),j('hand')),
            knee=angle(j('hip'),j('knee'),j('ankle')),grip_px=dist(game['hand.'+s],game[anchor]),
            grip_world=dist(j('hand'),world[anchor]),roll=degrees(atan2(w.dot(normal),w.dot(width))),
            max_ik=max(dist(j(k),expected[s][k]) for k in ('shoulder','elbow','wrist','hand','hip','knee','ankle','ball','heel','toe')))
    if t in PLAY or 315<=t<=335 or 76<=t<=105:
        r['visible']={k:v['percent'] for k,v in view['visibility'](pts).items()}
    return r

if '--check' in sys.argv:
    rows={}
    for t in range(601):
        r=rows[t]=measure(t)
        if t%100==0:print('Checked',t,flush=True)
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    inputs=[source,OUT/'motion.py',OUT/'build.py',OUT/'collision.py',OUT/'reopen.py',REF/'model/v03/build.py',REF/'model/v03/calibration.json',REF/'action/v04/pose.py',REF/'action/v04/view.py',REF/'action/v04/frames/main/145.png',REF/'action/v04/frames/main/249.png']
    meta=dict(inputs={str(p.relative_to(OUT.parent)):sha(p) for p in inputs},blender=bpy.app.version_string,
              camera='v03 game, 256 x 192, orthographic',markers={m.frame:m.name for m in sc.timeline_markers},
              ms=rows)
    (OUT/'samples.json').write_text(json.dumps(meta,separators=(',',':')),'utf8')
    print('Clashes',sorted(set(tuple(pair) for r in rows.values() for pair in r['clashes'])))
    for s in 'RL':
        for name in ('max_ik','grip_px','sole','roll','knee','elbow','wrist'):
            v=[(r[s][name],t) for t,r in rows.items()]
            print(s,name,min(v),max(v))
    print('Lowest point',min((r['sword_min_z'],t) for t,r in rows.items()))
    print('Occluded',[(t,round(r['visible']['game.L'])) for t,r in rows.items() if 'visible' in r and r['visible']['game.L']<25])
    for t,r in rows.items():
        assert not r['clashes'] and r['held']==['L','R'],(t,r['clashes'],r['held'])
        assert abs(r['mesh_length']-80)<.08 and r['sword_min_z']>0
        for s in 'RL':
            assert r[s]['grip_px']<1 and abs(r[s]['sole'])<.001 and r[s]['max_ik']<.12,(t,s,r[s])
            assert dist(r['world']['ball.'+s],rows[0]['world']['ball.'+s])<.001
            assert abs(r[s]['roll']-rows[0][s]['roll'])<.05

if '--render' in sys.argv:
    def render(t,mode,scale):
        sc.frame_set(t);sc.camera=cams['game' if mode=='main' else 'top']
        sc.render.resolution_x=256*scale;sc.render.resolution_y=192*scale
        sc.render.filepath=str(OUT/'render'/mode/f'{t:03}.png')
        bpy.ops.render.render(write_still=True)
    frames=sorted(set(PLAY)|{76,105,325})
    for t in frames:render(t,'main',3)
    for o in view['objects'].values():o.hide_render=o['section'] in ('01 Head','02 Expression')
    for t in frames:render(t,'top-clear',2)
