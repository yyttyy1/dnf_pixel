from cels import *
img=Image.new('RGB',(151*4,78*7),'#485e77')
for i,(k,p) in enumerate(FRAMES.items()):
    x=(i%4)*151;y=(i//4)*78
    a=Image.open(OUT/'pixel'/k/'Full.png').crop((94,110,245,188))
    img.paste(a,(x,y),a);ImageDraw.Draw(img).text((x+119,y+60),k)
img.resize((img.width*3,img.height*3),0).save(OUT/'joints.png')
