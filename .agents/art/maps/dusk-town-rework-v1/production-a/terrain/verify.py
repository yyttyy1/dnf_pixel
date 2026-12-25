"""Read-only checks against Tiled, the M3 foot grid, and the neighbouring bridge."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops

sys.dont_write_bytecode=True
from brushes import WATER
from paint import ROOT, NAMES
sys.path.insert(0,str(ROOT.parents[1]/'tiled-scaffold'))
import check_scaffold as sc

CLI=Path('C:/Program Files/Tiled')
MAP='DuskTown-terrain.tmx'
TILES='tiles/terrain.png'
TSX='tilesets/terrain.tsx'


def tiled(temp):
    for key in (MAP,TSX,TILES):
        (temp/'copy'/key).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(ROOT/key,temp/'copy'/key)
    sc.run(CLI/'tiled.exe','--export-map','json',ROOT/MAP,temp/'map.json')
    data=json.loads((temp/'map.json').read_bytes())
    assert data['tiledversion']=='1.12.2' and data['orientation']=='orthogonal'
    assert [data[k] for k in ('width','height','tilewidth','tileheight')]==[80,45,8,8]
    assert not data['infinite'] and len(data['tilesets'])==1
    assert data['tilesets'][0]['firstgid']==1
    assert [el['name'] for el in data['layers']]==NAMES
    actual=ET.parse(ROOT/MAP).getroot()
    assert actual.find('tileset').get('source')==TSX
    ts=ET.parse(ROOT/TSX).getroot()
    assert ts.find('image').get('source')=='../'+TILES
    count=int(ts.get('tilecount'))
    image=Image.open(ROOT/TILES)
    assert image.mode=='RGBA' and image.size==(int(ts.get('columns'))*8,count*8//int(ts.get('columns')))
    used={}
    for layer,entry in zip(actual.findall('layer'),data['layers'],strict=True):
        gids=list(map(int,layer.findtext('data').split(',')))
        assert entry['data']==gids and len(gids)==3600 and entry['visible']
        assert min(gids)>=0 and 0<max(gids)<=count
        used[entry['name']]=sum(bool(v) for v in gids)
    image1=sc.rasterize(CLI/'tmxrasterizer.exe',ROOT/MAP,temp/'first.png',NAMES)
    image2=sc.rasterize(CLI/'tmxrasterizer.exe',temp/'copy'/MAP,temp/'second.png',NAMES)
    preview=Image.open(ROOT/'preview.png')
    assert image1.tobytes()==image2.tobytes() and image1.getchannel('A').getextrema()==(255,255)
    delta=max(high for _,high in ImageChops.difference(image1,preview).getextrema())
    assert delta<=1
    assert Image.open(ROOT/'preview-2x.png').tobytes()==preview.resize((1280,720),Image.Resampling.NEAREST).tobytes()
    return dict(tiledVersion=data['tiledversion'],gidCount=count,occupied=used,atlasSize=image.size,
                mapSize=image1.size,alpha=image1.getchannel('A').getextrema(),portableExact=True,
                previewChannelMaxError=delta,rgbaSha256=hashlib.sha256(image1.tobytes()).hexdigest())


def walk():
    objects=ET.parse(sc.SOURCE).getroot().findall('objectgroup')
    args=sc.check_layout({g.get('name'):{o.get('name'):o for o in g.findall('object')} for g in objects})
    terrain=Image.open(ROOT/'preview.png')
    water={pos for pos in ((x,y) for x in range(640) for y in range(360)) if terrain.getpixel(pos) in WATER}
    def wet(l,t,r,b):return sum((x,y) in water for x in range(l,r+1) for y in range(t,b+1))
    result=dict(waterInGap=wet(60,240,87,256),waterUnderSeat=wet(0,205,25,221),waterUnderRail=wet(0,271,27,292))
    assert list(result.values())==[28*17,0,0]
    bridge=ROOT.parent/'bridge'
    parts=json.loads((bridge/'placement.json').read_bytes())
    for repaired in (False,True):
        deck=Image.new('RGBA',terrain.size)
        for part in parts:
            if part['layer'][:2]=='06' or (not repaired and part['layer'][:2]=='15'):continue
            deck.alpha_composite(Image.open(bridge/part['file']),dest=(part['x'],part['y']))
        connected,best=sc.flood(*args,repaired)
        stations={key:(x,360-y) for key,(x,y) in best.items()}
        uncovered=[(x,y) for x,y in sorted(water) if (x,360-y) in connected and deck.getpixel((x,y))[3]!=255]
        assert not uncovered,(repaired,len(uncovered),uncovered[:10])
        result['repaired' if repaired else 'broken']=dict(connected=len(connected),
            stations=stations,uncoveredWaterAtFeet=len(uncovered))
    return result


if __name__=='__main__':
    with TemporaryDirectory(dir=ROOT) as work:
        checks=tiled(Path(work))
    checks['geometry']=walk()
    checks['files']=json.loads((ROOT/'atlas.json').read_bytes())['sha256']
    for file,digest in checks['files'].items():
        assert digest==hashlib.sha256((ROOT/file).read_bytes()).hexdigest()
    (ROOT/'verification.json').write_text(json.dumps(checks,indent=2)+'\n',encoding='utf-8')
    print('Tiled',checks['tiledVersion'],'GIDs',checks['gidCount'],'max channel difference',checks['previewChannelMaxError'])
    print('Reachable feet',*[checks['geometry'][name]['connected'] for name in ('broken','repaired')])
