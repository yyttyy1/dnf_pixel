"""Build only B at 315 ms. See check.py for independent saved-file checks."""
from hashlib import sha256
import json
import platform
import PIL
from PIL import Image, ImageDraw
from draw import (base, out, head, expr, upper, lower, weapon, belt, handL, handR,
                  near, far, palm, result, canvas)
from compare import compare


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+'\n', encoding='utf8')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def holes(pic):
    alpha = pic.getchannel('A')
    ImageDraw.floodfill(alpha,(0,0),127)
    return alpha.histogram()[0]


pixel = out / 'pixel'
poses = out / 'poses'
masks = pixel / 'masks'
for d in [pixel, poses, masks]: d.mkdir(exist_ok=True)
parts = {'Head':head, 'Expression':expr, 'UpperBody':upper, 'LowerBody':lower, 'Weapon':weapon}
owner = Image.new('L',result.size)
order = [(4,lower), (3,upper), (4,belt), (1,head), (2,expr), (5,weapon), (3,palm)]
for idx, layer in order:
    owner.paste(idx, mask=layer.getchannel('A'))

stats = {}
assembled = canvas()
for idx, (name,part) in enumerate(parts.items(),1):
    assert name == 'Expression' or holes(part) == 0, name
    part.save(pixel/f'{name}.png')
    visibility = owner.point([255 if k == idx else 0 for k in range(256)])
    mask = canvas()
    mask.paste((255,255,255,255), mask=visibility)
    mask.save(masks/f'{name}.png')
    assembled.paste(part, mask=visibility)
    total = part.getchannel('A').histogram()[255]
    visible = visibility.histogram()[255]
    stats[name] = dict(full_px=total,visible_px=visible,hidden_px=total-visible,bbox_exclusive=part.getbbox())
assert holes(result) == 0 and result.tobytes() == assembled.tobytes()
assert near.getbbox()[3] == 180 and far.getbbox()[3] == 179
assert head.getbbox() == (94,50,175,122)
assert handR.getpixel((148,135))[3] and handL.getpixel((143,135))[3]
assert head.getbbox()[3] < palm.getbbox()[1]
result.save(pixel/'315.png')

rig_path = base.parent.parent/'horizontal-draw-v2/action/v05/rig-check.json'
rig = json.loads(rig_path.read_text(encoding='utf8'))['samples']['315']['screen']
a_path = base/'poses/anchors.json'
pts = json.loads(a_path.read_text(encoding='utf8'))
assert pts['projection'] == rig
pts['pose_id'] = 'H7-v02-B-315'
pts['art_anchors'] = {'face_center':[148,104], 'near_eye':[155,105], 'far_eye':None,
    'ear':[123,102], 'nose':None, 'mouth':[159,114], 'chin':[148,121], 'clip':[125,90],
    'neck':[136,120], 'waist':[131,143], 'buckle':[139,144]}
write(poses/'anchors.json',pts)
root = base.parents[5]
files = [rig_path, a_path, base/'pixel/315.png', base/'source/art.py', base/'palette.csv',
         base.parent.parent/'H1/palette.csv', root/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png',
         *sorted((out/'source').glob('*.py'))]
write(out/'checks.json',dict(python=platform.python_version(),Pillow=PIL.__version__,
    files={p.relative_to(root).as_posix():digest(p) for p in files},parts=stats,
    whole_bbox_exclusive=result.getbbox(),combined_opaque_px=result.getchannel('A').histogram()[255],
    alpha_levels=[0,255],holes_px=holes(result),native_colors=len(result.getcolors(65536))-1,
    recomposite_delta_px=0,weapon_continuous_y135=[139,193],
    saved_pngs={p.relative_to(out).as_posix():digest(p) for p in sorted(pixel.rglob('*.png'))},
    anchors_sha256=digest(poses/'anchors.json')))
for n in (1,4): compare(n)
print('315 ms B', result.getbbox(), stats)
