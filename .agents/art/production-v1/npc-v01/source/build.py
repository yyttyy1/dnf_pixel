from ink import *
from forge import forge,tongs
from music import lute,lyre
from shop import basket,pack
from mage import crystal,moon
from council import decree,registrar
from guard import watch,warden
from PIL import ImageFont
import json,hashlib,math
from statistics import median
from zipfile import ZipFile
from io import BytesIO
ART=ROOT.parents[1];TOWN=ART/'maps/dusk-town-rework-v1/production-a';HERO=ART/'swordsman/2026-12-25/H11'
SHEETS=ROOT/'sheets';TRIAL=ROOT/'trial';SPR=ROOT/'sprites'
world=Image.open(TOWN/'districts-v02/world.png').convert('RGBA');walk=Image.open(TOWN/'nav-v02/walk-broken.png')
roles=['铁匠','吟游诗人','杂货铺老奶奶','女魔法师','村长','村庄剑士']
tags=['炉火巾 · 肩扛锻锤','铜风镜 · 火钳夹坯','翠羽帽 · 琉特琴','海蓝辫 · 里拉琴','银发髻 · 时果篮','花头巾 · 行商背架','折尖帽 · 弦月杖','环髻 · 星盘法书','铃徽官帽 · 封印公文','霜鬓半镜 · 镇簿铜钥','红缨盔 · 铃盾直剑','束发青衫 · 按剑守街']
lookup={f'{i//2+1:02d}{"AB"[i%2]}':f for i,f in enumerate([forge,tongs,lute,lyre,basket,pack,crystal,moon,decree,registrar,watch,warden])}
ids=list(lookup);nn=Image.Resampling.NEAREST
def mul(im,z):return im.resize((im.width*z,im.height*z),nn)
def paste(m,im,x,y):m.paste(im,(x,y),im)
def reread():return {i:Image.open(SPR/f'{i}.png').convert('RGBA') for i in ids}

def render():
    for id,fn in lookup.items():fn()
    figures=reread()
    for z in (2,3,4):
        folder=SPR/f'{z}x';folder.mkdir(exist_ok=True)
        for id,f in figures.items():mul(f,z).save(folder/f'{id}.png')
    tab=Image.new('RGBA',(12*N,N))
    for j,f in enumerate(figures.values()):paste(tab,f,j*N,0)
    for z in [1,2,3,4]:mul(tab,z).save(SHEETS/f'lineup-{z}x.png')
    chk=Image.new('RGB',(6*N,N*2),'#efe0ba')
    for j,f in enumerate(figures.values()):paste(chk,f,(j%6)*N,(j//6)*N)
    mul(chk,4).save(TMP/'all.png')
    return figures

def comps(img):
    mask=img.getchannel('A');pixels={(x,y) for x in range(N) for y in range(N) if mask.getpixel((x,y))};parts=[]
    while pixels:
        seed=pixels.pop();component={seed};stack=[seed]
        while stack:
            x,y=stack.pop()
            for a in range(x-1,x+2):
                for b in range(y-1,y+2):
                    if (a,b) in pixels:pixels.remove((a,b));component.add((a,b));stack.append((a,b))
        parts.append(component)
    return sorted(parts,key=len,reverse=True)

def quick():
    figures=render()
    for id,f in figures.items():
        sets=comps(f);print(id,f.getbbox(),[len(s) for s in sets], [list(s) for s in sets[1:] if len(s)<15])
if __name__=='__main__':quick()
