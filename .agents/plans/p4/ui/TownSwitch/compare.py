"""Validate map overlays and write a five-way contact sheet from the installed release files."""
import argparse
import os
from hashlib import sha256
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops
from install import HERE, TOWN, UI, STYLES, TMP


def build(candidate):
    base = TMP/'p4-j34/Project'/TOWN
    assets = candidate/TOWN
    names = ['bridge_open','clock_stopped','clock_ringing','lamp_gate_on','lamps_all_on','inn_open','lamplighter_rescued']
    layers = ['town_'+name+'.bytes' for name in names]
    for name in layers+['town_base.bytes','broken.bytes','repaired.bytes','chapter_decor.bytes']:
        assert (base/name).read_bytes() == (assets/name).read_bytes(), name
    states = [Image.open(assets/path).convert('RGBA') for path in layers]
    out=Image.new('RGB',(1352,2012),'#161e29')
    d=ImageDraw.Draw(out)
    font=Path(os.environ['SystemRoot'])/'Fonts'
    def text(x,y,s,n=21,c='#edddbd',bold=False):
        d.text((x,y),s,c,font=ImageFont.truetype(str(font/('msyhbd.ttc' if bold else 'msyh.ttc')),n))
    text(28,20,'暮铃镇    /    五款城景',32,'#ffda8f',True)
    text(694,29,'南门街景    ·    出生位置，原像素',21,'#95dacf')
    titles=['暮铃原貌','樱花春庭','雾港水城','雪松炉街','灯火夜市']
    manifests = []
    for i,key in enumerate(['Base',*STYLES]):
        source=base/'town_base.bytes' if i==0 else UI/('Town'+key)/'town_base.png'
        target=assets/('town_base.bytes' if i==0 else 'town_style_'+key.lower()+'.bytes')
        assert source.read_bytes()==target.read_bytes()
        manifests.append(sha256(target.read_bytes()).hexdigest()+'  '+target.name)
        im=Image.open(target).convert('RGBA')
        assert im.size==(1536,864) and im.getchannel('A').getextrema()==(255,255)
        for name,layer in zip(names,states):
            b=layer.getbbox(); region=im.crop(b); layer=layer.crop(b)
            changed=ImageChops.difference(region,Image.alpha_composite(region,layer)).convert('RGB')
            assert changed.getbbox() is not None, (key,name)
        im.alpha_composite(states[1])
        x=24; y=69+i*388
        out.paste(im.resize((640,360),Image.Resampling.NEAREST),(x,y))
        out.paste(im.crop((400,504,1040,864)),(688,y))
        d.rectangle((x,y,x+154,y+37),fill='#152333')
        text(x+10,y+2,f'0{i+1}  {titles[i]}',22,'#ffe6b4',True)
        d.line((x,y+38,x+154,y+38),'#f4b464',2)
    assert len(set(line[:64] for line in manifests))==5
    out.save(HERE/'comparison.png')
    (HERE/'maps.sha256').write_bytes(('\n'.join(manifests)+'\n').encode())
    print('PASS five installed maps, 35 overlay effects, original masks, chapter decoration and runtime layers')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    build(parser.parse_args().project)
