"""Rebuild the editable Tiled project, or --export the current Tiled edits only."""
from pathlib import Path
import argparse, json, shutil, subprocess
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFilter
from quay import SIZE, SPEC, TILED, PACK, RENDER, USED, TEMP, FLOOR, layers, blank

MAP=TILED/'BellQuay.tmx'
CELL=8
W,H=(v//CELL for v in SIZE)
COLS=64

def xml(node,path):
    ET.indent(node)
    ET.ElementTree(node).write(path,encoding='utf-8',xml_declaration=True)

def add(parent,tag,**kw): return ET.SubElement(parent,tag,{k:str(v) for k,v in kw.items()})

def anchors():
    for g in SPEC['sites']:
        for k in ('center','marker','solo'):yield g['id']+'.'+k,g[k]
        for i,p in enumerate(g['duo'],1):yield g['id']+'.duo'+str(i),p

def create(arts):
    TILED.mkdir(parents=True,exist_ok=True)
    tiled={'version':'1.12','tiledversion':'1.12.2','tilewidth':str(CELL),'tileheight':str(CELL)}
    tree=ET.Element('map',tiled,orientation='orthogonal',renderorder='right-down',width=str(W),height=str(H),infinite='0')
    add(tree,'tileset',firstgid=1,source='BellQuay.tsx')
    tiles={};cuts=[]
    for n,(name,art) in enumerate(arts.items(),1):
        layer=add(tree,'layer',id=n,name=name,width=W,height=H)
        if name.startswith('14_'):layer.set('visible','0')
        rows=[]
        for y in range(0,SIZE[1],CELL):
            row=[]
            for x in range(0,SIZE[0],CELL):
                tile=art.crop((x,y,x+CELL,y+CELL));gid=0
                if tile.getbbox():
                    raw=tile.tobytes()
                    if raw not in tiles:
                        cuts.append(tile);tiles[raw]=len(cuts)
                    gid=tiles[raw]
                row.append(str(gid))
            rows.append(','.join(row))
        add(layer,'data',encoding='csv').text='\n'+',\n'.join(rows)+'\n'
    atlas=blank(COLS*CELL,((len(cuts)+COLS-1)//COLS)*CELL)
    for i,tile in enumerate(cuts):atlas.paste(tile,((i%COLS)*CELL,(i//COLS)*CELL))
    atlas.save(TILED/'BellQuay.png')
    ts=ET.Element('tileset',tiled,name='BellQuay',tilecount=str(len(cuts)),columns=str(COLS))
    add(ts,'image',source='BellQuay.png',width=atlas.width,height=atlas.height)
    xml(ts,TILED/'BellQuay.tsx')
    group=add(tree,'objectgroup',id=len(arts)+1,name='16_导航_足底原面与锚点',visible=0)
    poly=add(group,'object',id=1,name='floor',x=0,y=0)
    add(poly,'polygon',points=' '.join(f'{x},{y}' for x,y in FLOOR))
    for n,(name,(x,y)) in enumerate(anchors(),2):
        pt=add(group,'object',id=n,name=name,x=x,y=y);add(pt,'point')
    tree.set('nextobjectid',str(n+1));tree.set('nextlayerid',str(len(arts)+2))
    xml(tree,MAP)
    (PACK/'source/materials.json').write_text(json.dumps(USED,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf8')

def integer(value):
    f=float(value)
    if not f.is_integer():raise ValueError('Use whole pixel object coordinates')
    return int(f)

def floor_mask():
    tree=ET.parse(MAP)
    objects=tree.findall('objectgroup/object')
    def pos(o):return [integer(o.get(k)) for k in ('x','y')]
    points={o.get('name'):pos(o) for o in objects if o.find('point') is not None}
    if points!=dict(anchors()):raise ValueError('TMX anchor differs from bell_quay_objects.json')
    floor,=[o for o in objects if o.get('name')=='floor']
    ox,oy=pos(floor)
    pairs=[p.split(',') for p in floor.find('polygon').get('points').split()]
    pts=[(integer(x)+ox,integer(y)+oy) for x,y in pairs]
    im=Image.new('L',SIZE); ImageDraw.Draw(im).polygon(pts,255)
    return im.filter(ImageFilter.MinFilter(15))

def rasterize(dest,arts=None):
    tool=shutil.which('tmxrasterizer') or r'C:\Program Files\Tiled\tmxrasterizer.exe'
    TEMP.mkdir(exist_ok=True,parents=True); dest.mkdir(exist_ok=True,parents=True)
    group={'base':[],'state':[],'state_b':[],'foreground':[]}
    for layer in ET.parse(MAP).findall('layer'):
        name=layer.get('name');prefix=name.split('_')[0]
        key={'13':'state','14':'state_b','15':'foreground'}.get(prefix,'base')
        group[key].append(name)
    for key,names in group.items():
        if not names:raise ValueError('Missing layer: '+key)
        target=dest/f'bell_quay_{key}.png'
        args=[tool,'--no-smoothing','--ignore-visibility','--hide-object-layers']
        for name in names:args.extend(['--show-layer',name])
        subprocess.run(args+[str(MAP),str(target)],check=True)
        result=Image.open(target).convert('RGBA')
        if arts:
            source=blank()
            for name in names:source.alpha_composite(arts[name])
            if result.tobytes()!=source.tobytes():raise ValueError('Tiled pixels differ: '+key)
        result.save(target)
    mask=floor_mask();mask.save(dest/'bell_quay_walkmask.png')
    (dest/'bell_quay_walkmask.bytes').write_bytes(mask.tobytes())

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export',action='store_true',help='preserve Tiled edits')
    args=parser.parse_args();arts=None
    if not args.export:
        arts=layers();create(arts)
    rasterize(RENDER,arts)
    print('Tiled export OK' if args.export else 'All 4 Tiled planes match source pixel for pixel.')
