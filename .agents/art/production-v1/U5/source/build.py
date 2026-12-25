"""Regenerate U5 only. Run `python -B .agents/art/production-v1/U5/source/build.py`."""
import json
from pathlib import Path
from PIL import Image
from art import ROOT, PNG, HERE, U1, CHECK, P, NEAR, CAPS, raster, cap
from catalog import LABEL, TABLE, RESERVED, FLOW, SCRIPTS, capture
from screens import PAGES, MAP, BATTLE, render
from proof import font
from audit import coverage, digest, FONTS

SIZES = [(1280,720),(1024,768),(800,450)]
SHELLS = HERE/'layers'


def write(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def images():
    originals=raster()
    gallery=Image.new('RGBA',(7*120,2*120),P['well'])
    for i,img in enumerate(originals.values()):
        w,h=img.width*4,img.height*4
        gallery.alpha_composite(img.resize((w,h),NEAR),(i%7*120+(120-w)//2,i//7*120+(120-h)//2))
    gallery.convert('RGB').save(CHECK/'pixels-4x.png')
    cases=0
    for name in CAPS:
        for w,h in SIZES:
            scale=min(w/1280,h/720)
            u=lambda v:round(scale*v)
            for width in [36,60,128]:
                img=cap(name,(u(width),u(32)),2*scale)
                d=u(10)
                assert img.getchannel('A').crop((d,d,img.width-d,img.height-d)).getextrema()==(255,255)
                for a in (0,1):
                    for b in (0,1):
                        x,y=a*6,b*6
                        xx,yy=a*(img.width-d),b*(img.height-d)
                        expected=originals[name].crop((x,y,x+5,y+5)).resize((d,d),NEAR)
                        actual=img.crop((xx,yy,xx+d,yy+d))
                        assert actual.tobytes()==expected.tobytes()
                cases+=1
    return {'originals':len(originals),'corner_and_center_checks':cases}


def stress(w,h):
    s=min(w/1280,h/720)
    def measure(strings,size,limit):
        face=font(round(size*s),True)
        def width(t):
            left,_,right,_=face.getbbox(t)
            return right-left
        text=max(strings,key=width)
        assert width(text)<=round(limit*s)
        return {'n':len(strings),'widest':text,'ink':width(text),'limit':round(limit*s)}
    return {'keys':measure(list(LABEL.values()),16,108),
            'prompts':measure([capture.format(i['label']) for i in TABLE.values()],22,890)}


def audit_page(name,p):
    focus=[i['id'] for i in p.controls if i['focus']]
    assert len(focus)==int(name!='controls')
    if name=='conflict':
        assert focus==['cancel'] and [i['id'] for i in p.controls]==['swap','overwrite','cancel']
    if name in FLOW:
        assert [i['id'] for i in p.controls] == [v['id'] for v in TABLE.values()]+['restore','close']
    for i,hit in enumerate(p.controls):
        x,y,r,b=hit['rect']
        d=4 if hit['focus'] else 0
        assert x-d>=0 and y-d>=0 and r+d<=1280 and b+d<=720 and b-y==44 and r-x>=96
        for other in p.controls[:i]:
            l,t,u,v=other['rect']
            pad=4 if d or other['focus'] else 0
            assert max(x-u,l-r,y-v,t-b)>=pad,(name,hit,other)
    return focus


def main():
    report=images()
    SHELLS.mkdir(exist_ok=True)
    glyphs=set(''.join(LABEL.values()))
    report.update(version='U5.1',kit='U1.1',listed=TABLE,reserved=sorted(RESERVED),windows={})
    total=0
    for w,h in SIZES:
        sz=f'{w}x{h}'
        stats=report['windows'][sz]=stress(w,h)
        stats['pages']={}
        for name in PAGES:
            p=render(name,w,h)
            focus=audit_page(name,p)
            file=f'{name}-{sz}.png'
            p.screen.alpha_composite(p.composite(),p.origin)
            p.screen.convert('RGB').save(CHECK/file,optimize=True)
            for run in p.regions:
                glyphs.update(run['text'])
            total+=len(p.regions)
            stats['offset'],stats['view']=p.origin,p.view.size
            stats['pages'][name]={'focus':focus,'controls':len(p.controls),'runs':len(p.regions)}
            if sz=='1280x720':
                # No scene, scrim or lettering in the RGBA output. Layout remains editable.
                assert p.view.getchannel('A').getextrema()==(0,255)
                p.view.save(SHELLS/f'{name}.png')
                write(SHELLS/f'{name}.json',dict(controls=p.controls,parts=p.parts,text=p.regions))
    report.update(runs=total,unique_glyphs=len(glyphs),pages=len(PAGES)*len(SIZES),
                  fonts=[coverage(Path(FONTS)/file,0,sorted(glyphs)) for file in ['msyh.ttc','msyhbd.ttc']])
    assert not any(face['missing'] for face in report['fonts'])
    inputs=[MAP,BATTLE,U1/'ui.json',U1/'CONTRACT.md',*sorted((U1/'source').glob('*.py')),
            *sorted((U1/'png').glob('*.png')),*sorted((SCRIPTS/'Input').glob('*.cs')),
            *sorted((SCRIPTS/'Adventure').glob('*Hud.cs')),SCRIPTS/'Training/TrainingHud.cs']
    report['inputs_sha256']={p.relative_to(ROOT).as_posix():digest(p) for p in inputs}
    outputs=[*sorted((HERE/'source').glob('*.py')),*sorted(PNG.glob('*.png')),*sorted(SHELLS.glob('*')),
             CHECK/'pixels-4x.png',*[CHECK/f'{name}-{sz}.png' for name in PAGES for sz in report['windows']]]
    report['outputs_sha256']={p.relative_to(HERE).as_posix():digest(p) for p in outputs}
    write(CHECK/'report.json',report)
    print({k:report[k] for k in ['pages','runs','unique_glyphs','originals','corner_and_center_checks']})


if __name__=='__main__':
    main()
