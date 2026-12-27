"""The mirror artisan, an original floating automaton. Integer-pixel joint poses."""
from pathlib import Path
import hashlib, json
from PIL import Image, ImageDraw

OUT=Path(__file__).resolve().parent
names=['watch','float','sample','left','right','cast','stagger','withdraw']
ink='#16142c'
bronze=['#52263f','#914344','#cf7640','#eca950','#ffdf89','#fff7cd']
silk=['#222041','#33345a','#4a5080','#737bab','#bfcdec','#f3ffff']
lake=['#163144','#185067','#187c88','#42b7aa','#87f6da','#ebfff2']
seal=['#80263f','#da4144','#ff8953']

def figure(index):
    img=Image.new('RGBA',(80,88))
    d=ImageDraw.Draw(img)
    # Body pivot, head tilt and separate shoulders. Keep the cloth free of the feet.
    bob=[0,-2,-1,0,0,-2,6,2][index]
    tilt=[0,0,0,-3,3,0,2,0][index]
    def poly(color,*points,edge=None):
        d.polygon([(x,y+bob) for x,y in points],fill=color,outline=edge)
    def line(color,*points,w=1):
        d.line([(x,y+bob) for x,y in points],fill=color,width=w)
    def gem(x,y,a,b,color):
        poly(color,(x-a,y),(x,y-b),(x+a,y),(x,y+b))
    def facets(x,y,r,h,ramp):
        gem(x,y,r+1,h+1,ink)
        gem(x,y,r,h,ramp[2]); poly(ramp[4],(x-r,y),(x,y-h),(x,y))
        poly(ramp[1],(x,y),(x+r,y),(x,y+h))
        line(ramp[5],(x-r+1,y),(x,y-h+1))
    # Two forked banner tails and the central, heavy folded tabard.
    for sign in (-1,1):
        def half(x,y): return (40+sign*x,y)
        def shape(color,points,edge=None): poly(color,*[half(*p) for p in points],edge=edge)
        spread=4 if index in (2,5) else 0
        shape(lake[1],[(3,35),(16,35),(20,53),(27+spread,66),(22,64),(18,73),(6,68)],ink)
        shape(lake[2],[(14,42),(18,54),(24+spread,63),(19,61),(17,68),(14,63)])
        shape(bronze[3],[(14,57),(21,60),(20,62),(15,61)])
        shape(silk[0],[(0,37),(14,40),(11,56),(16,70),(10,68),(10,75),(6,73),(0,80)],ink)
        shape(silk[2 if sign<0 else 1],[(1,42),(10,42),(9,59),(11,67),(6,64),(5,71),(1,76)])
        shape(lake[3],[(3,55),(4,55),(5,68),(3,66)])
    poly(bronze[1],(28,45),(51,45),(49,51),(40,55),(30,51),edge=ink)
    line(bronze[4],(29,47),(39,50),(50,47))
    facets(40,51,4,5,bronze); gem(40,51,2,3,lake[4]); gem(40,66,2,5,bronze[3])
    # Tapered sleeves swing independently; a folding square in each cuff.
    for sign in (-1,1):
        x,y=([(13,46),(12,44),(12,23),(7,33),(15,51),(7,37),(17,57),(20,54)] if sign<0 else
             [(67,42),(68,40),(68,24),(65,51),(72,33),(72,37),(63,61),(60,54)])[index]
        shoulder=40+sign*14
        poly(silk[1],(shoulder,31),(x-5,y-3),(x-6,y+8),(x-sign*5,y+13),(shoulder,52),(shoulder-sign*5,40),edge=ink)
        poly(silk[3],(shoulder,34),(x,y-3),(x-sign*3,y+4),(shoulder,42))
        line(silk[4],(shoulder,34),(x,y-3))
        facets(shoulder,36,8,7,bronze); gem(shoulder,36,5,4,lake[1]); gem(shoulder-1,35,3,2,lake[3])
        # Square compass with ivory graduations, lifted or cracked at the joint.
        if index<7:
            tip=12 if index in (5,6) else -14
            pts=[(x,y+1),(x,y+tip),(x-sign*8,y+tip)]
            for c,w in [(ink,5),(bronze[2],3),(bronze[4],1)]: line(c,*pts,w=w)
            for i in (4,8): line(bronze[5],(x-1,y+(1 if tip>0 else -1)*i),(x+1,y+(1 if tip>0 else -1)*i))
            if index==5:
                gem(x,20,5,9,lake[3]); gem(x,20,3,7,lake[5]); gem(x,34,2,7,lake[4])
        facets(x,y,5,5,bronze); gem(x,y,3,3,lake[3]); gem(x-1,y-1,1,1,lake[5])
    # Crimson collar and a split seal.
    poly(seal[0],(24,36),(53,37),(51,42),(33,46),(25,42),edge=ink)
    line(seal[2],(26,38),(32,41),(49,40),w=2)
    poly(seal[1],(33,42),(38,44),(34,59),(31,56),(28,58),edge=ink)
    line(bronze[4],(33,46),(32,51))
    # Mirror head: beveled octagon, offset nested aperture, chipped ear bosses.
    cx=40+tilt; cy=24+(3 if index==6 else 0)
    def octagon(r,cut,c):
        a=r-cut
        poly(c,*[(cx+x,cy+y) for x,y in [(-r,-a),(-a,-r),(a,-r),(r,-a),(r,a),(a,r),(-a,r),(-r,a)]])
    for r,c in [(17,ink),(16,bronze[1]),(14,bronze[3]),(12,ink),(11,lake[1]),(9,lake[0])]: octagon(r,r//2,c)
    line(bronze[5],(cx-15,cy+5),(cx-15,cy-8),(cx-8,cy-15),(cx+8,cy-15),w=2)
    line(bronze[4],(cx-11,cy+11),(cx-7,cy+14),(cx+7,cy+14))
    line(lake[3],(cx-10,cy-2),(cx-10,cy-5),(cx-5,cy-10),(cx,cy-10))
    facets(cx,cy-16,4,4,bronze)
    for sign in (-1,1):
        x=cx+sign*16
        gem(x,cy,4,7,ink); gem(x,cy,3,5,bronze[2]); gem(x,cy-1,2,3,bronze[4])
    if index<6:
        a=5 if index in (2,5) else 3
        gem(cx,cy,9,a+1,lake[2]); gem(cx,cy,8,a,lake[4]); gem(cx,cy,2,a+1,ink)
        gem(cx-1,cy-1,1,2,lake[5]); line(lake[3],(cx-2,cy+6),(cx+2,cy+6))
    else:
        line(lake[3],(cx-7,cy),(cx,cy+2),(cx+7,cy))
        line(silk[5],(cx+4,cy-13),(cx,cy-4),(cx+3,cy),(cx-3,cy+10))
    if index==7:
        for y in range(38,84,4): d.rectangle((0,y,79,y+min(3,(y-38)//10)),fill=(0,0,0,0))
        for x,y in [(13,30),(24,61),(38,66),(59,49),(68,40)]: gem(x,y,2,3,lake[4])
    return img

def main():
    atlas=Image.new('RGBA',(640,88)); proof=Image.new('RGB',(320,352),'#787191')
    items=[]
    for i,name in enumerate(names):
        im=figure(i); bounds=im.getbbox()
        assert bounds and bounds[0]>0 and bounds[1]>0 and bounds[2]<80 and bounds[3]<88, (i,bounds)
        atlas.paste(im,(i*80,0))
        x,y=(i%4)*80,(i//4)*88
        proof.paste(im,(x,y),im); proof.paste('#17142d',(x,y+176,x+80,y+264),im)
        items.append(dict(name=name,rect=[80*i,0,80,88],anchor=[40,82],opaqueBounds=bounds,sha256=hashlib.sha256(im.tobytes()).hexdigest()))
    assert len(set(row['sha256'] for row in items))==len(names)
    assert {key for _,key in atlas.getchannel('A').getcolors()}=={0,255}
    atlas.save(OUT/'Artisan.png')
    (OUT/'Artisan.json').write_text(json.dumps(dict(origin='top-left',rate=120,frames=items),indent=2)+'\n',encoding='utf8')
    proof.resize((960,1056),Image.Resampling.NEAREST).save(OUT/'Silhouettes.png')
    print('Artisan: 8 poses,',len(atlas.getcolors())-1,'opaque colors')

if __name__=='__main__': main()
