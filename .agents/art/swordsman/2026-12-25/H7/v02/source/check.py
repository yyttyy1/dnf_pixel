"""Read-only independent reassembly of the published PNGs. Run with python -B."""
from pathlib import Path
from hashlib import sha256
import json, math
from PIL import Image, ImageChops
p=Path(__file__).resolve().parents[1]
info=json.loads((p/'checks.json').read_text(encoding='utf8'))
for base,key in [(p.parents[5],'files'),(p,'saved_pngs')]:
    for name,digest in info[key].items():
        assert sha256((base/name).read_bytes()).hexdigest()==digest,name

def read(name):
    z=Image.open(p/'pixel'/name);assert z.size==(256,192) and z.mode=='RGBA'
    assert all(c[3]==255 or c==(0,0,0,0) for c in z.get_flattened_data())
    return z
z=Image.new('RGBA',(256,192))
for slot in info['parts']:
    a=read(slot+'.png');m=read('masks/'+slot+'.png').getchannel('A')
    assert not ImageChops.multiply(m,z.getchannel('A')).getbbox(),slot
    assert not ImageChops.subtract(m,a.getchannel('A')).getbbox(),slot
    z.paste(a,mask=m)
assert z.tobytes()==read('315.png').tobytes()
pts=json.loads((p/'poses/anchors.json').read_text(encoding='utf8'))
rig=json.loads((p.parent.parent/'horizontal-draw-v2/action/v05/rig-check.json').read_text(encoding='utf8'))['samples']['315']['screen']
delta=max(math.dist(pos,rig[k]) for k,pos in pts['measured'].items());assert delta<=1
print(f'315 ms | {len(info["parts"])} full slots + masks | RGBA reassembly exact | max anchor distance {delta:.4f} px')
