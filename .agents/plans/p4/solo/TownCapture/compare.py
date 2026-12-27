"""Create a day/night contact sheet from the six unedited town captures."""
from hashlib import sha256
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[5]
RUN = ROOT/'.agents/tmp/p4-towncapture/town-6nhmljpq'
DEST = ROOT/'Builds/暮铃镇-城镇界面三案-20261228-000215/三案昼夜对照.png'
PIN = 'de56ec3d3bdefbd59303bdb6cfb1d509b078a3f65deee0aeabe3b6753db2868e'


def board():
    evidence = (RUN/'evidence.sha256').read_bytes()
    if sha256(evidence).hexdigest() != PIN:
        raise ValueError('Unreviewed capture set')
    hashes = {name: value for value, name in (s.split('  ', 1) for s in evidence.decode().splitlines())}
    width, height, pad, gap, label = 960, 540, 28, 20, 64
    sheet = Image.new('RGB', (2*width+gap+2*pad, 3*(height+label)+pad), '#121b25')
    draw = ImageDraw.Draw(sheet)
    bold = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 27)
    light = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
    rows = [('A', '铜铃青釉', '#70d8c9'), ('B', '纸墨游记', '#edc380'), ('C', '绯红战徽', '#fc8091')]
    for i, (key, title, accent) in enumerate(rows):
        y = i*(height+label) + label//2
        draw.rectangle((pad, y-13, pad+5, y+13), fill=accent)
        draw.text((pad+18, y-1), key, font=bold, fill=accent, anchor='lm')
        draw.text((pad+56, y-1), title, font=bold, fill='#f3f2ed', anchor='lm')
        for j, (scene, caption, color) in enumerate([('day', '白天', '#f2dba3'), ('night', '夜市', '#bfcaef')]):
            x = pad+j*(width+gap)
            draw.line((x+(190 if j==0 else 0), y, x+width-64, y), fill='#374452')
            draw.text((x+width, y-1), caption, font=light, fill=color, anchor='rm')
            source = RUN/f'{scene}-{key}.png'
            if sha256(source.read_bytes()).hexdigest() != hashes[source.name]:
                raise ValueError(source)
            with Image.open(source) as frame:
                if frame.size != (1280,720):
                    raise ValueError(frame.size)
                sheet.paste(frame.convert('RGB').resize((width,height), Image.Resampling.LANCZOS), (x,y+label//2))
    return sheet


if __name__ == '__main__':
    image = board()
    if not DEST.exists():
        with DEST.open('xb') as output:
            image.save(output, format='PNG')
    with Image.open(DEST) as result:
        if result.size != image.size or result.tobytes() != image.tobytes():
            raise ValueError('Unexpected output; existing file preserved')
    print(DEST, image.size, sha256(DEST.read_bytes()).hexdigest())
