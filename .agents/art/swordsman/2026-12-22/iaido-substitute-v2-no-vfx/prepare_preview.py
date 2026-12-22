from pathlib import Path
from collections import deque
from PIL import Image, ImageDraw
import json

root = Path(__file__).resolve().parent
source = Image.open(root / '拔刀斩纯角色.png').convert('RGB')
w, h = source.size
cw, ch = w // 4, h // 2
durations = [300, 140, 160, 220, 60, 100, 180, 450]
frames, previews = [], []
for i in range(8):
    cell = source.crop((i % 4 * cw, i // 4 * ch, (i % 4 + 1) * cw, (i // 4 + 1) * ch))
    px = cell.load()
    seen = bytearray(cw * ch)
    q = deque()
    def add(x, y):
        idx = y * cw + x
        if seen[idx]:
            return
        r, g, b = px[x, y]
        if max(r, g, b) - min(r, g, b) <= 14 and 65 <= (r + g + b) / 3 <= 155:
            seen[idx] = 1
            q.append((x, y))
    for x in range(cw):
        add(x, 0)
        add(x, ch - 1)
    for y in range(ch):
        add(0, y)
        add(cw - 1, y)
    while q:
        x, y = q.popleft()
        if x > 0: add(x - 1, y)
        if x + 1 < cw: add(x + 1, y)
        if y > 0: add(x, y - 1)
        if y + 1 < ch: add(x, y + 1)
    rgba = cell.convert('RGBA')
    rgba.putalpha(Image.frombytes('L', (cw, ch), bytes(0 if v else 255 for v in seen)))
    frame = Image.new('RGBA', (192, 192))
    frame.alpha_composite(rgba.resize((128, 187), Image.Resampling.NEAREST), (32, 0))
    frame.save(root / ('frame_%02d.png' % i))
    frames.append(frame)
    preview = Image.new('RGB', (192, 192), (104, 105, 104))
    preview.paste(cell.resize((128, 187), Image.Resampling.NEAREST), (32, 0))
    previews.append(preview.resize((384, 384), Image.Resampling.NEAREST))
previews[0].save(root / 'iaido_no_vfx.gif', save_all=True, append_images=previews[1:], duration=durations, loop=0, disposal=2)
frames[0].save(root / 'iaido_no_vfx.apng.png', save_all=True, append_images=frames[1:], duration=durations, loop=0, disposal=2, blend=0)
contact = Image.new('RGB', (768, 432), (104, 105, 104))
draw = ImageDraw.Draw(contact)
sheet = Image.new('RGBA', (768, 384))
for i, frame in enumerate(frames):
    x, y = i % 4 * 192, i // 4 * 216
    contact.paste(previews[i].resize((192, 192), Image.Resampling.NEAREST), (x, y))
    draw.text((x + 8, y + 196), '%02d | %d ms' % (i + 1, durations[i]), fill=(240, 240, 240))
    sheet.alpha_composite(frame, (i % 4 * 192, i // 4 * 192))
contact.save(root / 'contact_review.png')
sheet.save(root / 'frames_sheet.png')
record = {
    'status': 'REJECTED_ACTION_TEST_NOT_APPROVED',
    'user_feedback': '用户评价：不能说一塌糊涂吧，只能说十分糟糕，找找工具或者免费资源吧。该版已淘汰，不再作为可用动画或动作锚点。',
    'do_not_use_as_animation_anchor': True,
    'actual_model': 'hy-image-3.5; user-approved substitute, NOT Nano Banana 3 benchmark',
    'requested_action': 'Character-only drawing sword horizontal slash; NO sword light, arc, energy, afterimages or skill VFX',
    'reference_character': 'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png',
    'motion_reference': 'User QQ20261222-150345.mp4; latter-half motion only',
    'raw_size': [w, h], 'grid': [4, 2], 'preview_frame_size': [192, 192],
    'durations_ms': durations,
    'timing_note': 'Manually assigned preview timing, not generated motion timing.',
    'processing': 'Equal-cell crops, border-connected neutral gray removal, uniform nearest resizing, shared canvas padding. No pose repaint or animation repair.',
    'observations': ['No sword-light effect present in reviewed action frames', 'Visible anticipation and rightward physical sword pose compared to first failed attempt', 'Suspicious additional hilt near free hand', 'Sword tip crosses equal-cell boundary in some frames', 'Identity/pixel-grid details differ from original; needs review'],
    'alpha': 'Binary derived alpha; not native model transparency, possible enclosed gray residue',
    'unity_changed': False, 'equipment_layers_complete': False,
}
(root / 'test_result.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'raw_size': [w, h], 'frames': len(frames), 'durations_ms': durations, 'output': str(root / 'iaido_no_vfx.gif')}, ensure_ascii=False))
