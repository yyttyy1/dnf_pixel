"""Read exported artifacts in a new Blender process. No shared state from build.py."""
from pathlib import Path
import bpy, json, struct, math, hashlib
from mathutils import Vector, Matrix, Quaternion
from bpy_extras.object_utils import world_to_camera_view

base=Path(__file__).resolve().parent
cal=json.loads((base/'calibration.json').read_text(encoding='utf-8'))
def hashed(name):return hashlib.sha256((base/name).read_bytes()).hexdigest()
result={'status':'PASS','blender':bpy.app.version_string,'script_sha256':hashed('build.py'),'check_sha256':hashed('check.py')}
def world(pt):
    x,y,z=pt
    return Vector((x,-y,z))

def check_weights(meshes,rig):
    assert len(meshes)==len(cal['meshes'])==140
    assert {o.name for o in meshes}==set(cal['meshes'])
    vertices=0
    for o in meshes:
        driver,section=cal['meshes'][o.name]
        assert (o.get('driver'),o.get('section'))==(driver,section),o.name
        assert o.parent==rig and rig.data.bones[driver].use_deform,o.name
        mod,=[m for m in o.modifiers if m.type=='ARMATURE']
        assert mod.object==rig and mod.use_vertex_groups and mod.show_viewport and mod.show_render,o.name
        assert len(o.data.vertices)>0
        for v in o.data.vertices:
            link,=[g for g in v.groups if g.weight!=0]
            assert o.vertex_groups[link.group].name==driver and abs(link.weight-1)<1e-6,(o.name,v.index)
        vertices+=len(o.data.vertices)
    return vertices

