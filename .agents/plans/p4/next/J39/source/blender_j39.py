"""Blender 5.2: model, bind, pose and orthographically raycast the evaluated reliefs.

Fixed camera pixel art uses exactly one centre sample and the original palette for each
ray. Volumes are separate closed columns. No reference texture, sprite transform, AA,
Eevee or GPU dependency. The .blend contains a camera, an emissive palette and an action.
"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motion import OUT,TMP,CAST,COUNT,SOCKETS,pose

ROT = Euler((math.radians(78),0,math.radians(24)),'XYZ').to_matrix().to_4x4()
FACES = ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))

def point(x,y,z): return Vector((x-31.5,31.5-y,z))

def material(rgb, palette):
    if rgb not in palette:
        def linear(x): return (x/255/12.92 if x<=10 else ((x/255+.055)/1.055)**2.4)
        mat=bpy.data.materials.new('Ink.%02x%02x%02x'%rgb)
        mat.diffuse_color=(*map(linear,rgb),1)
        mat.use_nodes=True
        nt=mat.node_tree
        nt.nodes.clear()
        emit=nt.nodes.new('ShaderNodeEmission')
        emit.inputs[0].default_value=mat.diffuse_color
        out=nt.nodes.new('ShaderNodeOutputMaterial')
        out.location.x=220
        nt.links.new(emit.outputs[0],out.inputs[0])
        palette[rgb]=mat
    return palette[rgb]

def build(tag,costume):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name=tag+' '+CAST[tag][1]
    scene.render.resolution_x=scene.render.resolution_y=64
    scene.render.resolution_percentage=100
    scene.render.fps=25
    scene.render.film_transparent=True
    scene.view_settings.view_transform='Standard'
    scene.frame_start=0
    scene.frame_end=COUNT*3-1
    scene.frame_step=3
    scene.display.shading.light='FLAT'
    scene.display.shading.color_type='MATERIAL'
    scene.display.shading.show_specular_highlight=False
    cam=bpy.data.cameras.new('Town.Orthographic')
    cam.type='ORTHO'
    cam.ortho_scale=64
    eye=bpy.data.objects.new(cam.name,cam)
    scene.collection.objects.link(eye)
    eye.matrix_world=ROT
    eye.location=ROT @ Vector((0,0,128))
    scene.camera=eye
    rig=bpy.data.objects.new('Resident.'+tag,bpy.data.armatures.new('Town.Sockets'))
    scene.collection.objects.link(rig)
    rig.matrix_world=ROT
    rig.show_in_front=True
    rig.data.display_type='STICK'
    rig['costume']=tag
    rig['world_foot']=CAST[tag][2:4]
    rig['frame_ms']=120
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bones=rig.data.edit_bones
    root=bones.new('root')
    root.head=(0,-26,0)
    root.tail=(0,-20,0)
    root.use_deform=False
    for item in costume:
        name=item['bone']
        if name in bones: continue
        z=sum(row['depth'] for row in costume if row['bone']==name)/sum(row['bone']==name for row in costume)
        bone=bones.new(name)
        bone.head=point(*item['pivot'],z)
        bone.tail=bone.head+Vector((0,5,0))
        bone.parent=root
    bpy.ops.object.mode_set(mode='POSE')
    for f in range(COUNT+1):
        for name,(x,y,roll,yaw,dz) in pose(tag,f).items():
            pb=rig.pose.bones[name]
            pb.rotation_mode='XYZ'
            pb.location=(x,-y,dz)
            pb.rotation_euler=(0,math.radians(yaw),-math.radians(roll))
            pb.keyframe_insert('location',frame=f*3,group=name)
            pb.keyframe_insert('rotation_euler',frame=f*3,group=name)
    action=rig.animation_data.action
    action.name='Idle.'+tag+'.'+CAST[tag][4]
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:key.interpolation='CONSTANT'
    bpy.ops.object.mode_set(mode='OBJECT')
    palette={}
    parts=[]
    collection=bpy.data.collections.new('Costume.'+tag)
    scene.collection.children.link(collection)
    for item in costume:
        mesh=bpy.data.meshes.new(item['slot'])
        vs=[];fs=[];ids=[];inks={}
        for x,y,h,r,g,b in item['cells']:
            c=(r,g,b)
            if c not in inks:
                inks[c]=len(inks)
                mesh.materials.append(material(c,palette))
            base=len(vs)
            for z in (item['depth']-h,item['depth']+h):
                for u,v in ((0,0),(1,0),(1,1),(0,1)):
                    vs.append((x+u-32,31-y+v,z))
            fs.extend(tuple(base+i for i in face) for face in FACES)
            ids.extend([inks[c]]*6)
        mesh.from_pydata(vs,[],fs)
        mesh.polygons.foreach_set('material_index',ids)
        mesh.update()
        obj=bpy.data.objects.new(tag+'.'+item['slot'],mesh)
        collection.objects.link(obj)
        obj.parent=rig
        group=obj.vertex_groups.new(name=item['bone'])
        group.add(list(range(len(vs))),1.0,'REPLACE')
        mod=obj.modifiers.new('One rigid bone','ARMATURE')
        mod.object=rig
        parts.append((item,obj))
    for area in bpy.context.screen.areas if bpy.context.screen else []:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.region_3d.view_perspective='CAMERA'
            view.shading.light='FLAT'
            view.shading.color_type='MATERIAL'
            view.overlay.show_overlays=False
    scene.frame_set(0)
    (OUT/'models').mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'models'/f'{tag}.blend'),compress=True)
    return scene,rig,parts

def render(tag,scene,rig,parts):
    samples=[]
    for f in range(COUNT+1):
        scene.frame_set(3*f)
        dg=bpy.context.evaluated_depsgraph_get()
        eye=scene.camera.matrix_world.inverted()
        # use evaluated Blender vertices and material indices, including the sides
        frame={'frame':f,'sockets':{},'coverage':{}}
        for item,obj in parts:
            slot=item['slot']
            actual=obj.evaluated_get(dg)
            camera=eye @ actual.matrix_world
            me=actual.data
            pos=[camera @ v.co for v in me.vertices]
            faces=[tuple(p.vertices) for p in me.polygons]
            tree=BVHTree.FromPolygons(pos,faces)
            rgba=[bytes.fromhex(m.name[4:]+'ff') for m in me.materials]
            raw=bytearray(64*64*4)
            hits=0
            for y in range(64):
                for x in range(64):
                    loc,_,index,dist=tree.ray_cast((x-31.5,31.5-y,0),(0,0,-1))
                    if loc is None:continue
                    hits+=1
                    p=(64*y+x)*4
                    raw[p:p+4]=rgba[me.polygons[index].material_index]
            frame['coverage'][slot]=hits
            (TMP/tag/f'{f:02}-{slot}.rgba').write_bytes(raw)
            for socket,(s,x,y) in SOCKETS[tag].items():
                if s!=slot:continue
                bone=rig.pose.bones[item['bone']]
                projected=camera @ bone.matrix @ bone.bone.matrix_local.inverted() @ point(x,y,item['depth'])
                frame['sockets'][socket]=[round(projected.x+31.5,3),round(31.5-projected.y,3)]
        samples.append(frame)
    (TMP/tag/'evaluated.json').write_text(json.dumps(samples,indent=1),encoding='utf8')
    print(f'{tag}: {len(parts)} volumes; {len(samples)} orthographic samples including closure',flush=True)

if __name__=='__main__':
    for tag in sys.argv[sys.argv.index('--')+1:] or CAST:
        costume=json.loads((TMP/tag/'costume.json').read_text(encoding='utf8'))
        render(tag,*build(tag,costume))
