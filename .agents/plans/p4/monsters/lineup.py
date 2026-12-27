"""Native 1:1 foot/palette check, staged on the corresponding boss backdrop. No game state or HUD."""
from functools import lru_cache
import json
from pathlib import Path
from PIL import Image, ImageDraw

here = Path(__file__).resolve().parent
p4 = here.parent

def resource(group):
    return p4 / group / 'Resources/P4' / group

@lru_cache(None)
def texture(path):
    return Image.open(path).convert('RGBA')

hero = texture(resource('hero')/'base.png')
poses = json.loads((resource('hero')/'poses.json').read_text(encoding='utf-8'))['frames']
idle = [f for f in poses if f['clip'] == 'idle']
stages = [
    (resource('monsters')/'available.png', 'watcher_guard', 'stone_thrower', 'gatekeeper_p2_slam'),
    (resource('mine')/'boss.png', 'mine_shield', 'mine_slinger', 'mine_overseer_p2'),
    (resource('rift')/'boss.png', 'rift_warden', 'rift_siphon_flood', 'rift_lockmaster_p2_reflux'),
    (resource('court')/'boss.png', 'court_mirror', 'court_scribe', 'court_keeper_p2_seal')
]

def board(row, col):
    grid = Image.new('RGB',(1286,582), '#120e1b')
    for chapter, (bg,*sheets) in enumerate(stages, 1):
        scene = texture(bg).crop((277,282,917,570))
        ground = Image.new('RGBA',scene.size)
        pen = ImageDraw.Draw(ground)
        feet = [(90,222),(219,240),(333,180),(492,235)]
        for i, (x,y) in enumerate(feet):
            w, h = (51,9) if i == 3 else (32,7)
            pen.ellipse((x-w,y-h,x+w,y+h), fill=(38,15,23,93))
        scene.alpha_composite(ground)
        f = idle[(row*8+col)//4 % len(idle)]
        x,y,w,h = f['x'], hero.height-f['y']-f['h'], f['w'],f['h']
        scene.alpha_composite(hero.crop((x,y,x+w,y+h)), (feet[0][0]-f['px'],feet[0][1]-h+f['py']))
        for i in [2,3,1]:
            path = resource('beast'+str(chapter))/(sheets[i-1]+'.png')
            atlas = texture(path)
            w,h = atlas.width//8, atlas.height//6
            cell = atlas.crop((w*col,h*row,w*(col+1),h*(row+1)))
            x,y = feet[i]
            scene.alpha_composite(cell, (x-w//2,y-h+12))
        grid.paste(scene, (((chapter-1)%2)*646, ((chapter-1)//2)*294))
    return grid

board(2,4).save(here/'lineup.png')
frames = [board(r,c) for r in (0,2,3,4,5) for c in range(8)]
frames[0].save(here/'lineup.webp', save_all=True, append_images=frames[1:], method=2,
               lossless=True, loop=0, duration=105)
