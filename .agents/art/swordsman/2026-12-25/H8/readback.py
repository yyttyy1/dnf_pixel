"""Probe reopened Blender controls, rigid surfaces and palm occlusion."""
import sys,hashlib,json,math,bpy
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import chase as c
from check import Audit
import view as vis
from mathutils import Vector
assert Path(bpy.data.filepath).resolve()==c.OUT/'chase.blend'
sc=vis.sc;sc.render.threads_mode='FIXED';sc.render.threads=2
assert (sc.render.fps,sc.frame_start,sc.frame_end)==(2000,0,760)
test=Audit()
def xyz(v):return [v.x,-v.y,v.z]
def signed(a):return math.degrees(math.atan2(-a.y,a.x))
def project(v):return [round(x,5) for x in vis.project(v,'game')]
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
inputs=[c.OUT/q for q in ('chase.blend','chase.py','bake.py','render.py','check.py','readback.py')]
inputs.extend([c.SOURCE/q for q in ('pose.py','animate.py','horizontal-draw.blend','view.py')])
inputs.append(c.BASE/'model'/'v03'/'build.py')
stats={};fail=[];sample={};prev={};side_stats={};held=0;minz=999
def maxat(name,n):
    if name not in stats or n>stats[name][0]:stats[name]=[round(n,7),time]
def names(p):
    d={k:p[v] for k,v in [('Pelvis','pelvis'),('Chest','chest'),('Guard','guard'),('Tip','tip'),('Pommel','pommel'),('Sword_CTRL','grip')]}
    for s,sgn in [('L',-1),('R',1)]:
        d.update({k+'.'+s:p[v][sgn] for k,v in [('UpperArm','shoulder'),('Forearm','elbow'),('Hand','wrist'),('Thigh','hip'),('Shin','knee'),('Foot','ankle'),('Toe','toe'),('Ball','support'),('Heel','heel')]})
        d['Grip_Main' if s=='R' else 'Grip_Off']=p['palm'][sgn]
    return d
ref=names(c.basic.pose(c.START));images={}
for frame in range(761):
    time=frame/2;sc.frame_set(frame)
    graph=bpy.context.evaluated_depsgraph_get();pb=vis.rig.evaluated_get(graph).pose.bones
    goal=names(c.pose(time));world={n:pb[n].head.copy() for n in goal}
    maxat('root_abs',pb['ROOT'].head.length)
    for k,v in world.items():
        maxat('IK_abs',math.dist(goal[k],xyz(v)))
        if frame==0:maxat('X300_joint_gap',math.dist(ref[k],xyz(v)))
        if prev and k.startswith(('Forearm.','Shin.','Hand.','Ball.')):maxat(k.split('.')[0]+'_step',math.dist(v,prev[k]))
    prev=world
    hits,palms=test.sample();verts=test.xyz
    if hits or palms!=['L','R']:fail.append((time,hits,palms))
    else:held+=1
    axis=(world['Tip']-world['Pommel']).normalized()
    blade_vertices=[v for n in test.groups['Sword'] for v in verts[n]]
    proj=[v.dot(axis) for v in blade_vertices]
    maxat('blade_length_abs',abs(max(proj)-min(proj)-80))
    minz=min(minz,min(v.z for v in blade_vertices))
    sole={}
    for s in 'LR':
        sole[s]=min(v.z for v in verts['Boot | outsole.'+s]);maxat('floor_penetration',max(0,-sole[s]))
        maxat('contact_height_error',abs(sole[s]-goal['Ball.'+s][2]))
        maxat('support_xy_drift',math.dist(xyz(world['Ball.'+s])[:2],goal['Ball.'+s][:2]))
        hand=pb['Hand.'+s].tail;grip=world['Grip_Main' if s=='R' else 'Grip_Off']
        maxat('grip_abs',math.dist(grip,hand));maxat('grip_projected',math.dist(project(grip),project(hand)))
        rot=pb['Sword_CTRL'].matrix.to_3x3().inverted()@(pb['Hand.'+s].head-hand)
        if not frame:side_stats[s]=rot.copy()
        maxat('wrist_sword_space_delta',math.dist(rot,side_stats[s]))
    if time in c.TIMES:
        visibility=vis.visibility(verts)
        sample[f'{time:g}']=dict(frame=frame,ms=time,yaw=signed(axis),sole=sole,
            world={n:[round(x,6) for x in xyz(v)] for n,v in world.items()},
            image={n:project(v) for n,v in world.items()},
            visible_percent={k:round(v['percent'],2) for k,v in visibility.items()})
        print(time,stats['IK_abs'],len(fail),flush=True)
report=dict(blender=bpy.app.version_string,source={str(p.relative_to(c.OUT.parent)):digest(p) for p in inputs},
    fps=sc.render.fps,markers={m.frame:m.name for m in sc.timeline_markers},samples=761,
    clean_grip_count=held,nonadjacent_pairs=test.pairs,min_sword_height=minz,
    collisions_or_grip_loss=fail,maxima_and_time_ms=stats,poses=sample)
(c.OUT/'readback.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print(stats,fail[:5],minz)
assert not fail and minz>0
for name,bound in dict(root_abs=.001,IK_abs=.15,blade_length_abs=.08,X300_joint_gap=.01,grip_abs=.05,
                        grip_projected=.05,support_xy_drift=.01,floor_penetration=.01,
                        wrist_sword_space_delta=.05,contact_height_error=.04).items():
    assert stats[name][0]<bound,(name,stats[name])
