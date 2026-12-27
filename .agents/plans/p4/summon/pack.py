"""Repackage the project's original E3 frames and S3 dojo for the familiar trial."""
from pathlib import Path
from PIL import Image

here = Path(__file__).resolve().parent
art = here.parents[2] / 'art/production-v1'
out = here / 'Resources/P4/summon'
out.mkdir(exist_ok=True, parents=True)
dojo = Image.open(art / 'S3/plates/dojo-floor-test.png')
assert dojo.size == (600, 338)
dojo.crop((0, 44, 600, 290)).save(out / 'dojo.png')
sheet = Image.new('RGBA', (2048, 6 * 224))
for phase in (1, 2):
    root = art / 'E3/frames'
    idle = root / f'p{phase}_idle'
    slam = root / f'p{phase}_gate_slam'
    clips = [sorted(idle.glob('*.png')), sorted(slam.glob('warning*.png')),
             sorted(slam.glob('active*.png')) + sorted(slam.glob('recovery*.png'))]
    assert [len(x) for x in clips] == [6, 7, 8]
    for row, frames in enumerate(clips):
        for i, file in enumerate(frames):
            img = Image.open(file).convert('RGBA')
            assert img.size == (256, 224)
            sheet.paste(img, (i*256, (row+3*(phase-1))*224))
sheet.save(out / 'keeper.png')
