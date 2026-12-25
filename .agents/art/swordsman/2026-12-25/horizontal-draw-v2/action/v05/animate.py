"""Blender v03 reader. Writes animation and projected views only here in action/."""
from pathlib import Path
import hashlib, json, runpy, sys
import bpy

sys.dont_write_bytecode = True
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT))
from pose import pose, SAMPLE_IDS, HIT_MS, DURATION_MS

MODEL=OUT.parent.parent/'model'/'v03'/'build.py'
api=runpy.run_path(str(MODEL),run_name='rig_module')
rig=api['rig']; sc=api['sc']; xyz=api['xyz']
sc.render.threads=2
from mathutils import Matrix
from math import radians

original_pose=api['pose']
def place_clavicle(g):
    for side,sign in [('R',1),('L',-1)]:
        key='Clavicle.'+side
        if abs(g[side]['shoulder'].z-g['chest'].z)<1e-6:
            rig.pose.bones[key].matrix_basis=Matrix.Identity(4)
            continue
        rest=api['rest'][key].to_3x3()
        old=api['basis'](g['cy'])[1]*sign
        desired=g[side]['shoulder']-g['chest']
        delta=old.rotation_difference(desired).to_matrix()
        yaw=Matrix.Rotation(radians(api['idle']['cy']-g['cy']),3,'Z')
        m=(delta@yaw@rest).to_4x4();m.translation=g['chest']
        rig.pose.bones[key].matrix=m
    api['update']()
def posed(g):
    original_pose(g)
    place_clavicle(g)
    return api['measurements']()
api['pose']=posed
api['survey'].__globals__['pose']=posed
TIMES=sorted(set(range(0,521,4)) | set(range(196,226,2)) | {t for t,_ in SAMPLE_IDS})
STILLS=[t for t,_ in SAMPLE_IDS]
PLAY=[0,32,56,80,104,128,145,160,176,190,200,205,210,215,220,225,235,249,260,270,285,300,315,328,340,350,356,362,368,373,392,420,448,472,490,520]
TIMES=sorted(set(TIMES+PLAY))

def controls(ms,two=True):
    p=pose(ms,two)
    g=api['sword'](xyz(*p['grip']),xyz(*p['blade_axis']),xyz(*p['blade_width']))
    g.update(pelvis=xyz(*p['pelvis']),chest=xyz(*p['chest']),hy=p['hip_yaw'],cy=p['chest_yaw'],head_yaw_delta=p['head_yaw'])
    for name,s in [('R',1),('L',-1)]:
        g[name]={k:xyz(*p[v][s]) for k,v in [('shoulder','shoulder'),('elbow','elbow'),('wrist','wrist'),('hand','palm'),('hip','hip'),('knee','knee'),('ankle','ankle'),('toe','toe'),('direction','foot_forward'),('foot_up','foot_up'),('heel','heel'),('ball','support'),('elbowPole','elbow_pole'),('kneePole','knee_pole')]}
    return g

def place(ms,two=True):
    # Fixed palm roll in blade space; both palms keep the same grasp for the cut.
    # The target is still parented to Sword_CTRL, with its tail on Grip_Main.
    g=controls(ms,two)
    api['pose'](g)
    orig=api['idle']['R']; now=g['R']; orient=api['orient']
    twist=orient(now['hand']-now['wrist'],g['axis'])@orient(orig['hand']-orig['wrist'],api['idle']['axis']).transposed()
    matrix=(twist@api['rest']['HandTarget.R'].to_3x3()).to_4x4();matrix.translation=now['wrist']
    rig.pose.bones['HandTarget.R'].matrix=matrix
    api['update']()
    return g

def check():
    for two in (True,False):
        worst={}
        for t in TIMES:
            g=place(t,two)
            for name,d in api['residuals'](g).items():
                worst[name]=max((d,t),worst.get(name,(0,0)))
        print('two hands:',two, 'worst IK residual, ms by control', sorted(worst.items(),key=lambda q:-q[1][0])[:12])
    print('Model objects',len(api['objs']))

if '--inspect' in sys.argv:
    check()

def survey():
    data={}
    for t in TIMES:
        result=api['survey'](place(t))
        data[t]={k:result[k] for k in ('errors_max','sole_min_z','sword_min_z','sword_mesh_length','other_intersections')}
        data[t]['held']=sorted(set(name[-1] for _,name in result['hand_contacts'] if name.startswith('Palm.')))
        if t in STILLS:
            data[t]['world']=result['world']
            data[t]['screen']=result['views']['game']
    print('INTERSECTIONS',[(t,sorted(set(a.split(' ')[0]+'/'+b.split(' ')[0]+'_'+b[-1] for a,b in r['other_intersections']))) for t,r in data.items() if r['other_intersections']])
    print('GRIP LOSSES',[(t,r['held']) for t,r in data.items() if r['held'] != ['L','R']])
    print('FLOOR',min(min(record['sole_min_z'].values()) for record in data.values()),'BLADE',min(record['sword_min_z'] for record in data.values()))
    return data

if '--clash' in sys.argv:
    survey()

