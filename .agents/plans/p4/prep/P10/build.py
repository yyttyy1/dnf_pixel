"""python -B build.py: export P10, with J47 sprite paths and J55 RLE skin masks."""
import sys
sys.dont_write_bytecode = True
from source import (OUT, NEXT, SIZE, OFFSET, J47, WIND, J14_SIZE, empty, alpha, delta, stack,
                    crossing, unlocked, tracks, C, take, json)
from steel import project
import importlib.util

spec = importlib.util.spec_from_file_location('j55', NEXT/'J55/build.py')
skin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(skin)
SWORD = 'swordsman'
RAMP = skin.ramp(skin.SOURCE[SWORD])
# J14's hand and arm swatches, including both line and lit side. The clasp,
# collar, brass piping and glove whites are independent of these two ramps.
SKIN = set(RAMP[:6]) | set(skin.ramp('693125 b75a42 e8946e 703126 ed9068 ffcfab 5d2921 '
                                    'db7650 ffbd91 5b2b28 ee8c65 ffcdad df815b ffcdaa'))


def palette(used, masks):
    tones = [dict(id='original', name='原色', swatch='#ffcba8')]
    maps = {'original':{skin.rgb(c):skin.rgb(c) for c in sorted(used)}}
    for name, label, ramp in skin.RAMPS:
        dest = skin.ramp(ramp)
        tones.append(dict(id=name, name=label, swatch=skin.rgb(dest[5])))
        maps[name] = {skin.rgb(c):skin.shade(c,RAMP,dest) for c in sorted(used)}
    return dict(width=256,height=192,tones=tones,maps={SWORD:maps},masks={SWORD:masks})


def spans(im, exclude, used):
    runs = []
    if im.getbbox():
        l,t,r,b = im.getbbox()
        pixels, skip = im.load(), exclude.load()
        for y in range(t,b):
            for x in range(l,r):
                c = pixels[x,y]
                if not c[3] or skip[x,y]: continue
                color = bytes(c[:3])
                if color not in SKIN: continue
                used.add(color)
                i = 256*y+x
                if runs and runs[-2]+runs[-1]==i: runs[-1]+=1
                else: runs.extend((i,1))
    return runs


def save(path, im):
    target = OUT/path
    target.parent.mkdir(exist_ok=True,parents=True)
    im.save(target)
    return path


def art(row, ref, track, used, masks):
    tag = row['id']
    is_cut = 'crossing' in row
    dx,dy = (0,0) if is_cut else OFFSET
    row.update(source=ref, canvas=list(SIZE), foot=[128,180], sourceOffset=[dx,dy], weaponBehind=False)
    for k in ('gripMain','gripOff','gesture','guard','tip','pommel'):
        p = ref.get(k)
        row[k] = [p[0]+dx, p[1]+dy] if p else None
    if is_cut:
        looks, hand, cuff, exp, row['feet'], row['weaponBehind'] = crossing(*track)
        i = row['frame']
        wind, color = WIND(row['crossing']-1, i)
        ghost = dict(offset=[-25,0], rgb=color, alpha=46, source='composedActor') if 2<=i<=5 else None
        row['fx'] = dict(canvas=SIZE, foot=ref['foot'], back=save(f'fx/{tag}/back.png',wind), ghost=ghost)
    else:
        looks, hand, cuff, exp, layers = unlocked(*track)
        row['feet'] = {'root':row['foot']}
        row['fx'] = dict(canvas=J14_SIZE, foot=ref['foot'])
        for name, pic in zip(('back','front','overHands','tipLight','tipOcclusion'), layers, strict=True):
            row['fx'][name] = save(f'fx/{tag}/{name}.png',pic) if pic.getbbox() else None
    def bodypart(name, im):
        path = save(f'parts/{tag}/{name}.png', im)
        masks['P10/'+path] = spans(im,exp,used)
        return path
    panel = C.lighter(delta(*looks.values()), cuff)
    assert not C.multiply(hand,panel).getbbox()
    back = C.subtract(panel,cuff)
    bare = looks['base']
    body = take(bare,C.invert(C.lighter(panel,hand)))
    hands = take(bare,hand)
    row.update(body=bodypart('body',body),hands=bodypart('hands',hands),sleeves={},weapons={})
    for k,im in looks.items():
        a,b = take(im,back),take(im,cuff)
        assert not delta(stack(body,a,b,hands),im).getbbox(),tag
        row['sleeves'][k] = dict(back=bodypart(k+'-back',a),front=bodypart(k+'-front',b))
    for w in J47['weapons']:
        k = w['id']
        if k=='none':
            row['weapons'][k] = dict(image='parts/none.png',guard=None,tip=None,pommel=None)
            continue
        sword,tip = project(k,row)
        row['weapons'][k] = dict(image=save(f'parts/{tag}/{k}.png',sword),guard=row['guard'],tip=tip,
                                 pommel=row['pommel'],mountMain=row['gripMain'],mountOff=row['gripOff'])
    return row


def build():
    save('parts/none.png',empty())
    used,masks = set(),{}
    data = {k:v for k,v in J47.items() if k!='frames'}
    data.update(foot=[128,180],crossingHz=120,skin='palette.json',
                wind=dict(resource='P4/mobility/wind',cell=[80,80],rows=[0,3],frameMs=50,clock='ElapsedMs'))
    data['frames'] = [art(row,ref,track,used,masks) for row,ref,track in tracks()]
    assert len(data['frames']) == len({f['key'] for f in data['frames']}) == 87
    for name, obj in (('index', data), ('palette', palette(used,masks))):
        text = json.dumps(obj, ensure_ascii=False, separators=(',',':'))
        (OUT/f'{name}.json').write_text(text+'\n','utf8',newline='\n')
    print(len(data['frames']), 'poses,', len(masks), 'skin mask paths,',len(used),'swatches')


if __name__=='__main__': build()
