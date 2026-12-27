"""Extract just the poses shown by the file:// studio, including their true layer ordering."""
import base64
import io
import json
from PIL import Image
from atlas import ART, HERE, SKINS, atlas
from check import load

VIEWS = [('idle',v,0,label) for v,label in zip(['angled','right','back','left','front'],['斜侧','右侧','背面','左侧','正面'])]
ACTIONS = {
    'swordsman': [('move','X',16,'横斩'),('battle','A',12,'追斩')],
    'summoner': [('action','action',44,'唤焰'),('action','action',102,'召雾')],
}


def ordered(frame,tone):
    def fx(name, common=None):
        return (frame.get(name) or [frame.get(common,-1)])[0]
    yield fx('rearByWeapon','rearFx')
    yield fx('ghosts')
    if frame['behind']:
        yield frame['weapon'][0]
    yield frame['body'][tone]
    yield frame['back'][tone]
    yield frame.get('underBlade',-1)
    yield fx('glints')
    if not frame['behind']:
        yield frame['weapon'][0]
    yield frame['front'][tone]
    yield frame['hands'][tone]
    yield fx('frontByWeapon','frontFx')


def encode(raw):
    return base64.b64encode(raw).decode('ascii')


def png(image):
    blob=io.BytesIO()
    image.save(blob,'PNG')
    return encode(blob.getvalue())


def layer_data(book,key,n,spec,patches):
    raw = book.cell(n)
    c = book.cells[n]
    row = dict(x=c['dx'],y=-c['dy']-c['h'],png=png(raw))
    result = raw.copy()
    if n in book.groups:
        mask = book.mask(n)
        group = book.groups[n][1]
        patch = patches.get((key,group))
        if patch:
            row['patch']=next(p['file'] for p in spec['patches'] if p['atlas']==key and p['cell'] in group)
        table={bytes.fromhex(item['from']):(i,bytes.fromhex(item['to'])) for i,item in enumerate(spec['colors'])}
        indices = {}
        for idx, flag in enumerate(mask.tobytes()):
            if not flag:
                continue
            pt = idx%raw.width,idx//raw.width
            if patch and patch.getpixel(pt)[3]:
                result.putpixel(pt,(*patch.getpixel(pt)[:3],255))
                continue
            match = table.get(bytes(raw.getpixel(pt)[:3]))
            if match:
                i,to=match
                indices.setdefault(i,[]).append(idx)
                result.putpixel(pt,(*to,255))
        if indices:
            row['paint']=indices
        assert raw.getchannel('A').tobytes()==result.getchannel('A').tobytes()
    return row,(raw,result)


def pack(folder):
    spec,patches=load(folder)
    actor=spec['actor']
    files={p['file']:encode((folder/p['file']).read_bytes()) for p in spec['patches']}
    clips=[]
    cells={}
    sprites={}
    images=[]
    for key,clip,index,title in VIEWS+ACTIONS[actor]:
        book=atlas(actor,key)
        frame=book.frames[clip][index]
        rows=[]
        for tone in range(6):
            layers=[]
            pair = [Image.new('RGBA',(256,192)) for _ in range(2)]
            for n in ordered(frame,tone):
                if n<1:
                    continue
                uid=f'{key}:{n}'
                if uid not in cells:
                    cells[uid],sprites[uid]=layer_data(book,key,n,spec,patches)
                part=cells[uid]
                for mode,canvas in enumerate(pair):
                    canvas.alpha_composite(sprites[uid][mode],(128+part['x'],180+part['y']))
                layers.append(uid)
            assert pair[0].tobytes()!=pair[1].tobytes(), (actor,clip,index,tone,'no visible change')
            assert pair[0].getchannel('A').tobytes()==pair[1].getchannel('A').tobytes()
            if tone==0:
                images.append(pair)
            rows.append(layers)
        clips.append(dict(title=title,layers=rows))
    print(spec['id'],len(cells),'cells',len(clips)*6,'pairs with visible changes and unchanged alpha')
    return dict(spec=spec,files=files,cells=cells,clips=clips),images


def make_template():
    out=HERE/'author'
    out.mkdir(exist_ok=True)
    book=atlas('swordsman','idle')
    book.cell(217).save(out/'back-217-base.png')
    mask=book.mask(217)
    masked=Image.new('RGBA',mask.size,'#31DBBF')
    masked.putalpha(mask)
    masked.save(out/'back-217-allowed.png')
    folder=out/'first-star'
    folder.mkdir(exist_ok=True)
    spec=dict(schema=1,id='first-star',name='初星',actor='summoner',colors=[{'from':'12A299','to':'BF6CF1'}],patches=[])
    (folder/'skin.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    load(folder)


if __name__=='__main__':
    make_template()
    studio=[]
    for folder in sorted(SKINS.iterdir()):
        obj,_=pack(folder)
        studio.append(obj)
    stage=Image.open(ART/'court/field.png').convert('RGB').crop((315,80,780,530))
    stage.save(HERE/'stage.png')
    (HERE/'sheets.js').write_text('const outfits='+json.dumps(studio,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8',newline='\n')
