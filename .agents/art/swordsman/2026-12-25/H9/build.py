"""Drive the original v03 rig, save H9 only. Blender background (-t 2)."""
from pathlib import Path
import bpy, json, runpy, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT))
from motion import REF, SIDES, PLAY, MARKS, pose

M=runpy.run_path(str(REF/'model/v03/build.py'),run_name='h9_master')
rig,sc,xyz,orient,pb=[M[k] for k in ('rig','sc','xyz','orient','pb')]
sc.render.threads=2
view=runpy.run_path(str(REF/'action/v04/view.py'),run_name='h9_inspect')

def controls(t):
    p=pose(t)
    g=M['sword'](*(xyz(*p[k]) for k in ('grip','axis','width')))
    for k in ('pelvis','chest'):g[k]=xyz(*p[k])
    for k in ('hy','cy','head_yaw_delta'):g[k]=p[k]
    for k,s in SIDES:g[k]={n:xyz(*v) for n,v in p[k].items()}
    return g

def place(t):
    g=controls(t)
    M['pose'](g)
    orig=M['idle']['R']; now=g['R']
    twist=orient(now['hand']-now['wrist'],g['axis'])@orient(orig['hand']-orig['wrist'],M['idle']['axis']).transposed()
    mat=(twist@M['rest']['HandTarget.R'].to_3x3()).to_4x4();mat.translation=now['wrist']
    pb['HandTarget.R'].matrix=mat
    M['update']()
    return g

from collision import inspect

if '--fit' in sys.argv:
    for t in sorted(set(MARKS)|{294,317,334,350,383}):
        g=place(t)
        pts,hands,issues=inspect(view)
        vis=view['visibility'](pts)
        print('FIT',t,'hands',hands,'visible',*[round(vis['game.'+k]['percent']) for k in 'RL'],
              'error',max(M['residuals'](g).values()),'clashes',issues,flush=True)
        if vis['game.L']['percent']<30:print('COVER',vis['game.L']['cover'])

if '--study' in sys.argv:
    for t in [0,65,137,256,307,326,343,395]:
        place(t)
        M['render'](OUT/'study'/f'{t:03}.png','game',2)

if '--bake' in sys.argv:
    sc.render.fps=1000;sc.render.fps_base=1;sc.frame_start=0;sc.frame_end=600
    for t,name in MARKS.items():sc.timeline_markers.new(f'{t:03}  {name}',frame=t)
    times=sorted(set(range(0,601,4))|set(range(280,370,2))|set(PLAY)|set(MARKS))
    keys=['COG','Sword_CTRL','Pelvis','Spine','Chest','Head']
    keys += [name+'.'+s for name in ('HandTarget','ElbowPole','KneePole','FootTarget') for s in 'RL']
    prev={};worst=(0,0)
    for t in times:
        g=place(t)
        worst=max(worst,(max(M['residuals'](g).values()),t))
        for key in keys:
            b=pb[key]
            if key in prev and prev[key].dot(b.rotation_quaternion)<0:b.rotation_quaternion.negate()
            prev[key]=b.rotation_quaternion.copy()
            for attr in ('location','rotation_quaternion'):b.keyframe_insert(data_path=attr,frame=t,group=key)
    assert worst[0]<.03,worst
    rig.animation_data.action.name='S | Break | 600 ms | contact at 343 ms'
    sc.frame_set(343);sc.camera=M['cams']['game'];M['shaded']()
    sc.render.filepath='//frames/'
    rig.show_in_front=False
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view3=area.spaces.active;view3.region_3d.view_perspective='CAMERA'
            view3.shading.color_type='MATERIAL';view3.overlay.show_overlays=False;view3.clip_end=2500
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'break.blend'),compress=True)
    print('BAKE',len(times),'samples. Max residual, ms:',worst)
