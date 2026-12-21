from pathlib import Path
from PIL import Image, ImageDraw, ImageChops

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png'
OUT = ROOT / '.agents/art/swordsman/2026-12-22/hair-adjust-keypose-v2'

base = Image.open(SOURCE).convert('RGBA')
# Reuse the source pixels, not a thin polyline: same arm width, cuff and fist.
mask = Image.new('L', base.size, 0)
md = ImageDraw.Draw(mask)
md.polygon([(76, 65), (80, 65), (84, 73), (87, 82), (86, 89),
            (79, 91), (77, 83), (76, 74)], fill=255)
arm = base.copy()
arm.putalpha(ImageChops.multiply(base.getchannel('A'), mask))
body = base.copy()
body.putalpha(ImageChops.multiply(base.getchannel('A'), ImageChops.invert(mask)))
# Flip the original lowered arm upward around its shoulder. Gentle rotation only.
raised = arm.crop((75, 64, 88, 92)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
raised = raised.rotate(-12, resample=Image.Resampling.NEAREST, expand=True)
back = Image.new('RGBA', base.size)
back.alpha_composite(raised, (79, 37))
# The source body and head occlude the root; do not draw a chest connection.
back.alpha_composite(body)
OUT.mkdir(parents=True, exist_ok=True)
back.save(OUT / 'hair_adjust_keypose.png')
# Side-by-side original and proposed pose at integer nearest-neighbour scale.
stage = Image.new('RGBA', (256, 128), (38, 43, 55, 255))
stage.alpha_composite(base, (0, 0))
stage.alpha_composite(back, (128, 0))
stage.resize((1024, 512), Image.Resampling.NEAREST).convert('RGB').save(OUT / 'comparison.png')
print(OUT)
