from model import *
from PIL import ImageFilter
import zipfile
REV=OUT/'review'
swordpath=SW/'motion-link-v01/frames/i00.png'
sword=Image.open(swordpath).convert('RGBA')
worldpath=TW/'districts-v02/world.png'
world=Image.open(worldpath).convert('RGBA')
walkpath=TW/'nav-v02/walk-broken.png'
walk=Image.open(walkpath).convert('L')
spots=[(625,463),(704,463),(781,463)]
trio=[frame('A')[0],sword,frame('B')[0]]

def street():
 img=world.copy();heights=[]
 for (x,y),m in zip(spots,trio):
  assert walk.getpixel((x,y))==255
  for left,top,w,h in [(-10,-2,20,4),(-13,-1,26,2)]:img.alpha_composite(Image.new('RGBA',(w,h),'#37232552'),(x+left,y+top))
  q=m.resize((112,84),NN);img.alpha_composite(q,(x-56,y-79));heights.append(79-q.getbbox()[1])
 return img,heights

def ora(file,stack,full):
 from xml.etree import ElementTree as E
 root=E.Element('image',w='256',h='192',name=file.stem,version='0.0.3');group=E.SubElement(root,'stack')
 with zipfile.ZipFile(file,'w') as zip:
  zip.writestr('mimetype','image/openraster')
  def insert(path,layer):
   b=io.BytesIO();layer.save(b,format='PNG');zip.writestr(path,b.getvalue())
  for k,(n,i,m) in enumerate(reversed(stack)):
   if not m.getbbox():continue
   src=f'data/layer{k:02}.png';insert(src,m)
   E.SubElement(group,'layer',name=names[i]+' / '+n,src=src,opacity='1.0',visibility='visible',x='0',y='0',**{'composite-op':'svg:src-over'})
  zip.writestr('stack.xml',E.tostring(root,encoding='utf-8',xml_declaration=True));insert('mergedimage.png',full);insert('Thumbnails/thumbnail.png',full)

def writejson(path,d):path.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def pngcheck(path,ref):
 m=Image.open(path).convert('RGBA');assert m.tobytes()==ref.tobytes() and m.size==ref.size,path
 assert not any(m.getchannel(3).histogram()[1:255]);return m

def export(c,v):
 folder=OUT/c/v;folder.mkdir(exist_ok=True,parents=True)
 (folder/'masks').mkdir(exist_ok=True)
 scene,L,J=frame(c,v);raw=[union(m for n,j,m in L if i==j) for i in range(7)]
 order=[(n,names[i]) for n,i,m in L];owner=Image.new('L',(W,H));body=union(m for n,i,m in L if i<5)
 for n,i,m in L:
  if i<5:owner.paste(i+1,(0,0,W,H),m.getchannel(3))
 compose=[]
 for i,name in enumerate(names):
  if i>4 and v!='idle':continue
  raw[i].save(folder/(name+'.png'));copy=pngcheck(folder/(name+'.png'),raw[i]);
  if i<5:
   mask=owner.point([255 if val==i+1 else 0 for val in range(256)]);mask.save(folder/'masks'/(name+'.png'));copy.putalpha(Image.open(folder/'masks'/(name+'.png')));compose.append(copy)
 assert union(compose).tobytes()==body.tobytes()
 for a,b in [(body,raw[5]),(body,raw[6]),(raw[5],raw[6])]:assert ImageChops.multiply(a.getchannel(3),b.getchannel(3)).getbbox() is None
 assert union([body,*raw[5:]]).tobytes()==scene.tobytes()
 for n,m in [('Full',body),('Street',scene)][:2 if v=='idle' else 1]:
  for scale in [1,4]:
   path=folder/(n+('' if scale==1 else '-4x')+'.png');image=scaled(m,scale);image.save(path);pngcheck(path,image)
 layers={n:m for n,i,m in L}
 for n in ('palm','focus'):assert layers[n].getpixel(tuple(J['nearHand']))[3]==255
 for k in ['near','far']:
  x,y=J[k+'Sole'];im=layers[k+'Boot'];assert im.getbbox()[3]==y and im.getpixel((x,y-1))[3]==255
 meta=dict(code=c,view=v,canvas=[W,H],PPU=32,pivot=[128,192],ground=[128,179.5],bounds=body.getbbox(),grip=J['nearHand'],gesture=J['farHand'],face_origin=J['head'],joints=J,order=order)
 writejson(folder/'anchors.json',meta)
 if v=='idle':
  assert body.getbbox()[1]==98
  file=OUT/c/(c+'.ora');ora(file,L,scene)
  from xml.etree import ElementTree as E
  with zipfile.ZipFile(file) as z:
   items=E.fromstring(z.read('stack.xml')).findall('stack/layer')
   assert union(Image.open(io.BytesIO(z.read(x.get('src')))) for x in reversed(items)).tobytes()==scene.tobytes()
  posed=default_pose(c,v);posed.update(nearElbow=17,farElbow=8,neck=0)
  test,parts,moved=frame(c,v,posed);assert moved['nearHand']!=J['nearHand'] and test.tobytes()!=scene.tobytes()
  assert all(m.getpixel(tuple(moved['nearHand']))[3] for n,i,m in parts if n in ('focus','palm'))
 return dict(code=c,view=v,bbox=body.getbbox(),joints_ok=True,binary=True,recomposed=True,extras_separate=True)

# Presentation sheets: native pixel grids first, then unscaled labels.
BG='#172132';PANEL='#2c3950';PANEL2='#313d54';LINE='#53627b';WHITE='#fffbef';MUTED='#bbc8dd';MINT='#93efd0';ROSE='#ffad95';GOLD='#fdd98b'
fonts=Path('C:/Windows/Fonts')
def tag(im,x,y,text,size=22,c=WHITE,anchor='lm',bold=True):
 font=ImageFont.truetype(str(fonts/('msyhbd.ttc' if bold else 'msyh.ttc')),size)
 ImageDraw.Draw(im).text((x,y),text,font=font,fill=c,anchor=anchor)
