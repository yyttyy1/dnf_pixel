"""Read back the .blend and export the actual cameras, without pose changes."""
from pathlib import Path
import sys,bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import chase as c
assert Path(bpy.data.filepath).resolve()==c.OUT/'chase.blend'
sc=bpy.context.scene;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.render.use_persistent_data=True
meshes=[o for o in sc.objects if o.type=='MESH']
cams={o.name.split(' ')[0]:o for o in sc.objects if o.type=='CAMERA'}
for folder,cam,scale in [('main','Game',3),('top','Top',2),('clear','Top',2)]:
    sc.camera=cams[cam];sc.render.resolution_x=256*scale;sc.render.resolution_y=192*scale
    dest=c.OUT/'frames'/folder;dest.mkdir(exist_ok=True,parents=True)
    for o in meshes:o.hide_render=folder=='clear' and o['section'] in ('01 Head','02 Expression')
    for t in c.TIMES:
        sc.frame_set(int(t*2))
        sc.render.filepath=str(dest/f'{t:05.1f}.png')
        bpy.ops.render.render(write_still=True)
