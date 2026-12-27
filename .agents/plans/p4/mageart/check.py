"""Read back exported files; every game texel must be reproducible from the layered atlas."""
import json
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent
meta = json.loads((root/'frames.json').read_text(encoding='utf8'))
actions = [('hero',4,5),('walk',6,10),('cast',6,12),('hurt',3,12)]
preview = Image.open(root/'motion.apng')
assert preview.n_frames == 19 and preview.size == (256,256)
index = 0
for name,count,fps in actions:
    strip = Image.open(root/f'Resources/P4/mageart/{name}.png')
    assert strip.mode == 'RGBA' and strip.size == (64*count,64)
    assert set(strip.getchannel('A').tobytes()) == {0,255}
    rebuilt = Image.new('RGBA',strip.size)
    for layer in meta['zOrder']:
        art = Image.open(root/f'layers/{name}.{layer}.png')
        assert layer.split('.')[0] in meta['parts'] and art.getbbox()
        rebuilt.alpha_composite(art)
    assert rebuilt.tobytes() == strip.tobytes()
    action = meta['actions'][name]
    assert action['fps'] == fps and len(action['frames']) == count
    unique = set()
    for i,frame in enumerate(action['frames']):
        sprite = strip.crop((i*64,0,i*64+64,64))
        unique.add(sprite.tobytes())
        x0,y0,x1,y1 = sprite.getbbox()
        assert min(x0,y0)>0 and x1<64 and y1==60,(name,i,sprite.getbbox())
        assert all(sprite.getpixel(tuple(frame[k]))[3]==255 for k in ('grip','bell'))
        preview.seek(index)
        assert preview.tobytes()==sprite.resize((256,256),Image.Resampling.NEAREST).tobytes()
        index+=1
    assert len(unique)==count
    print(name, strip.size, count,'frames', fps, 'fps OK')