def panel(im,box,c):ImageDraw.Draw(im).rectangle(box,fill=c)
def actor(im,m,x,y,k):im.alpha_composite(scaled(m,k),(x-128*k,y-180*k))
def base(w,h):return Image.new('RGBA',(w,h),BG)
def dash(im,x1,x2,y,c=LINE):
 for x in range(x1,x2,12):panel(im,(x,y,min(x2,x+6),y+1),c)

def lineup():
 img=base(1360,632)
 for j,(x,q,co,a,b) in enumerate([(243,trio[0],MINT,'A   铃芽','铃环杖   /   双叶铃灵'),(680,trio[1],GOLD,'剑士','站街基准'),(1102,trio[2],ROSE,'B   烛笺','契约书   /   纸灯灵')]):
  tag(img,x,43,a,32,co,'mm');tag(img,x,87,b,20,MUTED,'mm',False)
 panel(img,(20,118,1339,612),PANEL);dash(img,40,1318,239);panel(img,(40,568,1318,569),LINE)
 for x,q in zip((243,680,1102),trio):
  panel(img,(x-43,565,x+46,572),'#1c2539');actor(img,q,x,568,4)
 for x,msg,c in zip([243,680,1102],['12 岁   ·   82 px','22 岁   ·   108 px','12 岁   ·   82 px'],[MINT,GOLD,ROSE]):tag(img,x,593,msg,18,c,'mm')
 img.convert('RGB').save(REV/'AB.png')

def sheet():
 im=base(1360,738)
 for i,t in enumerate(['正面','站街斜侧','右侧','背面']):tag(im,222+320*i,38,t,24,WHITE,'mm')
 for r,(code,color) in enumerate(zip('AB',[MINT,ROSE])):
  y=r*330+74
  tag(im,40,y+145,code,32,color,'mm')
  for i,v in enumerate(views):
   x=222+i*320;panel(im,(x-150,y,x+159,y+310),PANEL if i!=1 else PANEL2)
   dash(im,x-140,x+148,y+40);panel(im,(x-138,y+286,x+148,y+287),LINE)
   m=frame(code,v,extras=False)[0];actor(im,m,x,y+286,3)
 im.convert('RGB').save(REV/'models.png')

def details():
 img=base(1440,704)
 for i,t in enumerate(['头部','表情','上身','下身','法器','契灵','光点']):tag(img,95+i*148,43,t,22,WHITE,'mm')
 tag(img,1235,43,'握点与脚底    /    右斜站',23,WHITE,'mm')
 for r,(code,co) in enumerate(zip('AB',[MINT,ROSE])):
  y=76+310*r
  for i,n in enumerate(names):
   im=Image.open(OUT/code/'idle'/(n+'.png'));im=im.crop(im.getbbox());k=min(5,136//im.width,222//im.height);im=scaled(im,k);x=95+i*148
   panel(img,(x-70,y,x+70,y+284),PANEL if i%2==0 else PANEL2);img.alpha_composite(im,(x-im.width//2,y+139-im.height//2));tag(img,x,y+263,n,15,MUTED,'mm',False)
  t,L,j=frame(code,extras=False);x=1230;h=y+180
  panel(img,(1057,y,1419,y+284),PANEL);tag(img,1083,y+28,code,25,co,'mm');actor(img,t,x,h,2)
  for a,colr in [('nearHand',GOLD),('nearSole',MINT),('farSole',ROSE)]:
   u,z=j[a];u=x+(u-128)*2;z=h+(z-180)*2;d=ImageDraw.Draw(img);d.ellipse((u-6,z-6,u+6,z+6),outline=colr,width=2);d.line((u-9,z,u+9,z),colr);d.line((u,z-9,u,z+9),colr)
  tag(img,1238,y+213,'握点 '+str(tuple(j['nearHand']))+'     手势 '+str(tuple(j['farHand'])),17,GOLD,'mm');tag(img,1238,y+242,'近靴 '+str(tuple(j['nearSole']))+'     远靴 '+str(tuple(j['farSole'])),17,MINT,'mm');tag(img,1238,y+267,'街道脚点  (128, 179.5)',16,MUTED,'mm',False)
 img.convert('RGB').save(REV/'parts.png')

if __name__=='__main__':
 REV.mkdir(exist_ok=True)
 checks=[export(c,v) for c in 'AB' for v in views]
 lineup();sheet();details()
 town,heights=street();assert heights==[36,48,36]
 town.crop((384,264,1024,624)).convert('RGB').save(REV/'town-640.png')
 scaled(town.crop((500,321,908,508)),3).convert('RGB').save(REV/'town.png')
 img=base(336,132)
 for x,m in zip([62,168,262],trio):actor(img,m,x,118,1)
 img.save(REV/'native.png')
 writejson(OUT/'checks.json',dict(views=checks,scale='7/16',actors=['A','sword','B'],townFeet=spots,walkable=True,townHeightToGround=heights,idleSourceHeight=[82,108,82],oraReadback=True,elbowPoseGripCheck=True))
 inputs=[swordpath,SW/'H11/overview.png',SW/'H7/v02/B1/pixel/315.png',SW/'H7/v02/palette.csv',worldpath,TW/'stroll-v02/src/game.js',walkpath]
 writejson(OUT/'inputs.json',{str(p.relative_to(ART)).replace(chr(92),'/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
 print('8 views · alpha, masks, joints, pose and ORA OK. Street:',heights)