def inspect(scene,key,glb=False):
    rigs=[ob for ob in scene.objects if ob.type=='ARMATURE'];assert len(rigs)==1
    rig=rigs[0];pb=rig.pose.bones
    all_meshes=[ob for ob in scene.objects if ob.type=='MESH']
    helpers=[];meshes=[]
    for ob in all_meshes:
        users=[p.name for p in pb if p.custom_shape==ob]
        if not users:
            meshes.append(ob)
            continue
        # Blender's glTF importer may create a shared display object. Reject an
        # apparent helper if it is exported geometry, skinned, or visible.
        assert glb and ob.name not in cal['meshes'] and not ob.vertex_groups and not ob.modifiers
        assert ob.users_collection and all(c.hide_render and c.hide_viewport for c in ob.users_collection)
        helpers.append(dict(name=ob.name,custom_shape_users=users,hidden_collections=[c.name for c in ob.users_collection]))
    vertices=check_weights(meshes,rig)
    assert len(pb)==len(cal['bones'])==42
    assert {p.name:p.parent.name if p.parent else None for p in pb}=={n:b['parent'] for n,b in cal['bones'].items()}
    bpy.context.view_layer.update()
    def loc(n,tail=False):
        pt=pb[n].tail if tail else pb[n].head
        return rig.matrix_world@pt
    iks=[c for p in pb for c in p.constraints if c.type=='IK']
    if glb:
        assert not iks
    else:
        assert len(iks)==4 and all(c.chain_count==2 and not c.use_stretch and c.is_valid and c.target==rig and c.pole_target==rig for c in iks)
        for bone,ref in cal['ik'].items():
            c,=[m for m in pb[bone].constraints if m.type=='IK']
            assert (c.subtarget,c.pole_subtarget)==(ref['target'],ref['pole'])
    for s in ('R','L'):
        assert pb['ElbowPole.'+s].parent.name=='Chest' and pb['KneePole.'+s].parent.name=='Pelvis'
        assert pb['FootTarget.'+s].parent.name=='ROOT'
        for b,v in [('UpperArm',18),('Forearm',18),('Thigh',18),('Shin',17)]:
            assert abs(pb[b+'.'+s].length-v)<.001
    anchors={};display_lengths={}
    for label,ref in cal[key]['world'].items():
        root=label.split('.')[0]
        name=dict(shoulder='UpperArm',elbow='Forearm',wrist='Hand',hand='Hand',hip='Thigh',knee='Shin',ankle='Foot',heel='Heel',ball='Ball',toe='Toe').get(root,root)+label[len(root):]
        pt=loc(name,root=='hand')
        if glb and root=='hand':
            # glTF stores the joint transform, not the end of a leaf bone.
            # Use the imported hand direction and the native wrist-to-grip length.
            display_lengths[name]=(pt-loc(name)).length
            pt=loc(name)+(pt-loc(name)).normalized()*cal['bones'][name]['length']
        anchors[label]=pt
    max_err=max((pt-world(cal[key]['world'][label])).length for label,pt in anchors.items())
    assert max_err<.002,max_err
    grips={s:(anchors['hand.'+s]-loc(point)).length for s,point in [('R','Grip_Main'),('L','Grip_Off')] if s=='R' or key=='low'}
    assert max(grips.values())<.01
    graph=bpy.context.evaluated_depsgraph_get()
    def points(ob):
        ev=ob.evaluated_get(graph)
        return [ev.matrix_world@v.co for v in ev.data.vertices]
    blade=[p for ob in meshes if ob['driver']=='Sword_CTRL' for p in points(ob)]
    axis=(loc('Tip')-loc('Pommel')).normalized()
    extents=[(p-loc('Pommel')).dot(axis) for p in blade]
    assert abs(min(extents))<.001 and abs(max(extents)-80)<.001
    for n,t in [('Grip_Off',6),('Sword_CTRL',10),('Grip_Main',14),('Guard',19),('Tip',80)]:
        assert (loc(n)-loc('Pommel')-axis*t).length<.001,n
    soles={s:points(scene.objects['Boot | outsole.'+s]) for s in ('R','L')}
    floor={s:min(v.z for v in vv) for s,vv in soles.items()}
    assert all(abs(z)<.001 for z in floor.values()) and min(v.z for v in blade)>0
    stats=dict(joints=len(pb),meshes=len(meshes),scene_meshes=len(all_meshes),display_helpers=helpers,
               rigid_vertices=vertices,ik=len(iks),anchors_checked=len(anchors),reopen_error=max_err,
               grip_errors=grips,grip_distance=(loc('Grip_Main')-loc('Grip_Off')).length,
               sword_mesh_length=max(extents)-min(extents),sword_min_z=min(v.z for v in blade),sole_min_z=floor)
    if glb:
        stats['leaf_display_lengths']=display_lengths
        stats['bind_head_max_error']=max((loc(n)-world(b['head'])).length for n,b in cal['bones'].items())
        assert stats['bind_head_max_error']<.001
        return stats
    def xy(n):
        q=world_to_camera_view(scene,scene.camera,loc(n));return q.x*256,(1-q.y)*192
    a,b=xy('Tip'),xy('Guard')
    angle=math.degrees(math.atan2(b[1]-a[1],a[0]-b[0]))
    if key=='low':assert abs(angle)<.001
    stats['screen_angle_deg']=angle
    if key=='idle':
        def ref_y(pt):return (1-world_to_camera_view(scene,scene.camera,pt).y)*192-64
        stats['idle_reference_y']={s:max(map(ref_y,vv)) for s,vv in soles.items()}
        stats['idle_reference_y']['Tip']=a[1]-64
    return stats
for key,name in [('idle','hero-master-v03.blend'),('low','low-finish-v03.blend')]:
    bpy.ops.wm.open_mainfile(filepath=str(base/name),load_ui=False)
    result[key]=dict(sha256=hashed(name),**inspect(bpy.context.scene,key))
