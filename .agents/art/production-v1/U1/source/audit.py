"""Read current game labels, measure proofs, and check Unicode cmap directly."""
import csv
import hashlib
import json
from pathlib import Path
import re
from struct import unpack_from
import string
from PIL import Image, ImageDraw, ImageColor, ImageFont
from kit import BASE, ROOT, P, PARTS, NEAR, build, nine
from proof import CHECK, MAP, FONTS, font, repair, states, data

SCRIPTS = ROOT/'Assets/Scripts'
H7 = ROOT/'.agents/art/swordsman/2026-12-25/H7'
ART = ROOT/'.agents/art/maps/dusk-town-rework-v1'
SIZES = [(1280,720),(1920,1200),(1024,768)]


def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def coverage(path,index,chars):
    """Direct glyph ID lookup, no OS font fallback; current strings are all BMP."""
    buf=path.read_bytes()
    def u(pos): return unpack_from('>H',buf,pos)[0]
    def n(pos): return unpack_from('>I',buf,pos)[0]
    sfnt=n(12+index*4) if buf[:4]==b'ttcf' else 0
    tables={buf[p:p+4]:n(p+8) for p in range(sfnt+12,sfnt+12+16*u(sfnt+4),16)}
    base=tables[b'cmap']
    subs=[]
    for pos in range(base+4,base+4+8*u(base+2),8):
        p=base+n(pos+4)
        if u(pos)==0 or u(pos)==3 and u(pos+2) in (1,10):
            if u(p) in (4,12) and p not in subs: subs.append(p)
    assert subs
    glyphs={}
    for p in subs:
        if u(p)==12:
            for g in range(p+16,p+16+12*n(p+12),12):
                for code in range(n(g),min(n(g+4)+1,65536)):
                    glyphs[code]=n(g+8)+code-n(g)
        else:
            count=u(p+6)//2
            for j in range(count):
                ends=p+14+j*2
                starts=ends+count*2+2
                delta=starts+count*2
                offsets=delta+count*2
                start=u(starts)
                for code in range(start,u(ends)+1):
                    value=u(offsets+u(offsets)+(code-start)*2) if u(offsets) else code
                    if value: glyphs[code]=(value+u(delta))&65535
    face=ImageFont.truetype(str(path),18,index=index)
    return {'face':' '.join(face.getname()),'file':path.name,'index':index,'sha256':digest(path),
            'missing':''.join(c for c in chars if not glyphs.get(ord(c),0))}


def fonts(pages):
    # Conservative string superset: actual literals, including technical ones,
    # but no source comments. All configs, including note fields, are counted.
    srclist=sorted(p for p in SCRIPTS.rglob('*.cs') if 'Editor' not in p.parts)
    csvlist=sorted((ROOT/'Config').glob('*.csv'))
    sample=string.printable
    for path in srclist:
        sample+=''.join(re.findall(r'"((?:[^"\\\n]|\\.)*)"',path.read_text('utf-8-sig')))
    for path in csvlist:
        sample+=path.read_text('utf-8-sig')
    sample+=''.join(run['text'] for page in pages for run in page['layout'])+'　'
    chars=''.join(sorted(set(c for c in sample if c.isprintable() or c=='　')))
    assert all(ord(c)<=65535 for c in chars)
    faces=[coverage(Path(FONTS)/file,index,chars) for file,index in
           [('msyh.ttc',0),('msyhbd.ttc',0),('msyh.ttc',1),('simhei.ttf',0),('arial.ttf',0)]]
    with (CHECK/'glyphs.csv').open('w',encoding='utf-8',newline='') as f:
        out=csv.writer(f)
        out.writerow(['unicode','char']+[face['face'] for face in faces])
        for ch in chars:
            out.writerow([f'U+{ord(ch):04X}',ch]+[int(ch not in face['missing']) for face in faces])
    return {'CsFiles':len(srclist),'csvFiles':len(csvlist),'unique':len(chars),
            'han':sum(0x4e00<=ord(c)<=0x9fff for c in chars),'fonts':faces}


def labels():
    cs=(SCRIPTS/'Input/InputKey.cs').read_text('utf-8-sig')
    keys=re.findall(r'InputKey\.(\w+)',cs.split('[] All = {')[1].split('};')[0])
    mapping={key:json.loads(label) for key,label in
             re.findall(r'case InputKey\.(\w+): return (".*?");',cs)}
    values=[mapping.get(key,key.removeprefix('Digit')) for key in keys]
    names=[r['Name'] for path in (ROOT/'Config').glob('*.csv') for r in data(path.stem) if 'Name' in r]
    world=data('WorldInteractable')
    prompts=[r['Prompt'] for r in world]
    game=(SCRIPTS/'Adventure/M3TownGame.cs').read_text('utf-8-sig')
    prompts.extend(re.findall('return "(.+?)";',game.split('string PromptFor(')[1].split('}')[0]))
    assert len(prompts)==11
    report=[]
    for w,h in SIZES:
        s=min(w/1280,h/720)
        def row(kind,strings,size,bold,limit):
            face=font(round(s*size),bold)
            def width(text):
                l,_,r,_=face.getbbox(text)
                return r-l
            value=max(strings,key=width)
            if limit: assert width(value)<=round(s*limit),(value,width(value),limit)
            report.append({'window':[w,h],'case':kind,'n':len(strings),'text':value,'width':width(value),
                           'limit':round(limit*s) if limit else None, 'px':face.size})
        row('config_name',names,22,True,316)
        row('item',[r['Name'] for r in data('Item')],18,False,122)
        row('key',values,16,True,108)
        row('none',[mapping['None']],16,True,108)
        row('legacy_training_30',values,17,True,None)
        row('legacy_combat_27',values,14,True,None)
        row('interact',[f' [{key}] {p}' for p in prompts for key in values+[mapping['None']]],18,False,476)
        row('description',[r['Description'] for r in world],18,False,820)
        row('confirm',[r['ConfirmText'] for r in world],18,False,656)
        row('rebind',[f'正在录入「{name}」：请按新键，Esc 取消本次录入' for name in re.findall(
            '"([^"]+)", InputKey.\\w+, true,',(SCRIPTS/'Input/InputActionCatalog.cs').read_text('utf-8-sig'))],22,True,760)
        row('max_quantity',['× 2147483647'],22,True,258)
    return report


