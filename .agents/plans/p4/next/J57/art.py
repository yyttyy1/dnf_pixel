"""C3 star keys drawn directly at inventory scale. Dots are transparent; one cell per pixel."""
import csv
from pathlib import Path
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
SHEET = Path('Assets/Resources/P4/forge/staves.png')
BASE = HERE.parents[3] / 'tmp/p4-j16/Project' / SHEET.with_name('items.png')

# J14 ink and metal, enamel and jewel ramps. Keep white reserved for the highest facets.
PALETTE = {
    '#': '0f153b', 'w': 'fdffff',
    'G': 'fff8e5', 'g': 'ffe695', 'a': 'f2a94f', 't': 'b65f37', 'u': '643335',
    'M': '88ffed', 'm': '71dad0', 'j': '2ca99d', 'l': 'b1dc83', 'd': '153862',
    'S': 'cdced9', 's': '859abd', 'h': '495a81', 'B': 'adc8ec', 'b': '56a3ff', 'n': '375fb5',
    'R': 'ffbb95', 'r': 'ff6767', 'c': '983049',
}

# The bow sits at lower left as in J48 idle. The teeth at upper right are deliberately
# broader than the worn prop: short notch, leaves, long fork, then a castellated bit.
KEYS = {
    'worn_staff': '''
................Gg
...............Gggga
...............gaat
..............Gaat
.............Ggggaa
............Mgat.tt
...........Mmjt
..........Mmj
.........Mmj
.....G..Mmj
.....GgGgj
....Ggggat
GGgggddgaat
.GgamMMjggaa
..gajwmjgat
...atjjat
...agggaat
..Ggat.tat
..ga....ta
..a......t
''',
    'watchman_staff': '''
..............l
.............lM...lM
.............lmm.lMm
.............mjmMmlj
.............jjjjj
............Gggaj
...........Mmjaa
..........Mmj
.....l...Mmj
..ll.lm.Ggj
..Mmlmj.Gga
...jMMd..ga
G...MMm...gg
GMMMGgmmm.ga
Gg.mgaj..gat
ga.mj.mj.gat
.ggm..jjgat
.aggaaagat
..tagggat
....ttt
''',
    'tempered_staff': '''
...............ww
..............wSs
..............wSh..S
.............wSh.wSs
.............wSgSSs
............GgSssh
...........Bbgah
..........Bbn
.....w...Bbn
...ww...Bbn
..wS...Ggn
.wSs..tagt
wSs...M
wSh..MMb...w
Ss.MwwMbb.SS
SsggMbbnn.Ss
.sS..bbn.Ss
.hsSs.n.Ssh
..hssSSsh
....hhhh
''',
    'gatebreaker_staff': '''
...............Ggg
..............Ggaga
.............GgRrat
.............grrcgag
............Gagcgtaa
...........Rrgaa..t
..........Rrc.at
.........Rrc
....G...Rrc
G...Gg.Ggc.G
GGggaaggggga
.Ggugrgugga
GgugRrcgguat
GugRrrrcggua
GgRrwrrrccgg
gugcrrrcggua
gaugcrcgguat
.gaugcgutat
..gaauugat
....agga
''',
}


def paint(rows):
    rows = rows.strip().splitlines()
    assert len(rows) == 20 and max(map(len, rows)) <= 20
    icon = Image.new('RGBA', (24, 24))
    for y, row in enumerate(rows, 2):
        for x, symbol in enumerate(row, 2):
            if symbol != '.':
                icon.putpixel((x, y), ImageColor.getcolor('#'+PALETTE[symbol], 'RGBA'))
    # Use the same one-pixel, four-neighbour contour as the swords; no diagonal bloat.
    alpha = icon.getchannel('A')
    outline = alpha.filter(ImageFilter.Kernel((3, 3), (0,1,0, 1,1,1, 0,1,0), scale=1))
    edged = Image.new('RGBA', icon.size)
    edged.paste('#'+PALETTE['#'], (0,0,24,24), outline)
    edged.alpha_composite(icon)
    return edged


def sheet():
    image = Image.new('RGBA', (96, 24))
    for i, rows in enumerate(KEYS.values()):
        image.alpha_composite(paint(rows), (24*i, 0))
    return image


def preview(image):
    """The reference props and J14 swords appear only on this comparison plate."""
    bg, slot, accent = '#181c2c', '#363c54', '#ffe695'
    plate = Image.new('RGB', (804, 468), bg)
    pen = ImageDraw.Draw(plate)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
    def caption(x, y, text, color='#b5bfd8'):
        pen.text((x, y), text, font=font, fill=color, anchor='mm')
    def show(x, y, tile, scale=1):
        w, h = int(tile.width * scale), int(tile.height * scale)
        tile = tile.resize((w,h), Image.Resampling.NEAREST)
        plate.paste(tile, (x-w//2, y-h//2), tile)
    with (HERE.parent / 'G08/weapons.csv').open(encoding='utf-8-sig') as f:
        names = {row['itemId']: row['name'] for row in csv.DictReader(f)}
    old = Image.open(BASE).convert('RGBA')
    for y, text in ((29, '星钥'), (100, '手持 ×3'), (225, '图标 ×4'), (299, '原寸 24'),
                    (348, '装备 32'), (416, '工坊 48')):
        caption(60, y, text, accent if y in (29,225) else '#b5bfd8')
    for i, key in enumerate(KEYS):
        x = 200 + 166*i
        caption(x, 29, names[key], accent)
        prop = Image.open(HERE.parent / f'J48/layers/{key}/idle-00.png')
        show(x, 100, prop.crop(prop.getbbox()), 3)
        icon = image.crop((24*i,0,24*(i+1),24))
        show(x, 225, icon, 4)
        for y, size in ((299,24), (348,32), (416,48)):
            pen.rectangle((x-66,y-size//2-5,x+65,y+size//2+4), fill=slot)
            show(x-30, y, old.crop((24*i,0,24*(i+1),24)), size/24)
            show(x+30, y, icon, size/24)
    return plate


if __name__ == '__main__':
    target = HERE / SHEET
    target.parent.mkdir(parents=True, exist_ok=True)
    icons = sheet()
    icons.save(target)
    preview(icons).save(HERE / 'contacts.png')
