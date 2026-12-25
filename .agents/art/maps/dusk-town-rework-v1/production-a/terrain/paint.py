"""Build the editable terrain kit, then place its GIDs. No source raster images."""
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image
import json, hashlib
import sys
sys.dont_write_bytecode=True
import brushes as B
import flags

ROOT=Path(__file__).resolve().parent
W,H=80,45
NAMES=['00_ground_base','01_ground_grass_detail','02_paths','03_plaza','04_path_edging','05_water','06_ground_shadow']
COLS=32
atlas={}; cells={}; layers=[[0]*(W*H) for _ in NAMES]; y=0; x=0; bottom=0

def row():
    global x,y
    x,y=0,bottom

def register(name,art):
    global x,y,bottom
    assert art.mode=='RGBA' and not art.width%8 and not art.height%8 and name not in atlas
    w,h=art.width//8,art.height//8
    if x+w>COLS:row()
    assert w<=COLS
    atlas[name]=dict(gid=y*COLS+x+1,col=x,row=y,cols=w,rows=h)
    for j in range(h):
        for i in range(w):
            patch=art.crop((8*i,8*j,8*(i+1),8*(j+1)))
            if patch.getbbox():cells[(y+j)*COLS+x+i+1]=patch
    x+=w;bottom=max(bottom,y+h)

def place(layer,name,l,t,select=None):
    card=atlas[name]
    for j in range(card['rows']):
        for i in range(card['cols']):
            a,b=l+i,t+j
            if not (0<=a<W and 0<=b<H):continue
            gid=card['gid']+j*COLS+i
            if gid in cells and (not select or select(a,b)):
                layers[layer][b*W+a]=gid

