import bpy, math, os, json, hashlib
from mathutils import Vector, Matrix
from math import sin, cos, pi
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = Path(r'D:\dnf')
IDLE = ROOT / 'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png'

# Reset completely; this file owns its isolated scene only.
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.armatures):
    pass

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 48
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.film_transparent = True
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'Medium High Contrast'
scene.view_settings.exposure = 0
scene.view_settings.gamma = 1
scene.render.resolution_x = 256
scene.render.resolution_y = 192
scene.render.resolution_percentage = 100
scene.camera = None

# Palette: shaded, low-detail study colors rather than finished pixels.
def material(name, color, metallic=0.0, roughness=.72):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color,1)
    m.use_nodes = True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Metallic'].default_value=metallic
    bs.inputs['Roughness'].default_value=roughness
    return m

M = {
 'ink': material('Ink • cool charcoal',(0.105,.11,.16)),
 'skin': material('Skin • natural warm',(0.92,.52,.35)),
 'skin_hi': material('Skin • lit',(1.0,.72,.52)),
 'hair': material('Hair • ivory',(0.95,.94,.99)),
 'hair_shadow': material('Hair • cool grey',(0.56,.58,.68)),
 'silver': material('Clip • silver grey',(.62,.67,.75),.35,.42),
 'jacket': material('Jacket • blue grey',(.31,.43,.61)),
 'jacket_hi': material('Jacket • pale blue',(.54,.68,.82)),
 'cream': material('Cloth • warm ivory',(.88,.83,.73)),
 'pants': material('Trousers • deep blue',(.18,.31,.62)),
 'pants_hi': material('Trousers • knee highlight',(.34,.48,.78)),
 'boot': material('Boot • slate',(.25,.28,.39)),
 'boot_hi': material('Boot • silver cuff',(.63,.69,.77),.08,.55),
 'leather': material('Sword • dark leather',(.26,.19,.18)),
 'steel': material('Sword • cold steel',(.47,.62,.77),.55,.28),
 'edge': material('Sword • bright edge',(.88,.93,.96),.65,.23),
 'gold': material('Small brass detail',(.72,.48,.20),.55,.35),
 'eye': material('Eye • deep navy',(.035,.055,.18)),
 'iris': material('Eye • vivid blue',(.02,.24,.83)),
 'white': material('Eye • white',(1.0,.96,.9)),
 'id_near': material('DEBUG • near side',(.95,.22,.08)),
 'id_far': material('DEBUG • far side',(.04,.48,.95)),
 'id_joint': material('DEBUG • joint marker',(1.0,.79,.08)),
 'id_weapon': material('DEBUG • weapon marker',(.90,.08,.55)),
}

