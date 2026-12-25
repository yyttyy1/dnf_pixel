"""Original four-pose calibration jig. No game images are used."""
from pathlib import Path
import json

from PIL import Image, ImageDraw


def make(name):
    base = Path(__file__).resolve().parent / 'samples' / name
    (base / 'frames').mkdir(parents=True, exist_ok=True)
    bad = name == 'bad'
    frames = []
    for i, (left, right, side, bob) in enumerate([
        ((45, 109), (78, 116), 'R', 0), ((58, 101), (78, 116), 'R', 3),
        ((51, 116), (82, 108), 'L', 0), ((51, 116), (69, 102), 'L', 3)
    ]):
        pose = f'swordsman_walk_{i}'
        if bad and i == 1:
            right = (83, 112)
        image = Image.new('RGBA', (128, 128))
        d = ImageDraw.Draw(image)
        for (x, y), color in [(left, '#7bbdda'), (right, '#f3a04d')]:
            d.line((64, 78 + bob, x, y - 4), color, 5)
            d.rectangle((x - 5, y - 6, x + 7, y - 1), fill=color)
        d.rounded_rectangle((48, 38 + bob, 80, 83 + bob), 6, '#456080', '#9bc6d0', 2)
        d.rectangle((54, 44 + bob, 74, 53 + bob), '#132d43')
        d.rectangle((59 + 3*i, 47 + bob, 62 + 3*i, 50 + bob), '#f5da85')
        gy = 65 + bob
        d.line((54, gy, 113, gy), '#c3e3ed', 3)
        hands, grips = {}, {}
        for limb, x, color in [('L', 62, '#7bbdda'), ('R', 79, '#f3a04d')]:
            hy = gy - 7 if bad and i == 2 and limb == 'R' else gy
            d.rectangle((x - 4, hy - 4, x + 4, hy + 4), color, '#203749')
            hands[limb], grips[limb] = [x, hy], [x, gy]
        if bad and i == 0:
            d.line((113, gy, 127, gy), '#c3e3ed', 3)
        file = f'frames/{pose}.png'
        image.save(base / file)
        frames.append(dict(pose_id=pose, file=file, segment='walk', source_ms=i*110,
                           hold_ms=130 if bad and i == 3 else 110, event='', root_offset=[0, 0],
                           contacts={side: list(right if side == 'R' else left)},
                           hands=hands, grips=grips))
    if bad:
        frames[2], frames[3] = frames[3], frames[2]
    sample = dict(action='walk', canvas=[128, 128], ground_y=116, source='T1/fixtures.py',
                  license='Project original / QA fixture only', frames=frames)
    (base / 'manifest.json').write_text(json.dumps(sample, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    for label in ['good', 'bad']:
        make(label)
