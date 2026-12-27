"""Run with Python and Pillow. Rasterize bodies, resolve overlapping layers and export Unity PNGs."""
from PIL import Image, ImageDraw
from characters import ROOT, ROLES, ink

OUT = ROOT / 'Resources/P4/portraits'
HEAD = {'head', 'chestnut curls', 'feather cap', 'bun and face', 'glasses', 'midnight hair',
        'moon hood', 'silver beard', 'watch cap', 'hair'}
FACE_CROP = {'smith': (0,4), 'bard': (4,2), 'granny': (9,7), 'mage': (7,1), 'mayor': (9,3), 'guard': (4,4)}
MIRROR = {'bard','mage','guard'}


def paint(role, frame, street=True):
    # All parts move by whole pixels. Shoe planes never inherit the shoulder translation.
    i = frame % 4
    lift = (0, -1, -1, 0)[i]
    follow = (0, 0, -1, -1)[i]
    wind = (0, -1, 0, 1)[i]
    result = Image.new('RGBA', (64,64))
    for part, image in ink.layers:
        x, y = 0, lift
        if part == 'feet':
            y = 0
        elif part in HEAD:
            x = -follow
        elif part == 'back':
            if role in ('guard', 'bard', 'mage'):
                x, y = wind, follow
        elif part in ('red scarf', 'tassel'):
            x, y = (wind if part == 'red scarf' else -wind), follow
        elif part == 'pear lute':
            x, y = -follow, wind
        elif part in ('wicker and fruit', 'seal book'):
            x, y = follow, wind
        elif part == 'moon wand':
            x, y = -follow, 2 * lift
        elif part == 'brass key':
            x, y = wind, follow - 1
        result.alpha_composite(image, (x,y))
    draw = ImageDraw.Draw(result)
    if role == 'smith':
        # A moving reflection on the sloping hammer face.
        px = (6,7,8,7)[i]
        draw.line((px, 19+lift, px+2, 17+lift), ink.colors['Y'])
    if role == 'mage':
        x, y = 51-follow, 28+2*lift
        draw.point((x,y), ink.colors['Y'])
        if i in (1,2):
            draw.line((x-1,y,x+1,y), ink.colors['c5'])
        if i == 2:
            draw.line((x,y-1,x,y+1), ink.colors['c5'])
    if street and role in MIRROR:
        result = result.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return result


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    board = Image.new('RGB',(392, 6*104), '#1d2135')
    loops = [Image.new('RGB',(3*72,2*72),'#d8c19d') for _ in range(4)]
    for row, (role, render) in enumerate(ROLES.items()):
        render()
        frames = [paint(role,i) for i in range(4)]
        assert frames[0].tobytes() == paint(role,4).tobytes()
        assert len({img.tobytes() for img in frames}) == 4
        assert len({img.crop((0,56,64,64)).tobytes() for img in frames}) == 1
        strip = Image.new('RGBA',(256,64))
        for col, img in enumerate(frames):
            x0,y0,x1,y1 = img.getbbox()
            assert 0 < x0 and x1 < 64 and 0 < y0 and y1 == 58, (role,col,img.getbbox())
            strip.paste(img,(64*col,0))
            loops[col].paste(img, (row%3*72+4,row//3*72+4), img)
        x, y = FACE_CROP[role]
        face = paint(role,0,street=False).crop((x,y,x+48,y+48)).resize((96,96), Image.Resampling.NEAREST)
        for name, image in [(role,strip), (role+'_face',face)]:
            target = OUT / (name+'.png')
            image.save(target, optimize=True)
            with Image.open(target) as check:
                assert check.size == image.size and check.mode == 'RGBA' and check.tobytes() == image.tobytes()
                assert set(check.getchannel('A').tobytes()) == {0,255}
        y = row*104+4
        tile = Image.new('RGB',(384,96), '#34364d')
        for col,img in enumerate(frames):
            offset = 6+70*col
            tile.paste('#d8c19d' if col % 2 == 0 else '#777e96',(offset,16,offset+64,80))
            tile.paste(img,(offset,16),img)
        tile.paste(face,(288,0),face)
        board.paste(tile,(4,y))
        print(role, '4 separate frames; foot Y=58; 1s loop; 96px bust OK')
    board.resize((board.width*2,board.height*2), Image.Resampling.NEAREST).save(ROOT/'preview.png')
    images = [im.resize((im.width*4,im.height*4),Image.Resampling.NEAREST) for im in loops]
    images[0].save(ROOT/'idle.png',save_all=True,append_images=images[1:],duration=250,loop=0)


if __name__ == '__main__':
    build()
