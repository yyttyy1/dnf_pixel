"""Extract the approved OpenRaster cast for Blender (run in Python with Pillow)."""
import io, json, sys, zipfile, xml.etree.ElementTree as ET
from PIL import Image
from motion import REF, TMP, CAST, SLOTS, SOCKETS

for tag in sys.argv[1:] or CAST:
    with zipfile.ZipFile(REF/'source/layers'/f'{tag}.ora') as source:
        layers = [Image.open(io.BytesIO(source.read(n.attrib['src']))).convert('RGBA')
                  for n in ET.fromstring(source.read('stack.xml')).findall('./stack/layer')]
    combined = Image.new('RGBA',(64,64))
    costume = []
    for slot, i, bone, px, py, *mask in SLOTS[tag]:
        # Make one closed volume per painted cell; convex masses have a deeper interior.
        part = Image.new('RGBA',(64,64))
        for y in range(64):
            for x in range(64):
                if not mask or mask[0](x,y): part.putpixel((x,y),layers[i].getpixel((x,y)))
        cells = []
        for y in range(64):
            for x in range(64):
                r,g,b,a = part.getpixel((x,y))
                if not a: continue
                assert a == 255
                radius = 1
                for step in range(1,6):
                    if any(not (0<=x+u<64 and 0<=y+v<64 and part.getpixel((x+u,y+v))[3])
                           for u,v in ((step,0),(-step,0),(0,step),(0,-step))): break
                    radius += 1
                cells.append([x,y,round(.24+radius*.13,2),r,g,b])
        assert cells, slot
        for name,(layer,u,v) in SOCKETS[tag].items():
            if layer==slot: assert part.getpixel((u,v))[3], (tag,name,u,v)
        combined = Image.alpha_composite(part,combined)
        costume.append(dict(slot=slot,bone=bone,pivot=[px,py],depth=(len(layers)-1-2*i)*1.3,cells=cells))
    assert combined.tobytes() == Image.open(REF/'sprites'/f'{tag}.png').convert('RGBA').tobytes()
    target = TMP/tag
    target.mkdir(parents=True,exist_ok=True)
    (target/'costume.json').write_text(json.dumps(costume),encoding='utf8')
    print(tag, len(costume),'parts',sum(len(row['cells']) for row in costume),'cells')
