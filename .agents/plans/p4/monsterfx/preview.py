"""Composition proof for the 5 spells using the same body frames as the game, at 1x."""
from pathlib import Path
import json
from PIL import Image

base = Path(__file__).resolve().parent
pack = base / 'Resources/P4/monsterfx'
atlas = Image.open(pack / 'mountain.png')
clips = {c['id']:c for c in json.loads((pack/'cues.json').read_bytes())['clips']}
town = base.parents[2]/'tmp/m4-sound-win64/Project/Assets/Art/World/DuskTown'
body = base.parent/'beast1/Resources/P4/beast1'
sheet = Image.new('RGBA',(3*326-2,5*264-2),'#1b1720')

for row,id in enumerate(['watcher_guard','stone_thrower','gatekeeper','gatekeeper_slam','gatekeeper_p2_wall']):
    bg = Image.open(town / ('battle_mountain.png' if row < 2 else 'battle_tower.png')).convert('RGBA')
    enemy = Image.open(body / (id+'.png'))
    w,h = enemy.width//8,enemy.height//6
    for col in range(3):
        img = bg.crop((400,294,724,556))
        x,y = (110,222) if row==1 else (164,222)

        def effect(name,ms,dx=0,dy=0):
            c = clips[name]
            f = c['frames']
            i = max(i for i in range(0,len(f),7) if f[i] <= ms)
            _,px,py,pw,ph,ox,oy = f[i:i+7]
            spr = atlas.crop((px,atlas.height-py-ph,px+pw,atlas.height-py))
            img.alpha_composite(spr,(x+dx-ox,y+dy-oy))

        def pose(state,idx):
            tile = enemy.crop((idx*w,state*h,(idx+1)*w,(state+1)*h)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            img.alpha_composite(tile,(x-w//2,y-h+12))

        if col==0:
            name=['flint','quartz','latch','crown','split'][row]
            pose(2,[6,4,6,5,6][row])
            t = [760,410,670,350,590][row]
            p = clips[name]['pins']
            i = max(i for i in range(0,len(p),3) if p[i]<=t*8)
            effect(name,t-[540,90,340,100,320][row],p[i+1],p[i+2])
        elif row==1:
            pose(2 if col==1 else 4,6 if col==1 else 1)
            if col==1:
                effect('cast',115,25,-83)
                effect('stone',3,86,-115)
            else: effect('geode',74,146,0)
        elif row==3:
            effect('fault',50 if col==1 else 182)
            pose(3 if col==1 else 4,3 if col==1 else 0)
            effect('anvil',50 if col==1 else 182)
        elif col==1:
            effect({0:'pennant',2:'braid',4:'shred'}[row],185)
            pose(3,3)
        elif row==4:
            enemy = Image.open(body/'gatekeeper_extra.png')
            pose(5,0)
            effect('recoil',68,38,-52)
            effect('giddy',68,0,-155)
        elif row==0:
            effect('brake',148)
            pose(4,1)
        else:
            pose(5,0)
            effect('broken',78,0,-82)
        sheet.alpha_composite(img,(col*326,row*264))
sheet.convert('RGB').save(base / 'proof.png')
