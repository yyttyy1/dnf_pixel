"""Read back B1 and B. Prove the two changesets are the same lock pixels."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

dst = Path(__file__).resolve().parents[1]
src = dst.parent / 'B'


def read(d, name):
    img = Image.open(d/'pixel'/f'{name}.png')
    assert img.size == (256,192) and img.mode == 'RGBA'
    return img


def points(old,new):
    assert old.getchannel('A').tobytes() == new.getchannel('A').tobytes()
    return {(i%256,i//256) for i,(a,b) in enumerate(zip(old.get_flattened_data(),new.get_flattened_data())) if a != b}


before,after = [read(root,'315') for root in (src,dst)]
original, revised = [read(root,'Head') for root in (src,dst)]
mask = read(src,'masks/Head').getchannel('A')
assert not points(read(src,'Expression'),read(dst,'Expression'))
changed = points(before,after)
assert changed == points(original,revised) and changed
for x,y in changed:
    assert 128 <= x < 140 and 101 <= y < 116
    assert mask.getpixel((x,y)) == 255
    assert revised.getpixel((x,y)) == after.getpixel((x,y))
    if y > 107:
        assert after.getpixel((x,y))[:3] in [(255,187,149),(255,203,168),(246,147,108)]
    if original.getpixel((x,y))[:3] in [(255,187,149),(255,203,168),(246,147,108)]:
        # Skin under the old point is legal only within the 2 px shadow rim.
        assert any(original.getpixel((i,j))[:3] in [(68,63,75),(110,107,131)]
                   for i in range(x-2,x+3) for j in range(y-2,y+3)), (x,y)

coords = [json.loads((d/'poses/anchors.json').read_text(encoding='utf8')) for d in (src,dst)]
assert all(coords[1][k] == v for k,v in coords[0].items() if k!='pose_id')
combined = Image.new('RGBA',after.size)
for slot in ['LowerBody','UpperBody','Head','Expression','Weapon']:
    layer = read(dst if slot in ('Head','Expression') else src,slot)
    combined.paste(layer,mask=read(src,'masks/'+slot).getchannel('A'))
assert combined.tobytes() == after.tobytes()
diff = Image.new('RGBA',before.size)
for xy in changed:
    diff.putpixel(xy,(255,195,100,255))
diff.save(dst/'review/diff.png')
checks = dict(n_diff=len(changed),bbox_exclusive=diff.getbbox(),n_changed_outside_lock=0,
              expr_diff=0,alpha_diff=0,anchor_diff=0,recompose_diff=0,
              sha256={f'{d.name}/{path.name}': hashlib.sha256(path.read_bytes()).hexdigest()
                      for d in (src,dst) for path in [*sorted((d/'pixel').glob('*.png')), d/'poses/anchors.json']})
(dst/'checks.json').write_text(json.dumps(checks,indent=2)+'\n',encoding='utf8')
print('readback OK',len(changed),diff.getbbox(),checks['sha256']['B1/Head.png'])

board = Image.new('RGB',(932,480),'#111C2C')
draw = ImageDraw.Draw(board)
font = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',20)
small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
for x,layer,title in [(16,before,'B    原鬓角'),(474,after,'B1    收短 6 像素')]:
    draw.text((x+6,10),title,font=font,fill='#E8F3FF')
    draw.rectangle((x,49,x+441,428),fill='#34465D')
    tile=layer.crop((112,78,161,120)).resize((441,378),0)
    board.paste(tile,(x,50),tile)
draw.text((20,443),f'横斩 315 ms    /    局部 9×    /    仅鬓角与原下缘投影变化，共 {len(changed)} 像素。',font=small,fill='#C3D4E3')
board.save(dst/'review/compare.png')
