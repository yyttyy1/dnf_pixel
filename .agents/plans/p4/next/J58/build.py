"""Build the dressing mirror views using the J53 clock and equipment."""
import json
from pathlib import Path
from PIL import Image, ImageOps
from pose import SIZE, pose
from profile import profile


HERE = Path(__file__).resolve().parent
SOURCE = HERE.with_name('J53')
IDLE = json.loads((SOURCE / 'index.json').read_text(encoding='utf8'))
VIEWS = {'front': '正面', 'right': '右侧', 'back': '背面', 'left': '左侧'}


def load(path):
    with Image.open(path) as im:
        return im.copy()


def save(im, path):
    dst = HERE / path
    dst.parent.mkdir(exist_ok=True, parents=True)
    im.save(dst)
    return path


def project(frame, view, phase):
    key = view + '-' + frame['id']
    folder = f'parts/{key}/'
    side = view in ('left', 'right')
    rear = view == 'back'
    flip = view in ('left', 'front')
    # Grip coordinates are pixel centres, not normalized UVs. Fan the blade
    # out on the sword side for both end views, away from the legs.
    grip_x = 124 if side else 107
    target = 255 - grip_x if view in ('left', 'back') else grip_x
    shift = target - (255 - 111 if flip else 111)

    def point(xy, dx=0):
        x,y = xy
        return [(255 - x if flip else x) + dx, y]

    def source(path):
        image = load(SOURCE / path)
        return ImageOps.mirror(image) if flip else image

    if side:
        images = profile(flip, phase)
        heels = {'heel.R':[117,180], 'ball.R':[125,180], 'heel.L':[132,177], 'ball.L':[140,177]}
        feet = {k: point(xy) for k, xy in heels.items()}
    else:
        images = pose(rear, phase)
        heels = {'heel.R':[116,180], 'ball.R':[113,180], 'heel.L':[139,180], 'ball.L':[142,180]}
        feet = {k: ([255-x,y] if rear else [x,y]) for k,(x,y) in heels.items()}

    paths = {k: save(im, folder + k + '.png') for k, im in images.items()}
    sleeves = {s: {p: paths[s+'-'+p] for p in parts} for s, parts in frame['sleeves'].items()}
    weapons = {'none': frame['weapons']['none']}
    for weapon, meta in frame['weapons'].items():
        if weapon == 'none':
            continue
        blade = Image.new('RGBA', SIZE)
        blade.paste(source(meta['image']), (shift,0))
        weapons[weapon] = dict(image=save(blade, folder + weapon + '.png'),
                               **{k: point(meta[k], shift) for k in ('tip','guard','pommel')})
    return dict(frame, id=key, key=f"swordsman/town/{view}/{frame['id']}", view=view,
                name=VIEWS[view] + '站街', body=paths['body'], hands=paths['hands'], feet=feet,
                gripMain=point(frame['gripMain'],shift), sleeves=sleeves, weapons=weapons, weaponBehind=rear)


def compose(frame, sleeve, weapon):
    img = Image.new('RGBA', SIZE)
    paths = [frame['body'], frame['sleeves'][sleeve]['back'], frame['sleeves'][sleeve]['front'], frame['hands']]
    paths.insert(0 if frame['weaponBehind'] else 2, frame['weapons'][weapon]['image'])
    for path in paths:
        img.alpha_composite(load(HERE / path))
    return img


def build():
    save(Image.new('RGBA', SIZE), 'parts/none.png')
    frames = [project(f, v, i) for v in VIEWS for i, f in enumerate(IDLE['frames'])]
    data = dict(IDLE, frames=frames)
    text = json.dumps(data, ensure_ascii=False, indent=2)
    (HERE / 'index.json').write_text(text + '\n', encoding='utf8')
    (HERE / 'index.js').write_text('window.J58 = ' + text + ';\n', encoding='utf8')
    sheet = Image.new('RGBA', (584,252), '#5d6272')
    for i, f in enumerate(frames[::6]):
        for j, s in enumerate(('base','sleeve')):
            w = ('worn_sword','watchman_blade','tempered_blade','gatebreaker_edge')[i] if j else 'none'
            img = compose(f,s,w)
            sheet.alpha_composite(img.crop((55,65,201,191)), (i*146,j*126))
    save(sheet.resize((2336,1008),Image.Resampling.NEAREST), 'preview.png')
    save(sheet,'native.png')
    print('J58:',len(frames), 'frames')


if __name__ == '__main__':
    build()
