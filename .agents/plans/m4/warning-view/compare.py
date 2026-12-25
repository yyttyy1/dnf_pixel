"""Composite actual Unity premultiplied warning buffers over read-only S1/S2 exports."""
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw

here = Path(__file__).resolve().parent
art = here.parents[2] / 'art/production-v1'
panels = [
    ('watcher_charge_L480', '巡山冲撞 · 向左', '308 × 76', 234, 440, 'S1/preview/battle_mountain.png'),
    ('thrower_stone_R480', '飞石 · 锁定落点', '106 × 80  矩形', 438, 440, 'S1/preview/battle_mountain_pair.png'),
    ('gate_charge_R480', '守门冲撞 · 向右', '356 × 82', 540, 440, None),
    ('gate_slam_R480', '短距砸击', '174 × 94  椭圆', 400, 440, None),
    ('gate_wall_charge_L51', '撞墙冲锋 · 左墙', '127 × 86  截短', 0, 440, None),
    ('gate_wall_charge_R51', '撞墙冲锋 · 右墙', '127 × 86  截短', 778, 440, None),
    ('gate_slam_L0', '左上角砸击', '裁切 · 不移心', 0, 398, None),
]
font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
head = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 20)
sheet = Image.new('RGB', (1044, 1004), '#181c24')
draw = ImageDraw.Draw(sheet)
draw.text((18, 13), '脚底预警', '#fedaca', head)
draw.text((178, 13), '旧版', '#e2e4ea', head)
draw.text((608, 13), '候选', '#e2e4ea', head)
for n, (name, title, value, x, y, source) in enumerate(panels):
    top = 55 + n * 130
    draw.text((18, top + 34), title, '#ffdaa5', font)
    draw.text((18, top + 66), value, '#b6c2d5', font)
    background = Image.open(art / (source or 'S2/preview/available.png')).convert('RGBA')
    rect = x, y, x + 416, y + 120
    for i, key in enumerate(['old', 'new']):
        raw = Image.open(here / f'base/{name}-{key}.png').crop(rect)
        layer = Image.frombytes('RGBa', raw.size, raw.tobytes()).convert('RGBA')
        frame = Image.alpha_composite(background.crop(rect), layer)
        sheet.paste(frame, (178 + i * 430, top))
draw.text((18, 965), 'Unity 2022.3.62f3 Play Mode  ·  1194 × 672 预警层原寸裁图  ·  背景为 S1 / S2 离线合成，非场景截图', '#b6c2d5', font)
sheet.save(here / 'comparison.png')
