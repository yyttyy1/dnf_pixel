"""Offline contact sheets generated from the shipped PNG pages, not source poses."""
from hashlib import sha256
from walk import *

for line in (HERE/'SHA256SUMS').read_text().splitlines():
    target,path=line.split('  ',1)
    assert sha256((HERE/'overlay'/path).read_bytes()).hexdigest()==target

a=read(OUT);old=read(OLD);frames=a['clips'][0]['frames']
def pose(i,s=0,t=0,w=0,original=False):
    data=old if original else a
    return render(standing if i<0 else unpack(data,OLD if original else OUT,data['clips'][0]['frames'][i]),t,s,w)

assert old['pages']==a['pages']
assert [x.get('ms') for x in frames]==[x.get('ms') for x in old['clips'][0]['frames']]
for n,p in enumerate(a['pages']):assert page(OUT,n).size==(p['w'],p['h'])

for half in range(2):
    series=[(f'{i:02}/{j+1}',pose(68+9*i+j)) for i in range(12*half,12*half+12) for j in range(9)]
    show('stop_accel_'+str(half),series,9,1)
show('brake',[(f'b{i:02}/{n+1}',pose(284+16*(i//7)+4*(i%7)+n)) for i in [0,1,2,3,7,8,9,10] for n in range(4)],4,1)
show('layers',[(f'{i}/{s}/{w}',pose([0,3,7,11,15,19][i],s,i,w)) for i in range(6) for s in [i%2] for w in range(5)],5,1)

# Match the original game's draw size of 224x168 and foot anchor on an unobstructed street crop.
back=Image.open(TMP.parent/'p4-walkreview-19495/f0.png').convert('RGBA').crop((105,28,253,265))
road=back.crop((30,0,94,237));bg=Image.new('RGBA',(144,165));bg.paste(road,(0,0));bg.paste(ImageOps.mirror(road),(64,0));bg.paste(road,(128,0))
canvas=Image.new('RGBA',(864,360),'#392e3a');d=ImageDraw.Draw(canvas)
def composite(img):
    cell=bg.copy();ds=ImageDraw.Draw(cell);ds.ellipse((48,143,96,149),'#9d875c')
    cell.alpha_composite(img.resize((224,168),Image.Resampling.NEAREST),(-40,-12));return cell
for r in range(2):
    for c,(name,slot) in enumerate([('idle',-1),('start / 03',66),('walk / 00',0),('walk / 12',12),('run / 00',24),('stop / 01',68)]):
        canvas.paste(composite(pose(slot,original=not r)),(c*144,r*180));d.text((c*144+14,r*180+165),['before','after'][r]+'   '+name,'#eeeeee')
canvas.resize((1728,720),Image.Resampling.NEAREST).save(PREVIEW/'street.png')
seq=[(-1,600)]+[(i,30) for i in range(64,68)]+[((15+i)%24,50) for i in range(37)]+[(i,30) for i in range(95,99)]+[(-1,320)]
images=[composite(pose(i)).resize((288,330),Image.Resampling.NEAREST) for i,_ in seq]
images[0].save(PREVIEW/'cycle.gif',save_all=True,append_images=images[1:],duration=[ms for _,ms in seq],loop=0,disposal=2)
