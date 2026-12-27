"""python -B .agents/plans/p4/next/J38/source/build.py [--atlas-only]"""
import hashlib
import io
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from PIL import Image, ImageChops
from poses import C, BASE, OUT, ROOT, SRC, MS, TRAVEL, composite, pose
from clips import sequences
from idle_layers import IDLE, idle_frames

ATLAS = OUT/'Assets/Resources/P4/J38'
FRAMES = OUT/'frames'
SIZE = (256,192)
ROWS = ['walk-right','walk-left','run-right','run-left']
STACKS = ['BehindWeapon','Weapon','InFrontOfWeapon']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n', encoding='utf-8',newline='\n')


def png(path, pic):
    pic.save(path)
    with Image.open(path) as file:
        assert file.mode=='RGBA' and file.size==pic.size and file.tobytes()==pic.tobytes(),path


def ora(file, layers, full):
    root = ET.Element('image',w='256',h='192',name=file.stem,version='0.0.3')
    stack = ET.SubElement(root,'stack')
    with zipfile.ZipFile(file,'w') as z:
        def add(path,value):
            if isinstance(value, Image.Image):
                buf = io.BytesIO()
                value.save(buf,format='PNG')
                value = buf.getvalue()
            z.writestr(zipfile.ZipInfo(path,(2026,12,26,0,0,0)),value)
        add('mimetype','image/openraster')
        for idx,(n,k,m) in enumerate(reversed(layers)):
            src = f'data/{idx:02}.png'
            add(src,m)
            ET.SubElement(stack,'layer',name=C.names[k]+' / '+n,src=src,opacity='1.0',
                          visibility='visible',x='0',y='0',**{'composite-op':'svg:src-over'})
        add('stack.xml',ET.tostring(root,encoding='utf-8',xml_declaration=True))
        add('mergedimage.png',full)
        add('Thumbnails/thumbnail.png',full)
    with zipfile.ZipFile(file) as z:
        items = ET.fromstring(z.read('stack.xml')).findall('stack/layer')
        image = C.union(Image.open(io.BytesIO(z.read(x.get('src')))) for x in reversed(items))
        assert image.tobytes()==full.tobytes(),file


def split(layers):
    raw = {n:m for n,k,m in layers}
    grouped = {name:C.union(m for n,k,m in layers if k==idx) for idx,name in enumerate(C.names)}
    slot = list(raw).index('focus')
    grouped['BehindWeapon'] = C.union(m for n,k,m in layers[:slot])
    grouped['InFrontOfWeapon'] = C.union(m for n,k,m in layers[slot+1:] if k<5)
    grouped['Hand'] = raw['palm']
    grouped['Unarmed'] = C.union(grouped[n] for n in ('BehindWeapon','InFrontOfWeapon'))
    grouped['Full'] = C.union(m for n,k,m in layers if k<5)
    return grouped


