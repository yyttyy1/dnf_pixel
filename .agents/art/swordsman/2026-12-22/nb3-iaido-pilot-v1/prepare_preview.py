from pathlib import Path
from collections import deque
from PIL import Image, ImageDraw
import json

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / '替代模型拔刀斩.png'
DURATIONS = [250, 120, 140, 180, 60, 90, 180, 450]
source = Image.open(SOURCE).convert('RGB')
w, h = source.size
cw, ch = w // 4, h // 2
frames = []
raw_preview = []
removed_counts = []
for i in range(8):
    cell = source.crop((i % 4 * cw, i // 4 * ch, (i % 4 + 1) * cw, (i // 4 + 1) * ch))
    pixels = cell.load()
    seen = bytearray(cw * ch)
    queue = deque()
    def add(x, y):
        index = y * cw + x
        if seen[index]:
            return
        r, g, b = pixels[x, y]
        if max(r, g, b) - min(r, g, b) <= 14 and 65 <= (r + g + b) / 3 <= 155:
            seen[index] = 1
            queue.append((x, y))
    for x in range(cw):
        add(x, 0)
        add(x, ch - 1)
    for y in range(ch):
        add(0, y)
        add(cw - 1, y)
    while queue:
        x, y = queue.popleft()
        if x > 0: add(x - 1, y)
        if x + 1 < cw: add(x + 1, y)
        if y > 0: add(x, y - 1)
        if y + 1 < ch: add(x, y + 1)
    rgba = cell.convert('RGBA')
    alpha = Image.frombytes('L', (cw, ch), bytes(0 if v else 255 for v in seen))
    rgba.putalpha(alpha)
    rgba.save(ROOT / ('cut_frame_%02d.png' % i))
    removed_counts.append(sum(seen))
    target = Image.new('RGBA', (192, 192))
    target.alpha_composite(rgba.resize((128, 187), Image.Resampling.NEAREST), (32, 0))
    target.save(ROOT / ('frame_%02d.png' % i))
    frames.append(target)
    raw = Image.new('RGB', (192, 192), (104, 105, 104))
    raw.paste(cell.resize((128, 187), Image.Resampling.NEAREST), (32, 0))
    raw_preview.append(raw.resize((384, 384), Image.Resampling.NEAREST))

raw_preview[0].save(ROOT / 'actual_result.gif', save_all=True, append_images=raw_preview[1:], duration=DURATIONS, loop=0, disposal=2)
contact = Image.new('RGBA', (192 * 4, 216 * 2), (32, 36, 43, 255))
draw = ImageDraw.Draw(contact)
for i, frame in enumerate(frames):
    x, y = i % 4 * 192, i // 4 * 216
    contact.alpha_composite(frame, (x, y))
    draw.text((x + 8, y + 196), '%02d | %d ms' % (i + 1, DURATIONS[i]), fill=(230, 230, 230, 255))
contact.convert('RGB').save(ROOT / 'contact_review.png')
sheet = Image.new('RGBA', (768, 384))
for i, frame in enumerate(frames):
    sheet.alpha_composite(frame, (i % 4 * 192, i // 4 * 192))
sheet.save(ROOT / 'frames_sheet.png')
record = {
    'status': 'FAILED_ACTION_TEST_NOT_APPROVED',
    'requested_route': 'nb3-pixel-character-craft adapted reference-guidance approach',
    'actual_model': 'hy-image-3.5 (default substitute explicitly accepted by user)',
    'not_original_nb3_benchmark': True,
    'original_model_attempt': 'Nano Banana 3 unavailable; rejected without generation or credits',
    'other_rejected_requests': ['native transparency unsupported', '2:1 aspect unsupported'],
    'successful_generations': 1,
    'input_character': 'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png',
    'motion_reference': 'C:/Users/Administrator/Downloads/QQ20261222-150345.mp4; latter-half slash; reference only',
    'raw_source_dimensions': [w, h],
    'raw_grid': [4, 2],
    'output_frame_dimensions': [192, 192],
    'durations_ms': DURATIONS,
    'timing_note': 'Preview timing manually assigned for review; not generated timing or measured motion.',
    'processing': 'Uniform cell crops; conservative border-connected neutral-gray key; nearest scaling and shared padding. No pose redraw, retiming repair, or manual animation substitute.',
    'background_pixels_removed': removed_counts,
    'known_failures': ['Body remains near ready pose; anticipation and drawing-sword action not achieved', 'Sword and sword effect relationship incorrect', 'Effects cross equal-cell boundaries and are clipped by uniform extraction', 'Pixel density and fine details differ from original'],
    'alpha_note': 'Binary alpha from deterministic background key, not native model alpha; may retain enclosed gray residue. Not production-cleaned.',
    'unity_modified': False,
    'official_layered_equipment_asset': False,
}
(ROOT / 'test_result.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'status': record['status'], 'outputs': ['actual_result.gif', 'contact_review.png', 'frames_sheet.png', 'test_result.json'], 'durations_ms': DURATIONS}, ensure_ascii=False))