name='hero-master-v03.glb';data=(base/name).read_bytes()
magic,version,size,n,tag=struct.unpack_from('<4sIII4s',data)
assert (magic,version,size,tag)==(b'glTF',2,len(data),b'JSON')
g=json.loads(data[20:20+n]);skin,=g['skins']
assert len(skin['joints'])==g['accessors'][skin['inverseBindMatrices']]['count']==42
assert len(g['materials'])>20 and not g.get('animations')
nodes=[n for n in g['nodes'] if 'mesh' in n]
assert len(nodes)==len(g['meshes'])==140 and {n['name'] for n in nodes}==set(cal['meshes'])
assert sorted(n['mesh'] for n in nodes)==list(range(140))
joint_names=[g['nodes'][idx]['name'] for idx in skin['joints']]
assert set(joint_names)==set(cal['bones'])
bin_size,kind=struct.unpack_from('<I4s',data,20+n)
assert kind==b'BIN\x00' and 28+n+bin_size==len(data)
def rows(index):
    a=g['accessors'][index];v=g['bufferViews'][a['bufferView']]
    assert v['buffer']==0 and 'sparse' not in a and not a.get('normalized')
    fmt=struct.Struct('<'+{'VEC4':'4','MAT4':'16'}[a['type']]+{5121:'B',5123:'H',5126:'f'}[a['componentType']])
    offset=v.get('byteOffset',0)+a.get('byteOffset',0)+28+n
    return (fmt.unpack_from(data,offset+k*v.get('byteStride',fmt.size)) for k in range(a['count']))

# Check actual inverse matrices against independently accumulated glTF rest transforms.
transforms={}
def walk(index,parent):
    node=g['nodes'][index]
    assert 'matrix' not in node and index not in transforms
    x,y,z,w=node.get('rotation',[0,0,0,1])
    local=Matrix.LocRotScale(Vector(node.get('translation',[0]*3)),Quaternion((w,x,y,z)),Vector(node.get('scale',[1]*3)))
    transforms[index]=parent@local
    for child in node.get('children',[]):walk(child,transforms[index])
for root in g['scenes'][g.get('scene',0)]['nodes']:walk(root,Matrix.Identity(4))
bind_errors=[]
for joint,row in zip(skin['joints'],rows(skin['inverseBindMatrices'])):
    inverse=Matrix([row[i:i+4] for i in range(0,16,4)]).transposed()
    delta=transforms[joint]@inverse-Matrix.Identity(4)
    assert all(math.isfinite(x) for line in delta for x in line)
    bind_errors.append(max(abs(x) for line in delta for x in line))
assert len(bind_errors)==42 and max(bind_errors)<.001,max(bind_errors)
result['inverse_bind_max_abs_error']=max(bind_errors)
weighted=0
for node in nodes:
    driver,section=cal['meshes'][node['name']]
    assert node['skin']==0 and node['extras']['driver']==driver and node['extras']['section']==section
    for prim in g['meshes'][node['mesh']]['primitives']:
        a=prim['attributes']
        assert not {'JOINTS_1','WEIGHTS_1'}.intersection(a)
        assert g['accessors'][a['POSITION']]['count']==g['accessors'][a['JOINTS_0']]['count']==g['accessors'][a['WEIGHTS_0']]['count']>0
        for ids,weights in zip(rows(a['JOINTS_0']),rows(a['WEIGHTS_0'])):
            assert all(i<len(joint_names) for i in ids)
            assert [(joint_names[i],w) for i,w in zip(ids,weights) if w!=0]==[(driver,1.)]
            weighted+=1
for disabled in [False,True]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(base/name),disable_bone_shape=disabled)
    stats=inspect(bpy.context.scene,'idle',True)
    assert stats['rigid_vertices']==weighted
    if not disabled:
        helper,=stats['display_helpers']
        assert set(helper['custom_shape_users'])==set(joint_names)
        result['glb']=dict(sha256=hashed(name),size=size,skins=len(g['skins']),palette=len(g['materials']),source_meshes=len(nodes),source_weighted_vertices=weighted,**stats)
    else:
        assert not stats['display_helpers'] and stats['scene_meshes']==140
        result['glb_no_bone_shape']=stats
(base/'readback.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('PASS Blender reopen + GLB reimport',result)
