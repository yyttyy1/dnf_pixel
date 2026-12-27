"""Verify cel registration and visual lanes; only the offline proof includes overlays."""
from pathlib import Path
import struct, zlib
from PIL import Image, ImageDraw, ImageStat

here = Path(__file__).resolve().parent
size = (1194,672)
feet = (68,424,1127,583)
actor = Image.open(here.parents[3]/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png').convert('RGBA')
sheet = Image.new('RGB',(1194,600))

for row,key in enumerate(('field','boss')):
    raw = (here/(key+'.aseprite')).read_bytes()
    assert struct.unpack_from('<I6H',raw)==(len(raw),0xa5e0,1,*size,32,1)
    scene = Image.new('RGBA',size)
    png = Image.open(here/'Resources/P4/mine'/(key+'.png')).convert('RGBA')
    start, planes = 144, []
    while start < len(raw):
        length,kind = struct.unpack_from('<IH',raw,start)
        payload = raw[start+6:start+length]
        start += length
        if kind==0x2004:
            assert payload[0]&1
            planes.append(payload[18:].decode('utf8'))
        else:
            assert kind==0x2005 and struct.unpack_from('<HH',payload,16)==size
            sprite=Image.frombytes('RGBA',size,zlib.decompress(payload[20:]))
            plane=planes[struct.unpack_from('<H',payload)[0]]
            if plane=='08-stone-deck':
                assert sprite.crop(feet).getchannel('A').getextrema()==(255,255)
            elif plane!='01-blue-haze':  # buried supports are behind the opaque deck
                assert sprite.crop(feet).getbbox() is None, plane
            scene.alpha_composite(sprite)
    assert len(planes)==10 and start==len(raw)
    assert png.size==size and png.tobytes()==scene.tobytes()
    stats=ImageStat.Stat(scene.crop(feet).convert('L'))
    print(key, 'layers',len(planes),'luma',round(stats.mean[0],2),'stddev',round(stats.stddev[0],2))
    assert stats.stddev[0]<10
    # M4 combat-c2 EnemyAttack.delta.csv, using CombatSliceView's warning bounds.
    overlay = Image.new('RGBA',size)
    d = ImageDraw.Draw(overlay)
    for x,y in ((116,424),(474,500),(1063,582)):
        d.ellipse((x-30,y-6,x+30,y+6),fill='#241b3955')
    stamp = d.rectangle if row==0 else d.ellipse
    for band,ink in ((0,'#36182a'),(2,'#ff7338'),(4,'#fe662843')):
        rx=176 if row==0 else 182
        stamp((598-rx+band,468+band,598+rx-band,532-band),ink)
        d.ellipse((860+band,510+band,980-band,578-band),ink)
    scene.alpha_composite(overlay)
    for x,y in ((116,424),(474,500),(1063,582)):
        scene.alpha_composite(actor,(x-64,y-120))
    sheet.paste(scene.crop((0,300,1194,600)),(0,300*row))
sheet.save(here/'lanes.png')
