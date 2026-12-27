"""Rebuild the offline scene contact sheet against current ResidentStories coordinates."""
from pathlib import Path
from PIL import Image, ImageDraw
import re

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
town = REPO / 'Assets/Resources/TownV02'
if not town.exists():
    town = REPO / '.agents/tmp/m4-sound-win64/Project/Assets/Resources/TownV02'
print('Town assets:', town)
scene = Image.open(town/'town_base.bytes').convert('RGBA')
scene.alpha_composite(Image.open(town/'town_clock_stopped.bytes').convert('RGBA'))
stories = (ROOT.parent/'residents/Runtime/ResidentStories.cs').read_text(encoding='utf8')
people = re.findall(r'\("([a-z]+)",[^\n]+?, (\d+), (\d+)\)',stories)
assert len(people) == 6
sheet = Image.new('RGB',(3*192,2*148),'#1d2135')
for i,(role,x,y) in enumerate(people):
    x, y = int(x), int(y)
    strip = Image.open(ROOT/f'Resources/P4/portraits/{role}.png')
    face = Image.open(ROOT/f'Resources/P4/portraits/{role}_face.png')
    assert strip.size == (256,64) and face.size == (96,96)
    for w,h in [(20,4),(26,2)]:
        scene.alpha_composite(Image.new('RGBA',(w,h),(55,35,37,82)),(x-w//2,y-h//2))
    u = (i%4)*64
    scene.alpha_composite(strip.crop((u,0,u+64,64)),(x-32,y-58))
for i,(role,x,y) in enumerate(people):
    x, y = int(x), int(y)
    sheet.paste(scene.crop((x-94,y-100,x+94,y+44)),(2+192*(i%3),2+148*(i//3)))
sheet.resize((sheet.width*2,sheet.height*2), Image.Resampling.NEAREST).save(ROOT/'street.png')
