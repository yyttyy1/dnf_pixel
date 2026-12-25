"""Build the shared v03 master in memory via v04. Save only in H8."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import chase as c
import animate as a
from check import Audit
a.pose=c.pose
rig=a.rig;sc=a.sc
sc.render.threads_mode='FIXED';sc.render.threads=2
sc.render.fps=2000;sc.render.fps_base=1
sc.frame_start=0;sc.frame_end=2*c.END
assert sc.render.fps==2000
for t,name in c.MARKS.items():sc.timeline_markers.new(f'{t:g} ms / {name}',frame=int(t*2))
keys=['COG','Sword_CTRL','Pelvis','Spine','Chest','Head','HandTarget.L','HandTarget.R']
keys+=[name+'.'+s for name in ['ElbowPole','KneePole','FootTarget'] for s in 'LR']
prev={}
times=sorted(set(range(0,c.END+1,2))|set(c.TIMES)|{row[0] for row in c.KEYS})
test=Audit()
for ms in times:
    g=a.place(ms)
    if ms in c.TIMES:
        hits,palms=test.sample()
        print(ms,hits,palms,flush=True)
    for name in keys:
        bone=rig.pose.bones[name]
        if name in prev and prev[name].dot(bone.rotation_quaternion)<0:
            bone.rotation_quaternion.negate()
        prev[name]=bone.rotation_quaternion.copy()
        for path in ('location','rotation_quaternion'):
            bone.keyframe_insert(data_path=path,frame=ms*2,group=name)
rig.animation_data.action.name='A / countercut | 0-380 ms | X 300 -> A 0 | impact 257'
sc.frame_set(257);sc.camera=a.api['cams']['game'];a.api['shaded']()
sc.render.filepath='//preview/'
bpy.ops.wm.save_as_mainfile(filepath=str(c.OUT/'chase.blend'),compress=True)
