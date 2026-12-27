"""Review the layer changes on true 1x pixels and nearest-neighbour crops."""
from PIL import Image, ImageDraw
from build import OUT, NEXT, SIZE, MAGE, SWORD, read, load, frames


def painted(data, role, path, tone):
    im = load(NEXT/path)
    runs = data['masks'][role][path]
    colors = data['maps'][role][tone]
    px = im.load()
    for i, n in zip(runs[::2], runs[1::2]):
        for j in range(i, i+n):
            p = (j%256, j//256)
            c = '#' + bytes(px[p][:3]).hex()
            px[p] = (*bytes.fromhex(colors[c][1:]), 255)
    return im


def actor(data, pack, frame, tone, sleeve='base'):
    role = MAGE if pack in ('J48', 'J54') else SWORD
    im = Image.new('RGBA', SIZE)
    def place(path):
        im.alpha_composite(painted(data, role, pack+'/'+path, tone))
    place(frame['body'])
    if 'sleeves' in frame:
        for depth in ('back', 'front'):
            place(frame['sleeves'][sleeve][depth])
    place(frame['hands'])
    return im


def sheet(data):
    poses = [('J58', 0, 'base'), ('J53', 0, 'base'), ('J58', 12, 'sleeve'),
             ('J58', 21, 'sleeve'), ('J47', 18, 'base'),
             ('J48', 0, 'base'), ('J54', 0, 'base'), ('J54', 60, 'base'),
             ('J54', 120, 'base'), ('J54', 180, 'base')]
    image = Image.new('RGBA', (6*124, len(poses)*144), '#394359')
    for i, (pack, index, sleeve) in enumerate(poses):
        frame = list(frames(pack))[index]
        for j, tone in enumerate(data['tones']):
            im = actor(data, pack, frame, tone['id'], sleeve)
            image.alpha_composite(im.crop((66, 44, 190, 188)), (124*j, 144*i))
    for j, tone in enumerate(data['tones']):
        ImageDraw.Draw(image).rectangle((124*j+5, 5, 124*j+118, 11), fill=tone['swatch'])
    return image


if __name__ == '__main__':
    grid = sheet(read(OUT/'palette.json'))
    grid.save(OUT/'review.png')
    thumb = grid.crop((5*124, 0, 6*124, grid.height))
    proof = Image.new('RGBA', (5*124, 288))
    for i in range(10):
        proof.paste(thumb.crop((0, i*144, 124, i*144+144)), ((i%5)*124, (i//5)*144))
    temp = OUT.parents[3]/'tmp/p4-j55'
    temp.mkdir(exist_ok=True, parents=True)
    proof.resize((proof.width*4, proof.height*4), Image.Resampling.NEAREST).save(temp/'deep.png')
