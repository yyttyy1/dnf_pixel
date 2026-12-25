"""U3.1 · render an unlit UI overlay. Only preview images contain text."""
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True

from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parents[1]
SPEC = json.loads((BASE/'layout.json').read_text(encoding='utf8'))
KIT = BASE.parent/'U1'
I1 = BASE.parent/'I1/png'
sys.path.insert(0, str(KIT/'source'))
from proof import Frame, data, font, FONTS
from kit import P, ROOT, NEAR, SPEC as SKIN
from audit import coverage, digest

assert SKIN['version'] == SPEC['kit']
items = {i['Id']:i for i in data('Item')}
steps = data('Enhancement')
levels = {int(d['Level']):d for d in data('CharacterProgression')}
modifiers = {m['Id']:m for m in data('Modifier')}
unlock = {key:n for n,d in levels.items() for key in d['Unlocks'].split('|') if key}
slots = dict(zip(SPEC['slots'], ('武器','上衣','鞋','饰品')))
rarity = {'common':'普通','rare':'稀有','epic':'史诗'}


def overlap(a,b):
    x,y,r,s = a
    l,t,m,n = b
    return x < m and y < n and l < r and t < s


class Plate(Frame):
    """Five independent RGBA planes; U1 draws on whichever plane is active."""
    def __init__(self, size):
        super().__init__(*size, world=False)
        self.parts = {k:Image.new('RGBA',self.view.size) for k in ('base','border','state','icons','type')}
        self.blocks, self.targets, self.icons, self.cuts = {}, {}, [], []
        self.active('base')

    def active(self, part):
        self.plane = part
        self.view = self.parts[part]
        self.draw = ImageDraw.Draw(self.view)

    def plate(self, name, x,y,w,h):
        # Preserve original 9-slice border including the complete quarter turns.
        # Rebuild the fill and border together from one artist-owned descriptor.
        edge = SKIN['components'][name][2]*2
        self.cuts.append([name,x,y,w,h])
        self.active('base')
        x1,y1,x2,y2=self.u(x+edge,y+edge,x+w-edge,y+h-edge)
        self.draw.rectangle((x1,y1,x2-1,y2-1),fill=P['panel' if name=='panel' else 'well'])
        self.active('border')
        self.put(name,x,y,w,h)
        self.draw.rectangle((x1,y1,x2-1,y2-1),fill=(0,0,0,0))
        self.active('state')

    def separator(self,x,y,w):
        self.active('border')
        self.rule(x,y,w)
        self.active('state')

    def mark(self,key,x,y):
        self.active('icons')
        self.put(key,x,y)
        self.active('state')
        w,h = Image.open(KIT/'png'/f'{key}.png').size
        self.block(key,x,y,2*w,2*h)

    def block(self,key,x,y,w,h):
        rect = self.u(x,y,x+w,y+h)
        for other,region in self.blocks.items():
            assert not overlap(rect,region), (key,rect,other,region)
        self.blocks[f'{key}@{x},{y}'] = rect

    def icon(self,key,x,y):
        grade = items[key]['Rarity'] if key in items else 'common'
        self.put('well',x,y,64,64)
        self.block(key,x,y,64,64)
        frame='frame_'+grade if key in items else None
        self.icons.append(dict(key=key,frame=frame,xy=[x,y]))
        for name,size,dx in [(frame,32,0),(key,24,8)]:
            if not name: continue
            path = I1/f'{name}.png'
            if not path.exists():
                raise FileNotFoundError(path)
            with Image.open(path) as art:
                assert art.mode=='RGBA' and art.size == (size,size)
                self.parts['icons'].alpha_composite(art.resize(self.u(2*size,2*size),NEAR), self.u(x+dx,y+dx))

    def text(self, text, x,y,w,h, role='body',color='text',align='left',bold=None):
        assert '▶' not in text
        self.active('type')
        super().text(text,x,y,w,h,role,color,align,bold)
        self.regions[-1].update(units=[x,y,w,h],type=role,fill=color,align=align,bold=bold)
        self.active('state')

    def target(self,key,x,y,w,h,state):
        hit=self.u(x,y,x+w,y+h)
        assert key not in self.targets
        for name,item in self.targets.items():
            assert not overlap(hit,item['hit']), (name,key)
        self.targets[key] = dict(hit=hit, units=[x,y,w,h], state=state, enabled=state!='disabled')

    def btn(self,key,label,x,y,w,state='normal'):
        self.target(key,x,y,w,44,state)
        self.active('state')
        self.button(label,x,y,w,state)
        if state=='disabled': self.block('lock',x+14,y+10,24,24)

    def keyval(self,k,v,x,y,w=138,h=28,color='text',role='body'):
        self.text(k,x,y,w,h,role,'muted')
        self.text(v,x,y,w,h,role,color,'right')

    def validate(self):
        for glyph in self.regions:
            for key,rect in self.blocks.items():
                assert not overlap(glyph['ink'],rect), (key,glyph)
        assert len([t for t in self.targets.values() if t['state']=='focus'])<=1
        if self.targets: assert any(t['enabled'] for t in self.targets.values())

    def composite(self):
        overlay = Image.new('RGBA',self.view.size)
        for layer in self.parts.values(): overlay.alpha_composite(layer)
        return overlay

    def header(self,title,lv,xp=0):
        self.plate('panel',*SPEC['modal'])
        self.mark('bell-clasp',*SPEC['clasp'][:2])
        self.text(title,*SPEC['title'],'title','brass')
        self.text(f'剑士    Lv.{lv}',400,104,172,44,'heading')
        need=int(levels[lv]['ExpToNext'])
        assert xp==0 if need==0 else 0<=xp<need
        self.text('经验',576,104,52,44,'body','muted')
        self.mat(632,118,294,16,'ink')
        self.mat(634,120,290,12,'raised')
        self.mat(634,120,290,10,'well')
        fill=round(143*xp/need)*2 if need else 286
        if fill:
            self.mat(636,122,fill,8,'aqua')
            self.mat(636,122,fill,2,'highlight')
        for d in range(1,5): self.mat(636+56*d,120,2,12,'ink')
        self.text(f'{xp} / {need}' if need else '已满级',936,104,132,44,'body','aqua','right')
        self.btn('close','关闭',*SPEC['close'][:3])
        self.separator(*SPEC['rule'][:3])
