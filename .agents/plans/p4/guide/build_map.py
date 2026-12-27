"""Build small, washed-down maps from the project's own layered town originals."""
from pathlib import Path
from PIL import Image, ImageEnhance

here = Path(__file__).resolve().parent
town = here.parents[2]/'tmp/m4-sound-win64/Project/Assets/Resources/TownV02'
output = here/'Resources/P4/guide'
output.mkdir(parents=True, exist_ok=True)
for variant in ('broken', 'repaired'):
    base = Image.open(town/'town_base.bytes').convert('RGBA')
    if variant == 'repaired':
        base.alpha_composite(Image.open(town/'town_bridge_open.bytes').convert('RGBA'))
    base.alpha_composite(Image.open(town/'town_clock_stopped.bytes').convert('RGBA'))
    image = ImageEnhance.Color(base.convert('RGB')).enhance(.72)
    image = Image.blend(image, Image.new('RGB', image.size, (21, 30, 49)), .35)
    image.resize((448,252), Image.Resampling.BOX).save(output/(variant+'.png'), optimize=True)