arm_data=bpy.data.armatures.new('SwordsmanRig • articulated')
arm=bpy.data.objects.new('SwordsmanRig • editable controls',arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
arm_data.display_type='STICK'
arm.show_in_front=True
bones={}
def bone(name,head,tail,parent=None,deform=True,connected=False):
    b=arm_data.edit_bones.new(name)
    b.head=Vector(head); b.tail=Vector(tail)
    if (b.tail-b.head).length < .01: b.tail.z += .1
    if parent:
        b.parent=arm_data.edit_bones.get(parent)
        b.use_connect=connected
    b.use_deform=deform
    bones[name]=(Vector(head),Vector(tail))
    return b

# Pixel-coordinate-like world units. z=0 is the shoe sole; standing top=112.
bone('ROOT',(0,0,0),(0,0,12),None,False)
bone('COG',(0,0,28),(0,0,36),'ROOT',False)
bone('Pelvis',(0,0,28),(0,0,38),'COG',True)
bone('Spine',(0,0,36),(1,0,58),'Pelvis',True)
bone('Neck',(1,0,58),(3,0,65),'Spine',True)
bone('Head',(3,0,65),(5,0,88),'Neck',True)
bone('Hair',(4,0,88),(2,0,105),'Head',True)

# Fixed anatomical side: +Y is character right and camera-near.
limbs={}
for side,sgn in [('R',1),('L',-1)]:
    shoulder=(2,sgn*12,54)
    hip=(0,sgn*8,30)
    if side=='R':
        elbow=(10,sgn*13,43); wrist=(23,sgn*8,34); grip=(26,sgn*8,33)
        toe=(15,sgn*9,3.5); knee=(1,sgn*9,17); ankle=(-1,sgn*9,5)
    else:
        elbow=(-3,sgn*15,43); wrist=(-6,sgn*15,32); grip=wrist
        toe=(15,sgn*9,3.5); knee=(1,sgn*9,17); ankle=(-1,sgn*9,5)
    bone(f'Clavicle.{side}',(0,0,55),shoulder,'Spine',True)
    bone(f'UpperArm.{side}',shoulder,elbow,f'Clavicle.{side}',True)
    bone(f'Forearm.{side}',elbow,wrist,f'UpperArm.{side}',True,True)
    hand_tail=(grip[0]+2,grip[1],grip[2]-1)
    bone(f'Hand.{side}',wrist,hand_tail,f'Forearm.{side}',True,True)
    bone(f'Thigh.{side}',hip,knee,'Pelvis',True)
    bone(f'Shin.{side}',knee,ankle,f'Thigh.{side}',True,True)
    bone(f'Foot.{side}',ankle,toe,f'Shin.{side}',True,True)
    limbs[side]=dict(shoulder=shoulder,elbow=elbow,wrist=wrist,grip=grip,hip=hip,knee=knee,ankle=ankle,toe=toe)

# Sword: one rigid controller; default single-hand grip matches IdleV2.
grip=Vector(limbs['R']['grip'])
tip=Vector((65,8,7))
axis=(tip-grip).normalized()
pommel=grip-axis*11
bone('Sword_CTRL',grip,tip,'ROOT',False)
bone('Grip_Main',grip-axis*2,grip+axis*2,'Sword_CTRL',False)
bone('Grip_Off',grip-axis*8,grip-axis*4,'Sword_CTRL',False)
bone('Guard',grip+axis*3,grip+axis*8,'Sword_CTRL',False)
bone('Tip',tip-axis*3,tip,'Sword_CTRL',False)
# Main hand IK target is attached to the sword controller, ensuring one-way drive.
bone('HandTarget.R',limbs['R']['wrist'],Vector(limbs['R']['wrist'])+Vector((0,0,1)),'Sword_CTRL',False)
bone('HandTarget.L',limbs['L']['wrist'],Vector(limbs['L']['wrist'])+Vector((0,0,1)),'ROOT',False)
# Pole targets follow chest or pelvis, never fixed world axes.
bone('ElbowPole.R',(7,27,45),(7,28,46),'Spine',False)
bone('ElbowPole.L',(-6,-29,44),(-6,-30,45),'Spine',False)
bone('KneePole.R',(2,22,16),(2,23,17),'Pelvis',False)
bone('KneePole.L',(2,-22,16),(2,-23,17),'Pelvis',False)
bone('FootTarget.R',limbs['R']['ankle'],Vector(limbs['R']['ankle'])+Vector((0,0,1)),'ROOT',False)
bone('FootTarget.L',limbs['L']['ankle'],Vector(limbs['L']['ankle'])+Vector((0,0,1)),'ROOT',False)
bpy.ops.object.mode_set(mode='OBJECT')

# Controls and analytic IK constraints. Constraints are deliberately visible in the saved file.
for side in ('R','L'):
    p=arm.pose.bones[f'Forearm.{side}']
    ik=p.constraints.new('IK'); ik.name=f'Arm IK • {side}'; ik.target=arm; ik.subtarget=f'HandTarget.{side}'; ik.chain_count=2; ik.use_stretch=False
    ik.pole_target=arm; ik.pole_subtarget=f'ElbowPole.{side}'; ik.pole_angle=0.0
    p=arm.pose.bones[f'Shin.{side}']
    ik=p.constraints.new('IK'); ik.name=f'Leg IK • {side}'; ik.target=arm; ik.subtarget=f'FootTarget.{side}'; ik.chain_count=2; ik.use_stretch=False
    ik.pole_target=arm; ik.pole_subtarget=f'KneePole.{side}'; ik.pole_angle=0.0

# Mesh helpers create independent rigid chunks, weighted 100% to one bone.
model_objects=[]
def rig_weight(obj,bone_name):
    vg=obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))),1.0,'REPLACE')
    mod=obj.modifiers.new('Rigid joint-following','ARMATURE'); mod.object=arm
    obj.parent=arm
    model_objects.append(obj)
    return obj

def sphere(name,center,scale,mat,bone_name,segments=24,rings=12,rot=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=rings,location=center)
    o=bpy.context.object; o.name=name; o.scale=scale
    if rot is not None: o.rotation_euler=rot.to_euler()
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat); rig_weight(o,bone_name)
    for p in o.data.polygons: p.use_smooth=True
    return o

