"""From the project root: python -B .agents/art/production-v1/npc-v01/source/verify.py"""
from plates import *
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check():
    inputs=[TOWN/'districts-v02/world.png',TOWN/'stroll-v02/views/01-gate.png',TOWN/'stroll-v02/views/09-turn.png',TOWN/'nav-v02/walk-broken.png',HERO/'overview.png',HERO/'parts/H4/000/Full.png']
    signatures={str(p.relative_to(ART)):digest(p) for p in inputs}
    figures=render();locs=assemble(figures)
    street=Image.open(TRIAL/'town-1x.png').convert('RGB');assert street.size==world.size==(1536,864)
    board=Image.open(SHEETS/'overview.png');strip=Image.open(SHEETS/'lineup-1x.png')
    manifest={'series':'暮铃镇 · NPC v01','canvas':[64,64],'baseline':[32,58],'status':'静态选稿，未接入','references_from_art':signatures,'figures':[]}
    for j,(id,f) in enumerate(figures.items()):
        x,y=locs[id];a=f.getchannel('A');bbox=a.getbbox();alpha=set(a.getdata() if not hasattr(a,'get_flattened_data') else a.get_flattened_data())
        assert alpha=={0,255} and 0<bbox[0]<bbox[2]<64 and 0<bbox[1]<bbox[3]==58,(id,bbox)
        assert len(comps(f))==1 and walk.getpixel((x,y))==255
        assert strip.crop((j*64,0,j*64+64,64)).tobytes()==f.tobytes()
        work=ROOT/f'source/layers/{id}.ora'
        with ZipFile(work) as z:
            parts=ET.fromstring(z.read('stack.xml')).find('stack').findall('layer');merged=Image.new('RGBA',f.size)
            for layer in reversed(parts):merged.alpha_composite(Image.open(BytesIO(z.read(layer.get('src')))))
            assert merged.tobytes()==f.tobytes()==Image.open(BytesIO(z.read('mergedimage.png'))).tobytes()
        for zoom in (2,3,4):
            sample=Image.open(SPR/f'{zoom}x/{id}.png');assert sample.size==(64*zoom,64*zoom)
            assert all(sample.getpixel((i,k))==f.getpixel((i//zoom,k//zoom)) for i in range(zoom*64) for k in range(zoom*64))
        edges=[];floor=[]
        for u,v in comps(f)[0]:
            sx,sy=x+u-32,y+v-58
            assert street.getpixel((sx,sy))==f.getpixel((u,v))[:3],(id,sx,sy)
            if v==57:floor.append(u)
            for dx,dy in [(0,1),(0,-1),(1,0),(-1,0)]:
                if not a.getpixel((u+dx,v+dy)):
                    def luma(rgb):return (.2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2])/255
                    edges.append(abs(luma(street.getpixel((sx,sy)))-luma(street.getpixel((sx+dx,sy+dy))))>=.08)
        assert len(floor)>=5 and sum(edges)/len(edges)>.75
        # Verify final plate crops rather than relying on expected coordinates alone.
        for z,columns,plate in [(4,2,board),(7,1,Image.open(SHEETS/f'group-{4*(j//4)//2+1:02d}-{2*(j//4)+2:02d}.png'))]:
            xx=18+((j//2)%columns)*((64*z+22)*2+18)+(j%2)*(64*z+22)+11;yy=104+((j//(2*columns))%(3 if z==4 else 2))*(62+64*z+42+18)+54
            diff=ImageChops.difference(plate.crop((xx,yy,xx+64*z,yy+64*z)),mul(f,z).convert('RGB'));assert not Image.composite(diff,Image.new('RGB',diff.size),mul(a,z)).getbbox()
        entry=dict(id=id,role=roles[j//2],design=tags[j],bbox=bbox,height=58-bbox[1],sole_x=sorted(floor),foot=locs[id],district=sites[j//2][2],readable_edge_fraction=round(sum(edges)/len(edges),3),layers=len(parts),alpha='0/255',native='sprites/'+id+'.png',source='source/layers/'+id+'.ora')
        manifest['figures'].append(entry);print(id,entry['height'],entry['readable_edge_fraction'],len(parts),locs[id])
    assert all(digest(ART/k)==v for k,v in signatures.items())
    (ROOT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    files={p.relative_to(ROOT).as_posix():digest(p) for p in sorted(ROOT.rglob('*')) if p.suffix in ['.png','.py','.ora']}
    (ROOT/'sha256.json').write_text(json.dumps(files,indent=2),encoding='utf-8')
    print(len(files),'files. RGBA, soles, visible edges, ORA recomposition, plate and world pixels OK.')
if __name__=='__main__':check()