# Key concrete controllers, keeping the two-bone IK chains editable. 1000 fps
# maps frame number to ms and preserves the 249 ms contact without rounding.
def bake():
    sc.render.fps=1000;sc.render.fps_base=1.;sc.frame_start=0; sc.frame_end=520
    for t,name in SAMPLE_IDS:sc.timeline_markers.new(f'{t:03} | {name}',frame=t)
    keys=['COG','Sword_CTRL','Pelvis','Spine','Chest','Head','HandTarget.L','HandTarget.R','Clavicle.R','Clavicle.L']
    keys += [name+'.'+s for name in ['ElbowPole','KneePole','FootTarget'] for s in ['L','R']]
    prev={}
    for t in TIMES:
        place(t)
        for key in keys:
            b=rig.pose.bones[key]
            if key in prev and prev[key].dot(b.rotation_quaternion)<0:
                b.rotation_quaternion.negate()
            prev[key]=b.rotation_quaternion.copy()
            for path in ('location','rotation_quaternion'):
                b.keyframe_insert(data_path=path,frame=t,group=key)
    rig.animation_data.action.name='Horizontal draw v05 | fixed grip | 0 .. 520 ms'
    worst={}; errors={}; max_slope=0
    for t in range(521):
        sc.frame_set(t)
        measurements=api['measurements']()
        if t>=145:
            guard,tip=[api['project'](api['cams']['game'],measurements[k]) for k in ('Guard','Tip')]
            if abs(tip[0]-guard[0])>6:
                max_slope=max(max_slope,abs((tip[1]-guard[1])/(tip[0]-guard[0])))
        for name,err in api['residuals'](controls(t)).items():
            if t in TIMES:worst[name]=max((err,t),worst.get(name,(0,0)))
            errors[name]=max((err,t),errors.get(name,(0,0)))
    print('BAKED WORST',sorted(worst.items(),key=lambda x:-x[1][0])[:8])
    print('INTERPOLATION WORST',sorted(errors.items(),key=lambda x:-x[1][0])[:8],max_slope)
    assert max(v[0] for v in worst.values())<.03
    assert max(v[0] for v in errors.values())<1 and max_slope<.01
    sc.frame_set(249);sc.camera=api['cams']['game'];api['shaded']()
    sc.render.filepath='//preview/'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'horizontal-draw.blend'),compress=True)
    return dict(keys_ms=TIMES,measured_every_ms=errors,keyed=worst,max_abs_slope_145_520=max_slope)

if '--bake' in sys.argv:
    bake()

def render_frame(t,view='game',mode='main',scale=3):
    g=place(t,mode!='solo')
    folder=OUT/'frames'/mode
    folder.mkdir(exist_ok=True,parents=True)
    api['render'](folder/f'{t:03}.png',view,scale)

def dailies():
    for t in PLAY:
        render_frame(t)
        render_frame(t,'top','top',2)
    for obj in api['objs']:obj.hide_render=obj['section'] in ('01 Head','02 Expression')
    for t in PLAY:render_frame(t,'top','top-clear',2)
    for obj in api['objs']:obj.hide_render=False

def render_all():
    dailies()
    for t in STILLS:
        for mode,view in [('profile','side')]:
            render_frame(t,view,mode,2)
    orig={o:o.data.materials[0] for o in api['objs']}
    id_materials={}
    for obj in api['objs']:
        key=obj['driver'];section=obj['section']
        color='aab3c9'
        if section=='05 Sword':color='ffce6d'
        elif key.endswith('.R'):color='f2795b'
        elif key.endswith('.L'):color='4dacf8'
        elif section in ('01 Head','02 Expression'):color='e0dff6'
        if color not in id_materials:
            mat=id_materials[color]=bpy.data.materials.new('ID '+color);mat.use_nodes=True
            tree=mat.node_tree;node=tree.nodes.new('ShaderNodeEmission')
            node.inputs[0].default_value=api['rgb'](color)
            tree.links.new(node.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
        obj.data.materials[0]=id_materials[color]
    for t in STILLS:render_frame(t,'game','id',2)
    for obj in orig:obj.data.materials[0]=api['mats']['pearl']
    for t in STILLS:render_frame(t,'game','clay',2)
    for obj,mat in orig.items():obj.data.materials[0]=mat
    for mat in id_materials.values():bpy.data.materials.remove(mat)

if '--study' in sys.argv:
    for t in (0,145,190,220,249,270,315,520):
        render_frame(t);render_frame(t,'top','top',2)
if '--render' in sys.argv:
    render_all()
if '--dailies' in sys.argv:
    dailies()
if '--final' in sys.argv or '--audit' in sys.argv:
    report=dict(blender=bpy.app.version_string,source_sha256=hashlib.sha256(MODEL.read_bytes()).hexdigest(),
                pose_sha256=hashlib.sha256((OUT/'pose.py').read_bytes()).hexdigest(),samples=survey())
    for t,r in report['samples'].items():
        assert not r['other_intersections'] and r['errors_max']<.03 and r['sword_min_z']>0,(t,r)
        assert r['held']==['L','R'],(t,r)
        assert abs(min(r['sole_min_z'].values()))<.001,(t,r)
    if '--final' in sys.argv:render_all()
    report['animation']=bake()
    (OUT/'rig-check.json').write_text(json.dumps(report,indent=2),encoding='utf8')