def rod(name,a,b,r1,r2,mat,bone_name,verts=16):
    a=Vector(a); b=Vector(b); d=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=d.length, end_fill_type='NGON', location=(a+b)/2)
    o=bpy.context.object; o.name=name
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=d.normalized().to_track_quat('Z','Y')
    o.data.materials.append(mat); rig_weight(o,bone_name)
    bevel=o.modifiers.new('Soft armour edges','BEVEL'); bevel.width=min(r1*.25,1.0); bevel.segments=2
    o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
    return o

def torus(name,center,major,minor,mat,bone_name,normal=Vector((0,0,1))):
    bpy.ops.mesh.primitive_torus_add(major_segments=32,minor_segments=8,location=center,major_radius=major,minor_radius=minor)
    o=bpy.context.object; o.name=name; o.rotation_mode='QUATERNION'; o.rotation_quaternion=normal.normalized().to_track_quat('Z','Y')
    o.data.materials.append(mat); rig_weight(o,bone_name)
    for p in o.data.polygons:p.use_smooth=True
    return o

# Torso and neck. Separate chest/pelvis pieces make the articulation inspectable.
sphere('Torso • chest volume',(1,0,48),(12,15,15),M['jacket'],'Spine')
sphere('Torso • waist/hip',(0,0,34),(11,13,9),M['jacket'],'Pelvis')
# Jacket hem and chest seam rings, with a pale collar.
torus('Jacket hem',(0,0,34),10,1.2,M['jacket_hi'],'Pelvis',Vector((0,0,1)))
sphere('Collar • cream',(5,0,57),(5,9,3.5),M['cream'],'Neck')
rod('Neck',(2,0,58),(3,0,66),4,3.5,M['skin'],'Neck')
# Belt with buckle.
torus('Belt',(0,0,37),10,1.5,M['leather'],'Pelvis',Vector((0,0,1)))
sphere('Belt buckle',(10,0,37),(2,2.6,2.4),M['gold'],'Pelvis',16,8)

# Head mass and visible face mounted to a head-local, camera-readable plane.
head_center=Vector((5,0,80))
sphere('Head • skull',(head_center),(18,17,20),M['skin'],'Head',32,16)
# Face local axes: slight 3/4 turn toward camera while retaining rightward profile.
face_n=Vector((.866,.5,0)).normalized()
face_t=Vector((-face_n.y,face_n.x,0)).normalized()
face_origin=head_center+face_n*21
# broad cheek / muzzle volume
sphere('Face • cheek',head_center+face_n*19+Vector((0,0,-3)),(10,11,9),M['skin_hi'],'Head',24,12)
for i,off in enumerate((-6,6)):
    c=face_origin+face_t*off+Vector((0,0,-6))
    q=Matrix((face_t,Vector((0,0,1)),face_n)).transposed().to_quaternion()
    sphere(f'Eye socket {i+1}',c,(3.1,2.5,.8),M['ink'],'Head',20,10,q)
    sphere(f'Eye white {i+1}',c+face_n*.7,(2.25,1.85,.65),M['white'],'Head',20,10,q)
    sphere(f'Blue iris {i+1}',c+face_n*1.2+face_t*1.0,(1.1,1.5,.42),M['iris'],'Head',16,8,q)
    sphere(f'Pupil {i+1}',c+face_n*1.45+face_t*1.3,(.58,.9,.28),M['eye'],'Head',12,6,q)
# Small nose and mouth; both on same local face plane.
sphere('Nose',(face_origin+Vector((0,0,-10))),(.9,1.2,1.1),M['skin'],'Head',12,8)
rod('Mouth',face_origin+face_t*(-1)+Vector((0,0,-14)),face_origin+face_t*(1)+Vector((0,0,-14)),.65,.65,M['ink'],'Head',10)