def build():
    for path in ['tilesets','tiles']:(ROOT/path).mkdir(exist_ok=True)
    sheet=Image.new('RGBA',(COLS*8,bottom*8))
    for gid,patch in cells.items():sheet.paste(patch,(((gid-1)%COLS)*8,((gid-1)//COLS)*8))
    sheet.save(ROOT/'tiles/terrain.png')
    tiles=ET.Element('tileset',version='1.10',tiledversion='1.12.2',name='terrain',tilewidth='8',tileheight='8',tilecount=str(COLS*bottom),columns=str(COLS))
    ET.SubElement(tiles,'image',source='../tiles/terrain.png',width=str(sheet.width),height=str(sheet.height))
    for name,card in atlas.items():
        tile=ET.SubElement(tiles,'tile',id=str(card['gid']-1))
        p=ET.SubElement(tile,'properties')
        ET.SubElement(p,'property',name='motif',value=name)
        ET.SubElement(p,'property',name='grid',value=f"{card['cols']}x{card['rows']}")
    root=ET.Element('map',version='1.10',tiledversion='1.12.2',orientation='orthogonal',renderorder='right-down',width='80',height='45',tilewidth='8',tileheight='8',infinite='0',nextlayerid='8',nextobjectid='1')
    ET.SubElement(root,'tileset',firstgid='1',source='tilesets/terrain.tsx')
    im=Image.new('RGBA',(640,360))
    for i,layer in enumerate(layers):
        assert any(layer)
        el=ET.SubElement(root,'layer',id=str(i+1),name=NAMES[i],width='80',height='45')
        ET.SubElement(el,'data',encoding='csv').text='\n'+',\n'.join(','.join(map(str,layer[k:k+W])) for k in range(0,W*H,W))+'\n'
        for p,gid in enumerate(layer):
            if gid:im.alpha_composite(cells[gid],dest=(p%W*8,p//W*8))
        if i==0:assert im.getchannel('A').getextrema()==(255,255)
    im.save(ROOT/'preview.png');im.resize((1280,720),Image.Resampling.NEAREST).save(ROOT/'preview-2x.png')
    for xml,path in [(tiles,'tilesets/terrain.tsx'),(root,'DuskTown-terrain.tmx')]:
        ET.indent(xml,space='  ');ET.ElementTree(xml).write(ROOT/path,encoding='UTF-8',xml_declaration=True)
    rec={'firstgid':1,'tilecount':COLS*bottom,'nextgid':COLS*bottom+1,'columns':COLS,'tileSize':8,'motifs':atlas,
        'used':dict(zip(NAMES,[sum(bool(k) for k in layer) for layer in layers])),
        'sha256':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ['tiles/terrain.png','tilesets/terrain.tsx','DuskTown-terrain.tmx','preview.png','preview-2x.png']}}
    (ROOT/'atlas.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf-8')
    print('Atlas GIDs',1,COLS*bottom,'filled cells by layer',rec['used'])

# Authoring rows in 16px groups. Turf, sand and the border of the flower beds.
GRASS=[
    [(0,40)],[(0,40)],[(0,40)],                      #  0–47
    [(0,5),(9,40)],[(0,5),(10,18),(22,40)],         # 48–79
    [(0,5),(11,17),(23,34),(37,40)],
    [(0,4),(12,17),(24,31),(38,40)],
    [(0,4),(12,17),(24,30),(38,40)],               # 112–127
    [(0,4),(12,17),(39,40)],[(0,4),(11,17),(39,40)],
    [(0,7),(12,17),(39,40)],[(0,7),(39,40)],
    [(0,7),(39,40)],[(0,7),(39,40)],                # 208–223
    [(0,4),(39,40)],[],[(0,8),(25,29),(39,40)],
    [(0,15),(24,30),(39,40)],[(0,16),(24,34),(37,40)],
    [(0,17),(23,40)],[(0,18),(23,40)],[(0,19),(22,40)],[(0,19),(22,40)]]

def ground():
    for i in range(16):register(f'soil{i}' if i<8 else f'grass{i-8}',B.base(i))
    row()
    for i in range(1,16):register(f'fringe{i}',B.fringe(i))
    row()
    for i in range(6):register(f'blades{i}',B.blades(i))
    turf={(i,j) for j,groups in enumerate(GRASS) for l,r in groups for i in range(l,r)}
    for j in range(23):
        for i in range(40):
            f=(i,j) in turf;s=(i*3+j*5+j*i*2+(i//3)*5+(j//2)*3+(i+j*11)%7)%8
            place(0,f'grass{s}' if f else f'soil{s}',i*2,j*2)
            if f:
                if s in [0,2,7]:place(1,f'blades{(i+j*5)%6}',i*2,j*2)
                continue
            mask=sum(1<<k for k,(u,v) in enumerate([(i,j-1),(i+1,j),(i,j+1),(i-1,j)]) if (u,v) in turf)
            if mask:place(1,f'fringe{mask}',i*2,j*2)

# 32x24 px, groups of hand cut flags. A blank leaves the garden intact.
ROAD=[
'....................', '....................', '...321..8b9.0.......',
'...38...03b5..1.25..', '..7901...918..782b3.', '..6081...a217981524.',
'..2a67..6278b3954a0b','....1a8b01742a693572','....306b25a17b8027a3',
'....28b62073458a17b2','..5a1b683720410369a5','.......07b634..4108b',
'........14a2......2.', '.........b0.........', '.........72.........']

def paths():
    row()
    for i in range(12):register(f'paving{i}',flags.stone(i))
    for j,line in enumerate(ROAD):
        assert len(line)==20
        for i,k in enumerate(line):
            if k!='.':place(2,f'paving{int(k,16)}',4*i+[0,-1,0,1,-1,1,0][j%7],3*j)
    row();register('bellflower',B.plaza());place(3,'bellflower',21,21)
    row()
    for i in range(3):register(f'step{i}',B.threshold(i))
    for i in range(4):register(f'edging{i}',B.edging(i))
    for n,i,j in [(1,12,16),(2,26,21),(0,38,17),(1,51,21),(0,62,28),(2,70,18)]:place(4,f'step{n}',i,j)
    for i,j,w in [(9,19,5),(25,14,4),(50,12,5),(11,33,4),(23,34,2),(51,32,3),(59,37,5)]:
        for n in range(w):place(4,f'edging{(i+n+j)%4}',i+2*n,j)

def water():
    row()
    for n in range(4):register(f'current{n}',B.channel(n))
    for n in range(8):register(f'bank{n}',B.bank(n))
    row();register('broken-bay',B.bay())
    for j in range(15):place(5,f'current{(j*3+j//2)%4}',3,3*j,lambda x,y:y<24 or y>=38)
    for j,(k,m) in enumerate(zip('12030123003120031023120','31201230030120031230031')):
        if 12<=j<19:continue
        place(5,f'bank{k}',0,2*j);place(5,f'bank{int(m)+4}',5,2*j)
    place(5,'broken-bay',0,24)
    for n in range(3):register(f'ledge-shadow{n}',B.shadow(n))
    for i,j,n in [(13,17,1),(27,22,2),(39,18,1),(52,22,0),(63,29,1),(71,19,1)]:
        place(6,f'ledge-shadow{n}',i,j)

if __name__=='__main__':
    ground();paths();water();build()
