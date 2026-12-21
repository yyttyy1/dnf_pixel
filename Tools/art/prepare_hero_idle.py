"""Prepare temporary composite idle frames; does not create five-part paper-doll art.
Requires Pillow. Source and originals remain untouched.
"""
from pathlib import Path
import json
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / '.agents/art/swordsman/2026-12-21/白发剑士待机四帧.png'
OUT = ROOT / 'Assets/Art/Characters/Swordsman/IdleV2'


def main():
    sheet = Image.open(SOURCE).convert('RGBA')
    assert sheet.width % 4 == 0
    cleaned = []
    boxes = []
    for index in range(4):
        size = sheet.width // 4
        tile = sheet.crop((index * size, 0, (index + 1) * size, sheet.height))
        pixels = tile.load()
        background = pixels[0, 0][:3]
        tolerance = 48
        for y in range(tile.height):
            for x in range(tile.width):
                rgba = pixels[x, y]
                if (max(abs(rgba[c] - background[c]) for c in range(3)) <= tolerance
                        and rgba[1] > rgba[0] + 8 and rgba[1] > rgba[2] + 8):
                    pixels[x, y] = (rgba[0], rgba[1], rgba[2], 0)
        # Remove residual green fringe from antialiased/softened source edges.
        for y in range(tile.height):
            for x in range(tile.width):
                r, g, b, a = pixels[x, y]
                if a and g > r * 1.10 and g > b * 1.04 and g - min(r, b) > 18:
                    pixels[x, y] = (r, g, b, 0)
        bbox = tile.getbbox()
        if not bbox:
            raise ValueError('Empty frame')
        boxes.append(bbox)
        cleaned.append(tile.crop(bbox))
    # Single scale across all frames; stable foot baseline. 128px is temporary.
    scale = min(112 / max(im.height for im in cleaned), 112 / max(im.width for im in cleaned))
    OUT.mkdir(parents=True, exist_ok=True)
    frames = []
    for i, im in enumerate(cleaned):
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.Resampling.NEAREST)
        frame = Image.new('RGBA', (128, 128))
        frame.alpha_composite(im, ((128 - im.width) // 2, 120 - im.height))
        frame.save(OUT / f'hero_idle_{i}.png')
        frames.append(frame)
    preview = ROOT / '.agents/art/swordsman/2026-12-21/hero_idle_preview.gif'
    previews = []
    for frame in frames:
        bg = Image.new('RGBA', frame.size, (27, 32, 44, 255))
        bg.alpha_composite(frame)
        previews.append(bg.convert('RGB').resize((512, 512), Image.Resampling.NEAREST))
    previews[0].save(preview, save_all=True, append_images=previews[1:], duration=200, loop=0)
    (OUT / 'provenance.json').write_text(json.dumps({
        'source': SOURCE.relative_to(ROOT).as_posix(),
        'kind': 'temporary composite, not separated',
        'frame_ms': 200, 'canvas': [128, 128], 'source_boxes': boxes,
        'method': '4 equal cells; global background key tolerance 48 plus green fringe removal (specific to this nongreen character); shared nearest scale; baseline 120',
    }, indent=2), encoding='utf-8')
    print('Prepared 4 temporary RGBA frames and GIF preview:', preview)


if __name__ == '__main__':
    main()