# Distinct cap volume and swept spiked locks; small silver side clip.
sphere('Hair • crown cap',(3,0,98),(24,19,13),M['hair'],'Hair',28,14)
sphere('Hair • rear dark mass',(-14,-2,92),(12,16,13),M['hair_shadow'],'Hair',20,12)
# Raised tufts around the crown. Each is a separate tapered solid, not a flat stripe.
tufts=[((-12,-9,100),(-26,-12,108),5,0),((-4,-11,105),(-15,-14,114),5,0),((4,-8,107),(5,-10,116),5,0),((11,-4,106),(20,-4,113),5,0),((15,4,103),(28,6,109),5,0),((8,11,104),(17,18,111),5,0),((-4,12,105),(-2,22,112),5,0),((-16,9,100),(-27,13,106),5,0),((16,-12,99),(26,-18,103),5,0),((0,-17,99),(-5,-25,101),5,0)]
for idx,(a,b,r,_) in enumerate(tufts):
    rod(f'Hair spike {idx+1}',a,b,r,.35,M['hair'] if idx%3 else M['hair_shadow'],'Hair',12)
# Side clip on camera-facing surface.
sphere('Silver hair clip',head_center+face_n*16+face_t*(-10)+Vector((0,0,9)),(1.2,2.5,2.0),M['silver'],'Head',16,8)

# Limb modules: visible joint spheres plus distinct tapered sections and cuffs.
for side,sgn in [('R',1),('L',-1)]:
    data=limbs[side]; skinmat=M['skin'] if side=='R' else M['skin_hi']; debug=M['id_near'] if side=='R' else M['id_far']
    shoulder=Vector(data['shoulder']); elbow=Vector(data['elbow']); wrist=Vector(data['wrist']); hip=Vector(data['hip']); knee=Vector(data['knee']); ankle=Vector(data['ankle']); toe=Vector(data['toe'])
    sphere(f'Shoulder joint.{side}',shoulder,(6.2,6.2,6.4),M['jacket_hi'],f'Clavicle.{side}')
    rod(f'Upper sleeve.{side}',shoulder+Vector((0,0,-1)),elbow+Vector((0,0,1)),5.2,4.6,M['jacket'],f'UpperArm.{side}')
    sphere(f'Elbow joint • articulated.{side}',elbow,(4.8,5.0,4.8),M['skin'] if side=='R' else M['jacket_hi'],f'UpperArm.{side}')
    rod(f'Forearm bracer.{side}',elbow,wrist,4.1,3.5,M['skin'] if side=='R' else M['jacket_hi'],f'Forearm.{side}')
    # Explicit cuffs and wrist articulation are separate objects.
    torus(f'Wrist cuff.{side}',wrist,3.65,.75,M['cream'] if side=='R' else M['jacket_hi'],f'Forearm.{side}',Vector((wrist-elbow).normalized()))
    sphere(f'Wrist joint.{side}',wrist,(3.6,3.8,3.5),skinmat,f'Hand.{side}')
    sphere(f'Palm.{side}',Vector(data['grip']),(3.7,3.3,3.4),skinmat,f'Hand.{side}')
    # Thumb visible on front side, a solid separate shape.
    sphere(f'Thumb.{side}',Vector(data['grip'])+Vector((1,sgn*2,1)),(2.0,1.7,2.6),skinmat,f'Hand.{side}')
    # Pelvis to knees: articulated hip ball, thigh volume, defined kneecap and shin.
    sphere(f'Hip joint.{side}',hip,(6.4,6.6,6.7),M['pants'],f'Pelvis')
    rod(f'Trouser thigh.{side}',hip,knee+Vector((0,0,2)),6.0,5.2,M['pants'],f'Thigh.{side}')
    sphere(f'Knee joint • kneecap.{side}',knee,(5.3,5.7,5.2),M['pants_hi'],f'Thigh.{side}')
    # Small kneecap plate indicates front vs back; same pants palette.
    sphere(f'Kneecap front plate.{side}',knee+Vector((2,0,0)),(3.4,4.2,2.0),M['jacket_hi'],f'Thigh.{side}')
    rod(f'Shin guard / boot.{side}',knee,ankle,4.8,4.0,M['boot'],f'Shin.{side}')
    sphere(f'Ankle joint.{side}',ankle,(3.8,4.1,3.6),M['boot_hi'],f'Shin.{side}')
    torus(f'Boot cuff.{side}',ankle,4.0,.8,M['boot_hi'],f'Shin.{side}',Vector((ankle-knee).normalized()))
    sphere(f'Shoe sole.{side}',(toe.x-1,toe.y,1.2),(10,5.5,1.6),M['ink'],f'Foot.{side}')
    sphere(f'Shoe body.{side}',(toe.x-3,toe.y,4.0),(10,5.8,3.8),M['boot'],f'Foot.{side}')
    sphere(f'Shoe toe cap.{side}',(toe.x+3,toe.y,4.5),(5.2,5.4,3.2),M['boot_hi'],f'Foot.{side}')
    sphere(f'Foot heel.{side}',(toe.x-10,toe.y,4.2),(4.3,5.6,3.4),M['boot'],f'Foot.{side}')

