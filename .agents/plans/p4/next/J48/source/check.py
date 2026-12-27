"""Verify the exported PNG files against independent J38 atlases, including the empty slot."""
import json
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
from PIL import Image, ImageChops

OUT=Path(__file__).resolve().parents[1]
J38=OUT.parent/'J38'
G08=OUT.parent/'G08/Assets/Campaign/Runtime/Progression/SummonGrowth.cs'
J46=OUT.parent/'J46/visuals.csv'
SHEETS=J38/'Assets/Resources/P4/J38'


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def join(*layers):
    image=layers[0].copy()
    for overlay in layers[1:]: image.alpha_composite(overlay)
    return image


def verify():
    book=read(OUT/'index.json')
    script=(OUT/'index.js').read_text(encoding='utf8').strip()
    assert script.startswith('window.J48 = ') and script.endswith(';')
    assert json.loads(script[len('window.J48 = '):-1])==book
    bridge=read(OUT/'bridge.json')
    assert book['weapons']==bridge['weapons'] and book['ground']==[128,179.5]
    assert book['pivot']==[128,192] and [book['width'],book['height']]==[256,192]
    items={w['id']:w['name'] for w in book['weapons']}
    growth=G08.read_text(encoding='utf-8-sig')
    for item,name in items.items():
        if item!='none':assert f'"{item}" => "{name}"' in growth
    assert set(items)=={'none','worn_staff','watchman_staff','tempered_staff','gatebreaker_staff'}
    for side in (-1,1):
        for action,n in [('idle',60),('walk',8),('run',8)]:
            rows=[r for r in book['frames'] if r['side']==side and r['action']==action]
            assert [r['ms'] for r in rows]==list(range(0,n*100,100))
    atlas=read(J38/'atlas.json')
    frames=book['frames']+bridge['frames']
    assert len({r['id'] for r in frames})==len(frames)==216
    assert {r['key'] for r in frames}=={f'summoner/town/{k}/{i:02}' for k,clip in atlas['clips'].items()
                                       for i in range(len(clip))}
    source_paths=[G08,J46,J38/'atlas.json',*(J38/'source'/f for f in ('poses.py','idle_layers.py','clips.py'))]
    files=set()

    @lru_cache(maxsize=80)
    def layer(name):
        path=OUT/name
        assert path.resolve().is_relative_to(OUT/'layers') and path.suffix=='.png'
        files.add(name)
        with Image.open(path) as m:
            assert m.mode=='RGBA' and m.size==(256,192) and not any(m.getchannel(3).histogram()[1:255]),name
            return m.copy()

    @lru_cache(maxsize=6)
    def sheet(stem):
        path=SHEETS/(stem+'.png')
        source_paths.append(path)
        with Image.open(path) as atlas_image: return atlas_image.copy()

    visible={item:[] for item in items if item!='none'}
    checks=0
    by_clip={clip:page for page in ('idle','motion','bridge') for clip in atlas[page]}
    for row in frames:
        key=row['key']
        clip=row['clip']
        page=by_clip[clip]
        info=atlas['clips'][clip][int(key.split('/')[-1])]
        grip=tuple(row['gripMain'])
        assert row['gripMain']==info['grip'] and row['gripOff'] is None and row['gesture']==info['gesture']
        assert row['turn']==info['weaponTurnDeg'] and row['dx']==info['dx']
        assert row['durationMs']==info['ms']==100 and set(row['weapons'])==set(items)
        x,y=info['slot']%8*256,info['slot']//8*192
        def tile(group=''):
            stem=page+'-'+group if group else page
            if page=='motion' and group in ('spirit','fx'):stem=group
            return sheet(stem).crop((x,y,x+256,y+192))
        back=layer(row['body']);front=layer(row['hands'])
        spirit=join(tile('spirit'),tile('fx'))
        assert back.tobytes()==tile('behindweapon').tobytes(),key
        assert front.tobytes()==join(tile('infrontofweapon'),spirit).tobytes(),key
        assert front.getpixel(grip)[3]==255,key
        empty=join(back,front)
        versions=set();outlines=set()
        for item,w in row['weapons'].items():
            m=layer(w['image']); final=join(back,m,front)
            versions.add(sha256(final.tobytes()).digest())
            assert final.getpixel(grip)==front.getpixel(grip),key
            if item=='none':
                assert m.tobytes()==bytes(256*192*4) and final.tobytes()==empty.tobytes()
                assert w['bow']==w['teeth']==w['tip']==None
            else:
                bounds=m.getbbox()
                assert bounds and 0<bounds[0]<bounds[2]<256 and 0<bounds[1]<bounds[3]<180,(item,key,bounds)
                assert w['bow']==w['tip'] and m.getpixel(tuple(w['bow']))[3]==255
                u,v=w['teeth'];assert m.crop((u-1,v-1,u+2,v+2)).getbbox(),(item,key)
                assert m.getpixel(grip)[3]==255,key
                assert not ImageChops.multiply(m.getchannel(3),spirit.getchannel(3)).getbbox(),(item,key)
                mask=ImageChops.subtract(m.getchannel(3),front.getchannel(3))
                outlines.add(sha256(mask.tobytes()).digest())
                visible[item].append(mask.histogram()[255])
                assert visible[item][-1]>=100,(item,key)
                if item=='worn_staff':
                    assert w['bow']==info['weaponBow'] and w['teeth']==info['weaponTip']
                    assert m.tobytes()==tile('weapon').tobytes()
                    assert final.tobytes()==join(tile(),spirit).tobytes(),key
            checks+=1
        assert len(versions)==5 and len(outlines)==4,key
    assert files=={p.relative_to(OUT).as_posix() for p in (OUT/'layers').rglob('*.png')}
    report=dict(main=len(book['frames']),bridge=len(bridge['frames']),uniqueKeys=len({r['key'] for r in frames}),
                pngs=len(files),compositions=checks,trainingExact=True,unarmedExact=True,gripCovered=True,
                spiritOverlap=0,distinctSilhouettes=4,minVisiblePixels={k:min(v) for k,v in visible.items()})
    print(report)
    for name,data in [('checks.json',report),('inputs.json',{p.relative_to(OUT.parent).as_posix():sha256(p.read_bytes()).hexdigest()
                                                           for p in sorted(set(source_paths))})]:
        (OUT/name).write_text(json.dumps(data,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':verify()