def atlases(book):
    ATLAS.mkdir(exist_ok=True,parents=True)
    index = {}
    for page,keys in [('motion',ROWS),('idle',['idle']),('bridge',[k for k in book if k not in ROWS+['idle']])]:
        slots = [(key,i) for key in keys for i in range(len(book[key]))]
        rows = (len(slots)+7)//8
        names = {n:Image.new('RGBA',(2048,192*rows)) for n in ['Full','Spirit','FX',*STACKS]}
        for slot,(key,i) in enumerate(slots):
            (stack,joints,markers), dx = book[key][i]
            tiles = split(stack)
            for name, sheet in names.items():
                sheet.paste(tiles[name],(256*(slot%8),192*(slot//8)))
            index.setdefault(key,[]).append(dict(slot=slot,dx=dx,ms=MS,**markers))
        for target,image in names.items():
            if target=='Full':
                filename = page
            elif page=='motion' and target in ['Spirit','FX']:
                filename = target.lower()
            else:
                filename = page+'-'+target.lower()
            png(ATLAS/(filename+'.png'),image)
        check = Image.new('RGBA',names['Full'].size)
        for k in STACKS:
            check.alpha_composite(names[k])
        assert check.tobytes()==names['Full'].tobytes()
    write(OUT/'atlas.json',dict(cell=SIZE,columns=8,origin='top-left',ground=ROOT,
                               motion=ROWS,idle=['idle'],bridge=[k for k in index if k not in ROWS+['idle']],clips=index))


def export(name, sequence, loop):
    report = []
    for i,(data,dx) in enumerate(sequence):
        layers,j,meta = data
        folder = FRAMES/name/f'{i:02}'
        folder.mkdir(parents=True,exist_ok=True)
        raw = {n:m for n,k,m in layers}
        split_images = split(layers)
        for group,m in split_images.items():
            assert m.size==SIZE and not any(m.getchannel(3).histogram()[1:255])
            png(folder/(group+'.png'),m)
        body = split_images['Full']
        full = composite(data)
        assert C.union(split_images[n] for n in STACKS).tobytes()==body.tobytes()
        assert body.tobytes()!=split_images['Unarmed'].tobytes()
        assert all(raw[n].getpixel(tuple(meta['grip']))[3]==255 for n in ('focus','palm'))
        assert raw['focus'].getbbox()[3]<ROOT[1],(name,i)
        x,y = meta['weaponTip']
        assert raw['focus'].crop((x-1,y-1,x+2,y+2)).getbbox(),(name,i,x,y)
        for a,b in [(body,raw['spirit']),(body,raw['fx']),(raw['spirit'],raw['fx'])]:
            assert not ImageChops.multiply(a.getchannel(3),b.getchannel(3)).getbbox(),(name,i)
        contacts = []
        for z,k in enumerate(('near','far')):
            x,y = j[k+'Sole']
            boot = raw[k+'Boot']
            assert boot.getbbox()[3]==y and boot.getpixel((x,y-1))[3] and not boot.getpixel((x,y))[3]
            if y==180-z:
                contacts.append(k)
                if loop or i>0:
                    prev = sequence[i-1][0][1][k+'Sole']
                    if prev[1]==y:
                        assert prev[0]==x+dx,(name,i,k,prev,x,dx)
        for m in [body,full]:
            x,y,r,b = m.getbbox()
            assert 0<x<r<256 and 0<y<b<192
        ora(folder/'source.ora',layers,full)
        frame = dict(frame=i,ms=MS,dx=dx,contacts=contacts,joints=j,**meta)
        write(folder/'anchors.json',dict(code='C3',view=name,canvas=SIZE,PPU=32,pivot=[128,192],
                                        ground=ROOT,bounds=body.getbbox(),order=[[n,C.names[k]] for n,k,m in layers],**frame))
        report.append(frame)
    if name in ROWS:
        a, d = name.split('-')
        repeated = pose(a, 1 if d=='right' else -1, 8)
        assert composite(sequence[0][0]).tobytes()==composite(repeated).tobytes()
        for k in ('near','far'):
            assert sum(k in r['contacts'] for r in report)==(5 if a=='walk' else 3)
        assert [i for i,r in enumerate(report) if not r['contacts']]==([3,7] if a=='run' else [])
        assert abs(sum(r['dx'] for r in report))==sum(TRAVEL[a])
    write(FRAMES/name/'timing.json',dict(ms=MS,loop=loop,ground=ROOT,canvas=SIZE,pivot=[128,192],frames=report))
    return dict(count=len(sequence),ms=MS*len(sequence),loop=loop,travel=sum(r['dx'] for r in report),
                airborne=[i for i,r in enumerate(report) if not r['contacts']])


def main():
    refs = [BASE/'C3/C3.ora',IDLE/'source/C3.ora',SRC,IDLE/'source/idle.py',IDLE/'source/keys.json',
            C.SW/'motion-link-v01/frames/i00.png',C.TW/'districts-v02/world.png',C.TW/'nav-v02/walk-broken.png']
    assert sha(refs[0])==sha(refs[1])=='38b5ccfcc85d5f6b69569b6b3557f396f84e797e08b0d620ce8616fea7e52a68'
    book = sequences()
    book['idle'] = idle_frames()
    atlases(book)
    print('Atlas layers reconstructed:',{k:len(v) for k,v in book.items()},flush=True)
    if '--atlas-only' in sys.argv:
        return
    checks = {k:export(k,v,k in ROWS+['idle']) for k,v in book.items()}
    from review import review
    results = review(book)
    write(OUT/'checks.json', dict(clips=checks,check=['grip/palm/tip','alpha','PNG + ORA roundtrip',
        'spirit/FX separation','weapon removal and stack recomposition','grounded sole and planted travel',
        'loop t0=t800','approved idle match 60x3'],review=results))
    write(OUT/'inputs.json',{p.relative_to(OUT.parents[3]).as_posix():sha(p) for p in refs})
    files = sorted(p for p in OUT.rglob('*') if p.is_file() and p.suffix in ('.png','.gif','.ora','.json','.py'))
    (OUT/'outputs.sha256').write_text(''.join(sha(p)+'  '+p.relative_to(OUT).as_posix()+'\n' for p in files),
                                     encoding='utf8',newline='\n')
    print('OK',len(files),'hashed;',sum(len(v) for v in book.values()),'frames')


if __name__=='__main__':
    main()