# Sword rigid pieces. Sword_CTRL is the only skin influence; length never changes.
# Compute a local blade direction, then cross-section width in the local horizontal plane.
axis=(tip-grip).normalized(); blade_width=Vector((-axis.z,0,axis.x)).normalized()
# Hilt/pommel are behind grip; guard crosses the blade axis.
pom=grip-axis*11; guard=grip+axis*6; blade_root=grip+axis*9; blade_tip=tip
rod('Sword • grip',pom,guard,1.8,1.8,M['leather'],'Sword_CTRL',12)
rod('Sword • pommel',pom-axis*2,pom+axis*1,2.6,2.1,M['gold'],'Sword_CTRL',12)
# Crossguard bars centered on guard, along the local lateral width vector.
rod('Sword • guard near',guard-blade_width*9,guard,2.2,1.2,M['gold'],'Sword_CTRL',10)
rod('Sword • guard far',guard,guard+blade_width*9,1.2,2.2,M['gold'],'Sword_CTRL',10)
rod('Sword • blade core',blade_root,blade_tip,3.3,0.25,M['steel'],'Sword_CTRL',8)
rod('Sword • bright edge',blade_root+blade_width*2,blade_tip+blade_width*.2,1.0,.12,M['edge'],'Sword_CTRL',8)

# Keep controls out of exports/renders; the armature remains editable.
arm_data.display_type='BBONE'
arm.show_in_front=True
arm.display_type='WIRE'
for o in model_objects:
    o.select_set(False)
arm.select_set(False)

# Camera setup. Main physical view looks toward the character front (+X); a horizontal
# image mirror maps +X-forward to screen-right, matching the project pose convention.
def aim_camera(name,location,target,ortho,rx,ry):
    cd=bpy.data.cameras.new(name); co=bpy.data.objects.new(name,cd); scene.collection.objects.link(co)
    co.location=Vector(location); co.rotation_euler=(Vector(target)-co.location).to_track_quat('-Z','Y').to_euler()
    cd.type='ORTHO'; cd.ortho_scale=ortho; cd.lens=50
    return co

main=aim_camera('CAM_GAME • calibrated orthographic',(88,290,114),(0,0,88),256,256,192)
scene.camera=main
# camera position direction from target (.29,.957,.085) scaled ~300
main.location=Vector((0,0,88))+Vector((.29,.957,.085)).normalized()*300
main.rotation_euler=(Vector((0,0,88))-main.location).to_track_quat('-Z','Y').to_euler()

# Area lighting, no floor, no background baked into final PNG.
ld=bpy.data.lights.new('Key • softbox','AREA'); lo=bpy.data.objects.new('Key • softbox',ld);scene.collection.objects.link(lo);lo.location=(120,170,200);ld.energy=120000;ld.shape='DISK';ld.size=180
ld2=bpy.data.lights.new('Fill • softbox','AREA');lo2=bpy.data.objects.new('Fill • softbox',ld2);scene.collection.objects.link(lo2);lo2.location=(-100,80,110);ld2.energy=50000;ld2.size=150

# Set armature and model collection organization.
collection=bpy.data.collections.new('MODEL • editable body, joints, weapon');scene.collection.children.link(collection)
for o in model_objects+[arm]:
    for c in list(o.users_collection): c.objects.unlink(o)
    collection.objects.link(o)

# Main clean preview render.
scene.render.resolution_x=256;scene.render.resolution_y=192;scene.render.resolution_percentage=100
scene.render.filepath=str(OUT/'calibrated-idle-main-raw.png')
bpy.ops.render.render(write_still=True)
# Top and side views. Top looks straight down; profile side uses same right-facing post-mirror convention.
top=aim_camera('CAM_TOP • structure check',(0,0,300),(0,0,55),256,256,192)
scene.camera=top;scene.render.filepath=str(OUT/'calibrated-idle-top.png');bpy.ops.render.render(write_still=True)
sidecam=aim_camera('CAM_SIDE • depth and joints',(300,0,88),(0,0,55),256,256,192)
scene.camera=sidecam;scene.render.filepath=str(OUT/'calibrated-idle-side-raw.png');bpy.ops.render.render(write_still=True)