def variants():
    tests=0
    for key,(w,h,edge) in PARTS.items():
        im=Image.open(BASE/'png'/f'{key}.png')
        assert im.mode=='RGBA' and im.size==(w,h)
        assert set(im.getchannel('A').tobytes())=={0,255}
        if not edge:continue
        assert nine(key,im.size,1).tobytes()==im.tobytes()
        for s in (1.6,2,3):
            for size in ((w+1,h+3),(w*12,h*3),(w*3,h*14)):
                W,H=(round(v*s) for v in size)
                out=nine(key,(W,H),s)
                e=round(s*edge)
                for ix in (0,1):
                    for iy in (0,1):
                        x,y=(w-edge)*ix,(h-edge)*iy
                        X,Y=(W-e)*ix,(H-e)*iy
                        raw=im.crop((x,y,x+edge,y+edge)).resize((e,e),NEAR)
                        assert raw.tobytes()==out.crop((X,Y,X+e,Y+e)).tobytes()
                interior=out.crop((e,e,W-e,H-e)).getchannel('A')
                expected=0 if key=='focus' else 255
                assert interior.getextrema()==(expected,expected)
                tests+=1
    return tests


def board():
    files=[*PARTS,'bell-clasp','selected']
    sheet=Image.new('RGB',(960,534),P['well'])
    dr=ImageDraw.Draw(sheet)
    for i,key in enumerate(files):
        x,y=(i%6)*160,(i//6)*146
        im=Image.open(BASE/'png'/f'{key}.png')
        tile=im.resize((im.width*4,im.height*4),NEAR)
        dr.rectangle((x+6,y+8,x+153,y+115),fill=P['face'] if key not in ['cursor','lock','caret','selected'] else P['rim'])
        sheet.paste(tile,(x+80-tile.width//2,y+62-tile.height//2),tile)
        dr.text((x+80,y+130),key,font=font(14),fill=P['text'],anchor='mm')
    for i,(key,c) in enumerate(P.items()):
        x,y=(i%13)*74,(i//13)*46+440
        dr.rectangle((x+5,y,x+66,y+22),fill=c,outline=P['raised'])
        dr.text((x+36,y+33),key,font=font(12),fill=P['text'],anchor='mm')
    sheet.save(CHECK/'pixels-4x.png')


def readings():
    def lum(token):
        channels=[n/255 for n in ImageColor.getrgb(P[token])]
        return sum(k*(ch/12.92 if ch<=0.04045 else ((ch+.055)/1.055)**2.4)
                   for k,ch in zip((.2126,.7152,.0722),channels))
    pairs={}
    for text,bg in [('text','panel'),('text','face'),('text','raised'),('text','blue'),
                    ('text','alertBase'),('disabled','panel'),('muted','panel'),('ink','text'),
                    ('brass','panel'),('aqua','panel'),('danger','panel')]:
        lo,hi=sorted((lum(text),lum(bg)))
        pairs[f'{text}/{bg}']=round((hi+.05)/(lo+.05),2)
    assert min(pairs.values())>=4.5
    return pairs


def main():
    CHECK.mkdir(exist_ok=True)
    build()
    board()
    pages=[fn(*size) for size in SIZES for fn in (repair,states)]
    report={'version':'U1.1','layouts':pages,'textRuns':sum(len(p['layout']) for p in pages),
            'fontAudit':fonts(pages),'widest':labels(),'nineCases':variants(),'foregroundContrast':readings()}
    used=set(''.join(t['text'] for page in pages for t in page['layout']))
    for face in report['fontAudit']['fonts'][:2]:
        assert not set(face['missing']) & used
    sources=[H7/'scale.json',H7/'palette.csv',MAP,ART/'concepts-v2/concept-a.png',
             ART/'production-a/hud-trial/progress.md',BASE/'ui.json',BASE/'CONTRACT.md',
             *sorted((BASE/'source').glob('*.py')),*sorted((ROOT/'Config').glob('*.csv')),
             *sorted((SCRIPTS/'Adventure').glob('*Hud.cs')),SCRIPTS/'Training/TrainingHud.cs',
             SCRIPTS/'Input/InputKey.cs',SCRIPTS/'Input/InputActionCatalog.cs',SCRIPTS/'Input/KeyBindingOverlay.cs']
    report['sha256']={p.relative_to(ROOT).as_posix():digest(p) for p in
                      sources+sorted((BASE/'png').glob('*.png'))+sorted(CHECK.glob('*.png'))+[CHECK/'glyphs.csv']}
    (CHECK/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('layout runs:',report['textRuns'],'nine-slices:',report['nineCases'],'contrast:',report['foregroundContrast'])
    audit=report['fontAudit']
    print('files:',audit['CsFiles'],audit['csvFiles'],'chars:',audit['unique'],'han:',audit['han'])
    print([(f['face'],len(f['missing'])) for f in audit['fonts']])


if __name__=='__main__': main()
