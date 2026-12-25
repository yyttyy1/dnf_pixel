"""Read back the delivered assets; verify the frozen contract and ID bindings."""
import csv, json
from hashlib import sha256
from PIL import Image
from build import PACK, UI, drawings, RGBA

OUT = PACK/'checks'
OUT.mkdir(exist_ok=True)


def read(filename):
    with filename.open('r', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def config(table):
    rows = read(PACK.parents[3]/'Config'/f'{table}.csv')
    fields = {r['Id']:r for r in rows}
    assert len(fields)==len(rows)
    return fields


def check():
    ids = json.loads((PACK/'icons.json').read_text('utf-8'))
    assert UI['version']=='U1.1'
    assert sorted(x['file'] for x in ids.values())==sorted(f'png/{i.name}' for i in (PACK/'png').glob('*.png'))
    bindings=read(PACK/'modifiers.csv')
    rules=config('Modifier')
    assert len(rules)==len(bindings)==7 and len({r['icon'] for r in bindings})==5
    assert {r['id'] for r in bindings}==rules.keys()
    assert {(r['id'],r['item']) for r in bindings}=={(m,i) for i,v in config('Item').items() for m in v['EffectIds'].split('|') if m}
    for r in bindings:
        assert all(r[k.lower()]==v for k,v in rules[r['id']].items()) and r['apply'] and r['clear'], r
        assert ids[r['icon']]['kind']=='status'
    for family, table in [('skill','Skill'),('route','WorldRoute')]:
        assert {k for k,r in ids.items() if r['kind']==family}==config(table).keys()
    detail={}
    seen=set()
    for family,key,title,original in drawings():
        path=PACK/ids[key]['file']
        im=Image.open(path)
        assert im.format=='PNG' and im.mode=='RGBA' and list(im.size)==UI['icons'][family]
        assert ids[key]['name']==title and ids[key]['sourceSize']==list(im.size)
        assert im.tobytes()==original.tobytes() and im.tobytes() not in seen
        seen.add(im.tobytes())
        assert set(im.get_flattened_data()) <= set(RGBA.values()) | {(0,0,0,0)}
        l,t,r,b=im.getbbox()
        margin=min(l,t,im.width-r,im.height-b)
        assert margin>=1 and abs(l+r-im.width)<=1 and abs(t+b-im.height)<=1, (key,l,t,r,b)
        detail[key]=dict(margin=margin,box=[l,t,r,b],sha256=sha256(path.read_bytes()).hexdigest())
    assert len(detail)==len(ids)==19
    (OUT/'report.json').write_text(json.dumps(dict(contract=UI['version'],modifiers=len(bindings),icons=detail),indent=2)+'\n','utf-8')
    return ids


if __name__=='__main__':
    ids=check()
    print('Verified',len(ids),'individual icons and 7 modifier bindings')