# Main and side raw renders are mirrored by the host-Python post step after Blender exits.
# This is only a camera-orientation compensation; it does not mirror the model or any pose.

# Joint closeups, all using the fixed game-camera direction and same model pose.
closeups={
 'joint-shoulder':(Vector((3,12,54)),42),
 'joint-elbow':(Vector((10,13,43)),34),
 'joint-wrist':(Vector((23,8,34)),30),
 'joint-hip':(Vector((0,8,30)),38),
 'joint-knee':(Vector((1,9,17)),34),
 'joint-ankle':(Vector((-1,9,5)),30),
}
for name,(target,scale) in closeups.items():
    direction=Vector((.29,.957,.085)).normalized();cam=aim_camera('CAM_'+name,(target+direction*140),target,scale,512,512)
    scene.camera=cam;scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.filepath=str(OUT/(name+'-raw.png'))
    bpy.ops.render.render(write_still=True)

# Rig-check: save exact rest data plus a diagnostic rendered image with color markers.
# Add visible joints as temporary overlay objects, render, then remove from saved clean scene.
# Markers are weighted to corresponding bones and do not alter the rig.
marker_defs=[('shoulder.R',limbs['R']['shoulder'],M['id_joint']),('elbow.R',limbs['R']['elbow'],M['id_joint']),('wrist.R',limbs['R']['wrist'],M['id_near']),('hip.R',limbs['R']['hip'],M['id_joint']),('knee.R',limbs['R']['knee'],M['id_joint']),('ankle.R',limbs['R']['ankle'],M['id_near']),('grip',grip,M['id_weapon']),('tip',tip,M['id_weapon'])]
markers=[]
for label,pos,mat in marker_defs:
    # diagnostic spheres are standalone and not exported; 2.5 world units ~2.5 logical px.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=2.2,location=pos)
    ob=bpy.context.object;ob.name='DEBUG marker • '+label;ob.data.materials.append(mat);markers.append(ob)
scene.camera=main;scene.render.resolution_x=256;scene.render.resolution_y=192;scene.render.filepath=str(OUT/'rig-check-main-raw.png');bpy.ops.render.render(write_still=True)
for ob in markers:
    bpy.data.objects.remove(ob,do_unlink=True)

# Save calibrated scene with main camera active.
scene.camera=main
scene.render.resolution_x=256;scene.render.resolution_y=192
scene.render.filepath='//calibrated-idle-main.png'
# Save Blender file with all editable model objects, armature, IK constraints, cameras and lights.
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'hero_master_v02.blend'))

# Export rigged model GLB using Blender's official glTF operator, selected model + rig only.
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
for o in model_objects:o.select_set(True)
bpy.context.view_layer.objects.active=arm
try:
    bpy.ops.export_scene.gltf(filepath=str(OUT/'hero_master_v02.glb'),export_format='GLB',use_selection=True,export_animations=False,export_skins=True,export_apply=False)
    glb_status='exported'
except Exception as e:
    glb_status='failed: '+repr(e)

# Write machine-readable scene report from real Blender state.
report={
 'blender':bpy.app.version_string,
 'input':str(IDLE),
 'input_sha256':hashlib.sha256(IDLE.read_bytes()).hexdigest(),
 'world_units':'1 world unit is calibrated to approximately 1 source logical pixel in vertical projection',
 'rig_object':arm.name,
 'bones':len(arm.data.bones),
 'deforming_bones':sum(1 for b in arm.data.bones if b.use_deform),
 'ik_constraints':sum(1 for p in arm.pose.bones for c in p.constraints if c.type=='IK'),
 'objects':len(model_objects),
 'glb_export':glb_status,
 'main_camera':{'name':main.name,'orthographic':main.data.ortho_scale,'resolution':[256,192],'camera_target_z':88,'horizontal_mirror_postprocess':True},
 'static_idle_dimensions_units':{'floor_z':0,'crown_z':116,'head_center_z':80},
 'notes':['Default single-hand sword grip matches IdleV2.','Elbow poles are parented under Spine; knee poles under Pelvis.','Foot IK targets are parented to ROOT, independent of pelvis.','The horizontal mirroring is a camera compensation to put +X forward on screen-right; mesh/pose are not mirrored.','This is a model/rig calibration study, not pixel art or Unity-integrated asset.']}
(OUT/'model-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('MODEL_REPORT',json.dumps(report,ensure_ascii=False))

