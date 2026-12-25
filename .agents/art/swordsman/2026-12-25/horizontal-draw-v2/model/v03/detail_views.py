"""Render diagnostic close-ups from the saved low pose. Never save the Blender file."""
from pathlib import Path
import json
import bpy
from bpy_extras.object_utils import world_to_camera_view

base = Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(base / 'low-finish-v03.blend'), load_ui=False)
scene = bpy.context.scene
rig, = [o for o in scene.objects if o.type == 'ARMATURE']
scene.render.resolution_x, scene.render.resolution_y = 512, 384
scene.cycles.samples = 5
data = {}
for label, bone in [('shoulder','UpperArm'), ('elbow','Forearm'), ('wrist','Hand'),
                    ('hip','Thigh'), ('knee','Shin'), ('ankle','Foot')]:
    cam = scene.objects['Detail | ' + label]
    target = rig.matrix_world @ rig.pose.bones[bone + '.R'].head
    before = world_to_camera_view(scene, cam, target)
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = 31
    scene.camera = cam
    bpy.context.view_layer.update()
    after = world_to_camera_view(scene, cam, target)
    assert abs(after.x - .5) < .0001 and abs(after.y - .5) < .0001
    data[label] = dict(bone=bone + '.R', before_uv=list(before[:2]), after_uv=list(after[:2]))
    scene.render.filepath = str(base / f'detail-{label}.png')
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
(base / 'detail-centers.json').write_text(json.dumps(data, indent=2), encoding='utf-8')
