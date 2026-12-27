"""Render 1:1 and slow motion from P28's real J23 command replay; no campaign writes."""
import hashlib
import io
import json
from pathlib import Path
from runpy import run_path
from PIL import Image, ImageDraw, ImageFont

PACK = Path(__file__).resolve().parents[1]
P28 = PACK.parent / 'P28/run.py'
J23 = PACK.parents[3] / 'tmp/p4-j23'


def render(case):
    history = (case / 'inputs.sha256').read_text().splitlines()
    manifest = (J23 / 'candidate.sha256').read_bytes()
    assert hashlib.sha256(manifest).hexdigest() == run_path(str(P28))['PIN']
    entries = dict(row.split('  ',1)[::-1] for row in manifest.decode().splitlines())

    def read(path):
        key = 'Assets/Resources/P4/' + path
        data = (J23 / 'Project' / key).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entries[key]
        history.append(f'{entries[key]}  tmp/p4-j23/Project/{key}')
        return data

    def load(path):
        return Image.open(io.BytesIO(read(path))).convert('RGBA')

    hero = load('hero/base.png')
    poses = json.loads(read('hero/poses.json'))['frames']
    field = load('monsters/field.png')
    art = run_path(str(PACK / 'Source/paint.py'))
    atlas = Image.open(art['TEX'])
    assert atlas.tobytes() == art['sheet']().tobytes() and atlas.size == (1024,768)
    frames = [atlas.crop((x,y,x+128,y+128)) for y in range(0,768,128) for x in range(0,1024,128)]
    assert len({frame.tobytes() for frame in frames}) == 48
    assert all(frame.getbbox()[3] == 117 for frame in frames)
    assert {alpha for _,alpha in atlas.getchannel('A').getcolors()} == {0,255}
    film = json.loads((case / 'sword.json').read_bytes())
    assert {q['Pose'] for q in film} == set(range(48))
    assert len(film) == 408 and all('\ufffd' not in q['Cue'] for q in film)
    assert [m['Kind'] for q in film for m in q['Marks']] == ['target']*72 + ['danger']*73
    # Map the sword's idle, approach and normal attack like BattleHeroPose.Sample.
    prev, since = None, 0
    for q in film:
        segment = q['SegmentId']
        clip = 'X' if segment else 'walk' if q['Walking'] else 'idle'
        if clip != prev:
            since = q['ElapsedMs']
        prev = clip
        ms = q['ElapsedMs']-since
        if clip == 'walk':
            if ms < 150: ms *= 4
            else: clip, ms = 'run', (ms-150)*.87 % 420
        if clip == 'X':
            t = q['ActionProgress']
            ms = (200*t if segment == 'windup' else 340+180*t if segment == 'recovery' else
                  200+49*t/.35 if t < .35 else 249+91*(t-.35)/.65)
        s = next(s for s in reversed(poses) if s['clip']==clip and ms >= s['ms']-.0001)
        x,y,w,h = s['x'],hero.height-s['y']-s['h'],s['w'],s['h']
        q['hero'] = hero.crop((x,y,x+w,y+h)), round(q['X'])-s['px'], round(q['Y'])+s['py']-h

    title = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 26)
    font = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 16)
    small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14)
    ink, paper, gold = '#191d2c','#ffefd2','#ffcd75'

    def still(tick):
        q=film[tick-1]
        stage = field.copy()
        d = ImageDraw.Draw(stage,'RGBA')
        for m in q['Marks']:
            cx,cy = round(m['X']),round(m['Y'])
            x,y,w,h = cx-m['HalfWidth'],cy-m['HalfDepth'],m['HalfWidth']*2,m['HalfDepth']*2
            locked = m['Kind']=='danger'
            if locked:
                d.rectangle((x-1,y-1,x+w+1,y+h+1),outline='#521933',width=5)
                d.rectangle((x,y,x+w,y+h),outline='#ff6940',width=3)
                for u in [x+5,x+w-5]:
                    d.line((u,y+7,u,y+h-7),fill='#ffe1a8',width=2)
                for sign in [-1,1]:
                    for dy in (0,7):
                        a = cy + sign*(h//2 + 4 + dy)
                        d.line((cx-7,a,cx,a+4*sign,cx+7,a),fill=ink,width=4)
                        d.line((cx-7,a,cx,a+4*sign,cx+7,a),fill='#a2f6b6',width=2)
            else:
                for start in range(0,w,16):
                    for side in [y,y+h]:
                        d.rectangle((x+start,side-2,x+start+11,side+2),fill=gold,outline=ink)
                for start in range(5,h-4,13):
                    for side in [x,x+w]:
                        d.rectangle((side-2,y+start,side+2,y+start+9),fill=gold,outline=ink)
        for cx,cy in [(q['X'],q['Y']),(q['EnemyX'],q['EnemyY'])]:
            d.ellipse((cx-27,cy-4,cx+26,cy+4),fill='#896f57')
        player,px,py=q['hero']
        ex,ey=round(q['EnemyX']),round(q['EnemyY'])
        stage.alpha_composite(frames[q['Pose']],(ex-64,ey-116))
        stage.alpha_composite(player,(px,py))
        if any(r['HitDamage'] for r in film[max(0,tick-24):tick]):
            d.text((ex,ey-132),'18',font=title,fill=gold,stroke_width=2,stroke_fill=ink,anchor='ma')
        card=stage.crop((166,312,606,584)).convert('RGB')
        label = ImageDraw.Draw(card)
        label.rectangle((0,0,439,34),fill=ink)
        label.text((14,17),q['Cue'],font=font,fill=paper,anchor='lm')
        label.text((426,17),f'{(tick-1)/120:.2f} s',font=small,fill=gold,anchor='rm')
        return card

    book=Image.new('RGB',(920,680),ink)
    notes=ImageDraw.Draw(book)
    notes.text((16,15),'山道   /   引灯匠',font=title,fill=paper)
    notes.text((900,38),'救回点灯人后，到东街裂墙旧址切磋。',font=font,fill=gold,anchor='rm')
    for index, tick in enumerate([104,128,181,268]):
        book.paste(still(tick),(16+(index%2)*448,62+(index//2)*282))
    notes.text((17,643),'看脚下：金色虚框会移到你的新位置；红色实框不会再动。离开实框，等灯熄灭再回身反击。',font=font,fill=paper)
    book.save(case/'guide.png')
    slow=[still(t) for t in range(1,409,2)]
    slow[0].save(case/'slow.webp',save_all=True,append_images=slow[1:],loop=0,lossless=True,
                 duration=[33,33,34]*68,method=3)
    for src in [P28,PACK/'Source/paint.py',art['TEX'], Path(__file__).resolve()]:
        history.append(f'{hashlib.sha256(src.read_bytes()).hexdigest()}  {src.relative_to(PACK.parents[3]).as_posix()}')
    (case/'replay.sha256').write_bytes(('\n'.join(sorted(set(history)))+'\n').encode())
    print('48 distinct indexed poses, 408 logic samples, 204 slow frames: ',case)


if __name__ == '__main__':
    render(run_path(str(P28))['run']('P24'))
