from cels import *
for k in ['032','100']:
    a=Image.open(OUT/'pixel'/k/'Weapon.png').getchannel('A'); m=a.copy();ImageDraw.floodfill(m,tuple(FRAMES[k]['measured']['Guard']),128)
    print(k,[(i%256,i//256) for i,n in enumerate(m.getdata()) if n==255]);
