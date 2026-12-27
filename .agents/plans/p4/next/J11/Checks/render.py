"""Project sprites + recorded mine cues and GUI calls. Generic warnings show collision bounds only."""
from base64 import b64decode
from functools import lru_cache
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

@lru_cache(None)
def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)

def sheet(case):
    source=case/'Assets/Resources'
    frames=json.loads((case/'frames.json').read_text(encoding='utf8'))
    poses=json.loads((source/'P4/hero/poses.json').read_text(encoding='utf8'))['frames']
    @lru_cache(None)
    def art(path):
        return Image.open(source/(path+'.png')).convert('RGBA')

    def frame(f):
        scene=art('P4/mine/'+('boss' if f['EncounterId']=='C2-04' else 'field')).copy()
        bodies=[]
        for e in f['actors']:
            if not e['IsAlive']: continue
            attack=e['CurrentAttack']
            if e['IsWarning'] and attack['shape']!='mine_rails':
                cue=Image.new('RGBA',scene.size)
                d=ImageDraw.Draw(cue)
                x,y=e['TargetX'],e['TargetY']
                if attack['shape']=='line':
                    dy=attack['rangeDepth']/2+12
                    d.rectangle([min(x,e['X'])-e['Radius'],y-dy,max(x,e['X'])+e['Radius'],y+dy],(252,89,45,50),(255,153,64,202),3)
                else:
                    dx,dy=attack['rangeX']/2+12,attack['rangeDepth']/2+10
                    d.ellipse([x-dx,y-dy,x+dx,y+dy],(252,89,45,50),(255,153,64,202),3)
                scene.alpha_composite(cue.crop((68,424,1126,582)),(68,424))
            sprite=art(e['Path'])
            w,h=sprite.width//8,sprite.height//6
            x,y=w*e['Column'],h*e['Row']
            crop=sprite.crop((x,y,x+w,y+h))
            bodies.append((e['Y'],round(e['X'])-w//2,round(e['Y'])+12-h,ImageOps.mirror(crop) if e['Facing']>0 else crop))
        hero=art('P4/hero/base')
        pose=max((p for p in poses if p['clip']==f['Clip'] and p['ms']<=f['Ms']+.001),key=lambda p:p['ms'])
        x,y=pose['x'],hero.height-pose['y']
        crop=hero.crop((x,y-pose['h'],x+pose['w'],y))
        px=pose['px']
        if f['Facing']<0: crop=ImageOps.mirror(crop); px=crop.width-px
        bodies.append((f['Y']+.01,round(f['X'])-px,round(f['Y']-f['JumpHeight'])+pose['py']-crop.height,crop))
        for _,x,y,crop in sorted(bodies,key=lambda b:b[0]): scene.alpha_composite(crop,(x,y))
        for cue in f['overlay']['icons']:
            s=Image.frombytes('RGBA',(cue['width'],cue['height']),b64decode(cue['data'])).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            scene.alpha_composite(ImageOps.mirror(s) if cue['flipX'] else s,(int(cue['x'])-s.width//2,int(cue['y'])-s.height//2))
        scene=scene.convert('RGB').resize((1280,720),Image.Resampling.NEAREST)
        d=ImageDraw.Draw(scene,'RGBA')
        for call in f['overlay']['calls']:
            r=call['r']; x,y=r['x'],r['y']
            if 'text' in call:
                text=call['text']
                assert d.textlength(text,font=font(call['size']))<r['w'],text
                d.text((x,y+r['h']/2),text,font=font(call['size']),fill='#fff5d8',anchor='lm')
            else:
                d.rectangle((x,y,x+r['w']-1,y+max(1,r['h'])-1),tuple(call['rgba']))
        d.rectangle((0,0,1280,138),'#171925')
        d.text((40,22),f"{f['id']}    /    {f['name']}    /    tick {f['tick']}",font=font(32),fill='#ffd57e')
        d.text((40,81),f"{f['EncounterId']}     HP {f['Hp']:.1f}     Y {f['Y']:.1f}     Jump {f['JumpHeight']:.1f}     {f['response']}",font=font(23),fill='#89efdc')
        return scene.crop((0,0,1280,632))

    picks=[('carts','split'),('carts','retarget'),('phase','lock'),('phase','chain'),('Escaped','outer'),
           ('Parried','inner'),('Escaped','safe'),('Jumped','open'),('Parried','open'),('interrupt','interrupt'),
           ('phase','phase'),('Jumped','impact'),('Parried','impact'),('Blocked','impact'),('BackTurned','impact'),('Scalded','impact')]
    raw={(f['id'],f['name']):f for f in frames if 'pit' in f['id']}
    out=case/'images'; out.mkdir(exist_ok=True)
    for group,take in (('switch',picks[:4]),('pressure',picks[4:10]),('impact',picks[10:])):
        board=Image.new('RGB',(1944,86+len(take)*484),'#10121e')
        d=ImageDraw.Draw(board)
        d.text((20,23),'J11   /   铜矿    ·    120 Hz 离线复原    |    左：上道岔   右：下道岔（改键）    |    实际章节标记与 HUD，通用预警仅示判定范围',fill='#f4d89a',font=font(27))
        for row,(name,event) in enumerate(take):
            for col,route in enumerate(('A','B')):
                img=frame(raw[(f'C2-{route}-pit-guard-{name}',event)])
                board.paste(img.resize((960,474),Image.Resampling.LANCZOS),(8+col*968,84+row*484))
        board.save(out/(group+'.png'))
    print('PASS projected',len(picks)*2,'snapshots to',out)

if __name__=='__main__':
    import sys
    sheet(Path(sys.argv[1]))
