"""python -B source/export.py  — Pillow only. Ordered keys paint from back to front."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import hashlib,io,json,zipfile,xml.etree.ElementTree as ET
from valley import dawn,mountains,trail
from ground import paving,hills,verge,apron,side
from props import pine,lookout,room
from paint import Image,W,H,layer

OUT=Path(__file__).resolve().parents[1]
SIZE=(2*W,2*H)
RP={'battle_mountain':'07a_drill','battle_mountain_pair':'07b_sling','battle_mountain_sentry':'07c_standards'}
def get_layers():
    return {'00_sunset':dawn(),'01_peaks':mountains(),'02_switchback':trail(),'03_sentry_bridge':lookout(),
      '04_sandstone':paving(),'05_copse':hills(),'06_ribbon_tree':pine(),'07a_drill':room(1),'07b_sling':room(2),
      '07c_standards':room(3),'08_moss':verge(),'09_ledge':apron(),'10_wall':side()}

def write_png(im):
    s=io.BytesIO();im.save(s,'PNG');return s.getvalue()

def ora(layers,preview):
    doc=ET.Element('image',{'version':'0.0.3','w':str(W),'h':str(H),'name':'Dusk Pass S1'})
    stack=ET.SubElement(doc,'stack')
    with zipfile.ZipFile(OUT/'source'/'mountain.ora','w') as z:
        z.writestr('mimetype',b'image/openraster')
        for name,im in reversed(layers.items()):
            src='data/'+name+'.png';z.writestr(src,write_png(im))
            visible='hidden' if name in ('03_sentry_bridge','07b_sling','07c_standards') else 'visible'
            ET.SubElement(stack,'layer',name=name,src=src,visibility=visible,x='0',y='0',opacity='1.0')
        z.writestr('stack.xml',ET.tostring(doc,encoding='UTF-8',xml_declaration=True))
        z.writestr('mergedimage.png',write_png(preview));z.writestr('Thumbnails/thumbnail.png',write_png(preview.resize((256,144),Image.Resampling.NEAREST)))

if __name__=='__main__':
    for folder in ['layers','preview','review']:(OUT/folder).mkdir(exist_ok=True)
    layers=get_layers()
    for key,im in layers.items(): im.resize(SIZE,Image.Resampling.NEAREST).save(OUT/'layers'/(key+'.png'))
    manifest={'version':'v01','status':'candidate','size':SIZE,'art_grid':[W,H],'ppu':32,'pivot':[.5,.5],'filter':'Point','order':'back-to-front, behind actors','variants':{}}
    for name,variant in RP.items():
        keys=[k for k in layers if (not k.startswith('07') or k==variant) and (k!='03_sentry_bridge' or name.endswith('sentry'))]
        im=layer()
        for k in keys:im.alpha_composite(layers[k])
        if name=='battle_mountain':ora(layers,im)
        out=OUT/'preview'/(name+'.png');im.resize(SIZE,Image.Resampling.NEAREST).save(out)
        manifest['variants'][name]={'layers':keys,'sha256':hashlib.sha256(out.read_bytes()).hexdigest()}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
