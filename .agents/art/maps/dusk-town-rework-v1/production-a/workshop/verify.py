"""Read the delivered placements back and prove them in town. Never create art here."""
from pathlib import Path
import sys, json, hashlib
from PIL import Image
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
maps = root.parent.parent
base = ET.parse(maps/'tiled-scaffold/tiled/DuskTown.tmx')
valid = {a.get('name') for a in base.findall('layer')}
point = base.find('.//object[@name="workshop"]')
obstacle = base.find('.//object[@name="workshop_obstacle_expanded7"]')
x,y,w,h = [int(obstacle.get(n)) for n in ('x','y','width','height')]
anchor = tuple(int(point.get(n)) for n in ('x','y'))
picture = Image.new('RGBA',(640,360))
hard = Image.new('RGBA',picture.size)
source = {}
def note(path):
    source[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
note(root/'placement.json')
note(root/'paint.py')
for item in json.loads((root/'placement.json').read_bytes()):
    assert item['layer'] in valid
    file = root/item['file']
    note(file)
    im=Image.open(file)
    assert im.mode=='RGBA' and im.getchannel('A').getextrema()[0]==0
    pos = item['x'],item['y']
    assert all(type(p)==int for p in pos)
    picture.alpha_composite(im,pos)
    if item['layer']!='06_ground_shadow': hard.alpha_composite(im,pos)

print('Visible bounds (right/bottom excluded):',hard.getbbox(),'incl. shadows:',picture.getbbox())
left,top,right,bottom=picture.getbbox()
assert x<left and top>max(y,33) and right<=min(372,x+w) and bottom<=y+h
assert picture.getpixel(anchor)[3]==0
assert picture.crop((272,34,372,140)).resize((400,424), Image.Resampling.NEAREST).tobytes()==Image.open(root/'proof-4x.png').tobytes()
print('Protected foot point:',anchor,'nearest pixel distance:',min(round(((u-anchor[0])**2+(v-anchor[1])**2)**0.5,2) for u in range(left,right) for v in range(top,bottom) if hard.getpixel((u,v))[3]))

# Re-render the approved local layout in memory with the old workshop and its
# side roof omitted. The example landscape is never read in the art pipeline.
sys.path.insert(0, str(maps/'concepts-v2'))
import preview
old_houses=preview.houses.draw
old_wings=preview.wing_tops
def omit_forge(target,key,*args):
    if key!='forge': return old_houses(target,key,*args)
def omit_side_roof(target,steps):
    others=Image.new('RGBA',target.size)
    old_wings(others,steps)
    others.paste((0,0,0,0),(271,86,335,142))
    target.alpha_composite(others)
preview.houses.draw=omit_forge
preview.wing_tops=omit_side_roof
background=preview.compose(False).convert('RGBA')
background.alpha_composite(picture)
background.convert('RGB').save(root/'town-preview.png')
background.crop((218,24,426,184)).resize((832,640),Image.Resampling.NEAREST).convert('RGB').save(root/'town-detail-4x.png')
terrain=root.parent/'terrain/preview.png'
if terrain.is_file():
    field=Image.open(terrain).convert('RGBA')
    assert field.size==picture.size
    field.alpha_composite(picture)
    field.save(root/'terrain-placement.png')
(root/'sha256.json').write_text(json.dumps(source,indent=2)+'\n',encoding='utf-8')
