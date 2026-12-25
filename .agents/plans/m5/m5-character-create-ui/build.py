"""Materialize the local-only character preview under .agents/tmp."""
from pathlib import Path
import json, shutil
from PIL import Image

PLAN = Path(__file__).resolve().parent
AGENTS = PLAN.parents[2]
OUT = AGENTS / 'tmp/m5-character-create-ui'
OUT.mkdir(exist_ok=True, parents=True)
ATLAS = AGENTS / 'art/swordsman/2026-12-25/outfit-motion-v01'
TOWN = AGENTS / 'art/maps/dusk-town-rework-v1/production-a/districts-v02/world.png'
manifest = json.loads((ATLAS / 'manifest.json').read_text(encoding='utf-8'))
page, cell = divmod(manifest['slots']['i00'], 64)
x, y = cell % 8 * 256, cell // 8 * 192
for preset in ('base', 'sleeve', 'sword', 'both'):
    with Image.open(ATLAS / manifest['pages'][page][preset]) as sheet:
        sprite = sheet.crop((x, y, x + 256, y + 192))
        portrait = sprite.crop((80, 56, 176, 192))
        assert portrait.getbbox() == tuple(n - d for n, d in zip(sprite.getbbox(), (80, 56, 80, 56)))
        portrait.save(OUT / (preset + '.png'))
with Image.open(TOWN) as town:
    town.crop((1100, 128, 1500, 472)).save(OUT / 'town.png')
for file in ['index.html', 'ui.js', 'style.css']:
    shutil.copyfile(PLAN / file, OUT / file)
print(OUT / 'index.html')
