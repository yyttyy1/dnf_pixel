"""Export the source layers and build an offline foot-lane check, not a game capture."""
from hashlib import sha256
import io, zipfile, json
from PIL import Image,ImageDraw,ImageStat
from xml.etree import ElementTree as ET
import draw

folder=draw.ROOT
def write_ora(name,planes,base):
    target=folder/(name+'.ora')
    def png(blob):
        f=io.BytesIO();blob.save(f,'PNG');return f.getvalue()
    with zipfile.ZipFile(target,'w') as z:
        def add(key,data):z.writestr(zipfile.ZipInfo(key),data)
        add('mimetype','image/openraster')
        root=ET.Element('image',w='597',h='336',version='0.0.3',name=name)
        stack=ET.SubElement(root,'stack')
        for i,(label,img) in enumerate(reversed(list(planes.items()))):
            path=f'data/{i}.png';add(path,png(img))
            ET.SubElement(stack,'layer',name=label,src=path,visibility='visible',opacity='1.0',x='0',y='0')
        add('stack.xml',ET.tostring(root,encoding='UTF-8'));add('mergedimage.png',png(base))
        add('Thumbnails/thumbnail.png',png(base.resize((256,144),Image.Resampling.NEAREST)))
    with zipfile.ZipFile(target) as z:
        rebuilt=draw.layer()
        for entry in reversed(ET.fromstring(z.read('stack.xml')).findall('stack/layer')):
            rebuilt.alpha_composite(Image.open(io.BytesIO(z.read(entry.get('src')))))
        assert rebuilt.tobytes()==base.tobytes()

def check(boss,hero):
    name='boss' if boss else 'field'
    path=draw.OUT/(name+'.png');shot=Image.open(path);assert shot.mode=='RGBA' and shot.size==(1194,672)
    assert shot.getchannel('A').getextrema()==(255,255)
    base=draw.compose(boss);write_ora(name,draw.planes,base)
    def scale(img):return img.resize((1194,672),Image.Resampling.NEAREST)
    assert scale(base).tobytes()==shot.tobytes()
    # Foot centers +/-32,7; right/bottom exclusive bounds include the last visible pixel.
    lane=(36,417,1158,589);assert scale(draw.planes['06 tideway']).crop(lane).tobytes()==shot.crop(lane).tobytes()
    stat=ImageStat.Stat(shot.convert('L').crop((68,424,1127,583)))
    metrics=dict(sha256=sha256(path.read_bytes()).hexdigest(),distinct=len(shot.getcolors()),grayAverage=round(stat.mean[0],2),grayDeviation=round(stat.stddev[0],2),layers=len(draw.planes))
    img=Image.new('RGBA',shot.size);d=ImageDraw.Draw(img)
    y=548 if boss else 424;edge=y if boss else y+32
    d.rectangle((68,y,1125,y+33),(44,147,102,110));d.rectangle((68,edge,1125,edge+1),(167,255,174,240))
    for cx,cy,rx,ry in [(320,500,114,69),(801,484,175,74)]:
        for j in range(424,582):
            if y<=j<y+34:continue
            for i in range(cx-rx,cx+rx):
                dist=(((i-cx+.5)/rx)**2+((j-cy+.5)/ry)**2)**.5
                if dist>1:continue
                col=(255,229,173,255) if (1-dist)*ry<3 or abs(j-edge)<3 else (170,142,249,146) if (i+j)%24<3 else (84,83,213,89)
                d.point((i,j),col)
    shot.alpha_composite(img)
    for x,y in [(68,424),(320,500),(801,548),(1126,582)]:
        shadow=Image.new('RGBA',(64,14));ImageDraw.Draw(shadow).ellipse((0,0,63,13),(20,25,42,119));shot.alpha_composite(shadow,(x-32,y-7))
        shot.alpha_composite(hero,(x-64,y-115))
    return metrics,shot

if __name__=='__main__':
    hero=Image.open(folder.parents[3]/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png').convert('RGBA')
    sheet=Image.new('RGB',(1194,814));stats={}
    for i,name in enumerate(['field','boss']):
        stats[name],scene=check(bool(i),hero);sheet.paste(scene.crop((0,265,1194,672)),(0,407*i))
    sheet.save(folder/'review.png');doc=json.dumps(stats,indent=2);print(doc);(folder/'checks.json').write_text(doc+'\n',encoding='utf-8')
