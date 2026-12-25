"""Read both saved rigs into Blender in series. Do not edit or resave either scene."""
from pathlib import Path
import sys,json,hashlib,math,bpy
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;A=OUT.parent;X=A.parent/'horizontal-draw-v2'/'action'
sys.path.insert(0,str(A))
from check import Audit

def inspect(src,frames):
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    sc=bpy.context.scene;sc.render.threads_mode='FIXED';sc.render.threads=2
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    cam,=[o for o in sc.objects if o.type=='CAMERA' and o.name.startswith('Game')]
    audit=Audit();result=[]
    for frame in frames:
        sc.frame_set(frame);pb=rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones
        names=['ROOT','Chest','Pelvis','Grip_Main','Grip_Off','Guard','Tip','Pommel']
        names.extend(k+'.'+s for s in 'RL' for k in ['UpperArm','Forearm','Hand','Thigh','Shin','Foot','Heel','Ball','Toe'])
        pos={n:rig.matrix_world@pb[n].head for n in names}
        for s in 'LR':pos['Palm.'+s]=rig.matrix_world@pb['Hand.'+s].tail
        inverse=cam.matrix_world.inverted()
        def image(v):q=inverse@v;return [128+q.x,96-q.y]
        clashes,held=audit.sample()
        result.append(dict(t=frame*1000/sc.render.fps,held=held,clashes=clashes,
            world={k:[v.x,-v.y,v.z] for k,v in pos.items()},screen={k:image(v) for k,v in pos.items()},
            sole={s:min(v.z for v in audit.xyz['Boot | outsole.'+s]) for s in 'LR'}))
    return result
sources={'X04':X/'v04/horizontal-draw.blend','X05':X/'v05/horizontal-draw.blend','A':A/'chase.blend'}
records={k:inspect(p,range(235,301) if k!='A' else range(33)) for k,p in sources.items()}
end,start=records['X05'][-1],records['A'][0]
delta={key:{name:math.dist(v,start[key][name]) for name,v in end[key].items()} for key in ('world','screen')}
delta['sole']={s:abs(end['sole'][s]-start['sole'][s]) for s in 'LR'}
def worst(group,prefixes):return max(d for name,d in delta[group].items() if name.startswith(prefixes))
grip=('Palm','Hand','Grip');feet=('Foot','Heel','Ball','Toe')
active=records['X05']+records['A']
stats=dict(grip_3d=worst('world',grip),grip_px=worst('screen',grip),feet_3d=worst('world',feet),
    feet_px=worst('screen',feet),sole=max(delta['sole'].values()),worst_joint_3d=max(delta['world'].values()),
    worst_joint_px=max(delta['screen'].values()),clash_samples={k:sum(bool(r['clashes']) for r in seq) for k,seq in records.items()},
    active_grip_losses=sum(r['held']!=['L','R'] for r in active),
    active_palm_gap_px=max(math.dist(r['screen']['Palm.'+s],r['screen'][gr]) for r in active for s,gr in [('R','Grip_Main'),('L','Grip_Off')]))
print(stats)
summary=dict(sources={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in sources.items()},stats=stats,delta=delta,
    prefix_defects={k:{r['t']:r['clashes'] for r in seq if r['clashes']} for k,seq in records.items()},
    seam=[end,start])
(OUT/'join.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
assert stats['active_grip_losses']==0 and not any(r['clashes'] for r in active)
assert max(stats[k] for k in ['grip_3d','grip_px','feet_3d','feet_px','sole'])<.001
assert stats['worst_joint_3d']<.05 and stats['active_palm_gap_px']<.02
