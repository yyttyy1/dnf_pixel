"""Compile the local pixel drawings; one character = one source pixel."""
import json
from pathlib import Path
from PIL import Image, ImageColor

PACK = Path(__file__).resolve().parents[1]
UI = json.loads((PACK.parent / 'U1/ui.json').read_text('utf-8'))
COLORS = dict(zip('#:vrswWbctYhdaul', (
    'outline','blue','face','raised','rim','muted','highlight',
    'bronze','copper','brass','focus','hp','danger','aqua','mp','success'), strict=True))
RGBA = {code: ImageColor.getrgb(UI['palette'][name]) + (255,) for code, name in COLORS.items()}


def drawings():
    for src in sorted((PACK/'source').glob('*.pix')):
        for block in src.read_text('utf-8').strip().split('\n\n'):
            label, *rows = block.splitlines()
            family, key, title = label.split()
            width, height = UI['icons'][family]
            assert 1 <= len(rows) <= height-4, (key, len(rows))
            art = Image.new('RGBA', (width, height))
            edges = Image.new('RGBA', art.size)
            y0 = (height-len(rows)) // 2
            for y, line in enumerate(rows, y0):
                assert 1 <= len(line) <= width-4, (key, y, line)
                for x, code in enumerate(line, 2):
                    if code != '.':
                        art.putpixel((x, y), RGBA[code])
                        for neighbor in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                            edges.putpixel(neighbor, RGBA['#'])
            yield family, key, title, Image.alpha_composite(edges, art)


if __name__ == '__main__':
    (PACK/'png').mkdir(exist_ok=True)
    icons = {}
    for family, key, title, art in drawings():
        assert key not in icons, key
        path = f'png/{key}.png'
        art.save(PACK/path)
        icons[key] = dict(kind=family, name=title, sourceSize=art.size, file=path)
    (PACK/'icons.json').write_text(json.dumps(icons, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print('icons:', len(icons))
