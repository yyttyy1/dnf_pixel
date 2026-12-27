"""Offline, delivery-only check; --seal writes a new immutable-by-convention hash list."""
import sys, io, hashlib, json, zipfile, xml.etree.ElementTree as ET
from PIL import Image,ImageSequence
from motion import CAST,OUT,AG,REF,COUNT,TICK

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rgba(path):return Image.open(path).convert('RGBA')
def matching(a,b):return a.size==b.size and a.tobytes()==b.tobytes()
def verify(tag):
    base=rgba(REF/'sprites'/f'{tag}.png')
    atlas=rgba(OUT/'atlas'/f'{tag}.png')
    assert atlas.size==(64*COUNT,64)
    with zipfile.ZipFile(OUT/'layers'/f'{tag}.ora') as doc:
        root=ET.fromstring(doc.read('stack.xml'))
        rebuilt=Image.new('RGBA',atlas.size)
        layers=root.findall('./stack/layer')
        assert len(layers)>=7
        for layer in reversed(layers):
            part=rgba(io.BytesIO(doc.read(layer.attrib['src'])))
            rebuilt.alpha_composite(part)
        assert matching(atlas,rebuilt) and matching(atlas,rgba(io.BytesIO(doc.read('mergedimage.png'))))
    data=json.loads((OUT/'timing'/f'{tag}.json').read_text(encoding='utf8'))
    assert data['worldFoot']==list(CAST[tag][2:4]) and data['footEdge']==[32,58]
    assert data['skin']==tag and data['npc']==CAST[tag][0]
    assert len(data['frames'])==COUNT and sum(s['ms'] for s in data['frames'])==2880
    stills=[];top=64
    for i,row in enumerate(data['frames']):
        frame=rgba(OUT/'frames'/tag/f'{i:02}.png');stills.append(frame)
        assert row['index']==i and row['ms']==TICK and row['blenderFrame']==i*3
        assert matching(frame,atlas.crop((i*64,0,(i+1)*64,64)))
        assert {c for _,c in frame.getchannel('A').getcolors()}=={0,255}
        assert matching(frame.crop((0,57,64,64)),base.crop((0,57,64,64)))
        l,t,r,b=frame.getbbox();top=min(top,t)
        assert l>=1 and t>=1 and r<=63 and b==58
        for key,(u,v) in row['sockets'].items():
            assert frame.getpixel((round(u),round(v)))[3],(tag,i,key)
        if tag=='03B':assert row['sockets']['ground']==[45,57]
    assert matching(stills[0],base) and matching(stills[-1],stills[0])
    loop=Image.open(OUT/'review'/f'{tag}.gif');n=0
    assert loop.info['loop']==0
    for gif in ImageSequence.Iterator(loop):
        ms=gif.info['duration'];assert ms%TICK==0
        for _ in range(ms//TICK):
            assert matching(gif.convert('RGBA'),stills[n]),(tag,'GIF',n)
            n+=1
    assert n==COUNT
    print(tag, 'PNG, ORA, atlas and GIF match;', n*TICK, 'ms;', top+1, 'px to caption')

if __name__=='__main__':
    for tag in CAST: verify(tag)
    assert len(list((OUT/'models').glob('*.blend')))==len(CAST)
    for review in ['street-1x.png','street-1x.gif','actors-4x.gif']:
        im=Image.open(OUT/'review'/review)
        assert sum(f.info['duration'] for f in ImageSequence.Iterator(im))==COUNT*TICK
    hashes={p.relative_to(OUT).as_posix():digest(p) for p in sorted(OUT.rglob('*'))
            if p.is_file() and p.suffix!='.pyc' and p.name not in ('sha256.json','progress.md')}
    inputs=[AG/'art/maps/dusk-town-rework-v1/production-a/districts-v02/world.png']
    for tag in CAST:inputs += [REF/'source/layers'/f'{tag}.ora',REF/'sprites'/f'{tag}.png']
    manifest=dict(inputs={p.relative_to(AG).as_posix():digest(p) for p in inputs},outputs=hashes)
    path=OUT/'sha256.json'
    if sys.argv[1:]==['--seal']:path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
    else:assert manifest==json.loads(path.read_text(encoding='utf8')),'delivery file or input changed'
    print(len(inputs),'original inputs;',len(hashes),'delivered files;',digest(path))
