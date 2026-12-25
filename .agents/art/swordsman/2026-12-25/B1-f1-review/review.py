"""Offline comparison of repaired H9 against F1/v02's original S composite."""
import csv
import hashlib
import json
from itertools import accumulate
from pathlib import Path

from PIL import Image, ImageChops as C, ImageColor, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
BASE = OUT.parent
ROOT = BASE.parents[3]
FX = BASE.parents[1] / 'production-v1/F1/v02'
OLD = BASE / 'H9/clean-b'
NEW = BASE / 'B1-recovery/H9'
PARTS = ['Head', 'Expression', 'UpperBody', 'LowerBody', 'Weapon']
SIZE = (256, 192)
BG = '#283448'
INPUTS = {}


def source(path):
    INPUTS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def rows(path):
    with source(path).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def read(path):
    with Image.open(source(path)) as img:
        assert img.mode == 'RGBA', path
        return img.copy()


def count(mask):
    return mask.width * mask.height - mask.histogram()[0]


def holes(alpha):
    # Flood only the exterior, leaving enclosed transparent pixels at zero.
    filled = alpha.copy()
    assert not filled.getpixel((0, 0))
    ImageDraw.floodfill(filled, (0, 0), 127)
    return filled.point([255] + [0] * 255)


def display(pic, bg=BG):
    result = Image.new('RGB', SIZE, bg)
    result.paste(pic, mask=pic)
    return result


def reconstruct(row, pose, edits, palette):
    t = int(row['source_frame'])
    assert row['pose_id'] == pose['pose_id'] and pose['available'] and t == pose['ms']
    assert int(row['hold_ms']) == pose['hold'] and int(row['end_exclusive_ms']) == t + pose['hold']
    assert int(row['scale_ppu']) == 32 and (row['pivot_x'], row['pivot_y']) == ('128', '192')
    assert ROOT / pose['image'] == OLD / row['file']
    old, new = [read(folder / row['file']) for folder in (OLD, NEW)]
    merged = Image.new('RGBA', SIZE)
    owners = Image.new('L', SIZE)
    body = Image.new('L', SIZE)
    changed = Image.new('L', SIZE)
    for slot in PARTS:
        folder = Path(row['piece_dir'])
        file = folder / f'{slot}.png'
        mfile = folder / 'masks' / file.name
        if slot != 'Weapon':
            assert ROOT / pose['masks'][PARTS.index(slot)] == OLD / mfile
        piece, mask = read(NEW / file), read(NEW / mfile).getchannel(3)
        prior, prior_mask = read(OLD / file), read(OLD / mfile).getchannel(3)
        for edit in edits:
            if edit['part'] != slot:
                continue
            xy = (int(edit['x']), int(edit['y']))
            assert not changed.getpixel(xy) and not prior.getpixel(xy)[3] and not prior_mask.getpixel(xy)
            prior.putpixel(xy, palette[edit['palette']])
            prior_mask.putpixel(xy, 255)
            changed.putpixel(xy, 255)
        assert prior.tobytes() == piece.tobytes() and prior_mask.tobytes() == mask.tobytes(), (t, slot)
        assert piece.size == mask.size == SIZE
        for alpha in (piece.getchannel(3), mask):
            assert not sum(alpha.histogram()[1:255]), (t, slot)
        assert not C.multiply(mask, owners).getbbox() and not C.subtract(mask, piece.getchannel(3)).getbbox()
        owners = C.lighter(owners, mask)
        merged.paste(piece, mask=mask)
        if slot != 'Weapon':
            body = C.lighter(body, mask)
    assert merged.tobytes() == new.tobytes() and owners.tobytes() == new.getchannel(3).tobytes(), t
    assert count(changed) == len(edits) and changed.tobytes() == holes(old.getchannel(3)).tobytes(), t
    assert not holes(owners).getbbox() and Image.composite(new, old, changed).tobytes() == new.tobytes()
    grip = Image.new('L', SIZE)
    for anchor, key in zip(('Grip_Main', 'Grip_Off', 'Guard', 'Tip'), ('main', 'off', 'guard', 'tip')):
        coord = [int(row[anchor + '_' + axis]) for axis in 'xy']
        assert coord == pose['measured'][anchor] and [n + .5 for n in coord] == pose[key]
        if key in ('main', 'off'):
            x, y = pose[key]
            ImageDraw.Draw(grip).ellipse((x-8, y-8, x+8, y+8), fill=255)
    return old, merged, body, grip, changed


def inspect():
    spec = json.loads(source(FX / 'timing.json').read_text('utf-8'))
    action = spec['actions']['S']
    assert spec['pivot'] == [128, 192] and spec['ppu'] == 32 and tuple(spec['size']) == SIZE
    assert (action['event'], action['stop'], action['end']) == (343, 90, 600)
    sheets = [read(FX / action['layers'][k]) for k in ('back', 'front')]
    timeline = rows(NEW / 'frames.csv')
    assert timeline == rows(OLD / 'frames.csv')
    edits = rows(NEW / 'edits.csv')
    palette = {r['key']: ImageColor.getrgb(r['hex_srgb']) + (255,) for r in rows(BASE / 'H7/v02/palette.csv')}
    data, pictures, keys = [], [], {}
    cursor = 0
    with Image.open(source(FX / 'review/S-native.apng')) as baseline:
        assert baseline.n_frames == len(timeline) == 29
        for i, (row, p) in enumerate(zip(timeline, action['poses'], strict=True)):
            t, hold = int(row['source_frame']), int(row['hold_ms'])
            assert t == cursor and hold > 0
            cursor += hold
            stop = int(row['hitstop_if_hit_ms'])
            assert stop == (action['stop'] if t == action['event'] else 0)
            old, actor, body, grip, changed = reconstruct(row, p, [r for r in edits if float(r['t_ms']) == t], palette)
            x, y, w, h = p['rect']
            assert (w, h) == SIZE and x >= 0 and y >= 0
            assert all(x+w <= s.width and y+h <= s.height for s in sheets)
            back, front = [s.crop((x, y, x+w, y+h)) for s in sheets]
            b, f = back.getchannel(3), front.getchannel(3)
            overlaps = dict(front_body=count(C.multiply(f, body)), front_grip=count(C.multiply(f, grip)),
                            front_edit=count(C.multiply(f, changed)), back_edit=count(C.multiply(b, changed)))
            assert not any(overlaps.values()), (t, overlaps)
            before, after = [Image.alpha_composite(Image.alpha_composite(back, a), front) for a in (old, actor)]
            assert Image.composite(after, before, changed).tobytes() == after.tobytes()
            assert C.subtract(after.getchannel(3), before.getchannel(3)).tobytes() == changed.tobytes()
            baseline.seek(i)
            ref = baseline.convert('RGB')
            assert baseline.info['duration'] == hold and ref.crop((0, 0, w, h)).tobytes() == display(old).tobytes()
            assert ref.crop((w, 0, w*2, h)).tobytes() == display(before).tobytes(), t
            lit = bool(f.getbbox() or b.getbbox())
            assert lit == (235 <= t < 420), t
            pictures.append(display(after))
            if t in (317, 343, 369):
                keys[t] = before, after, changed
            data.append(dict(ms=t, hold=hold, stop=stop, lit=lit, edits=count(changed), **overlaps))
    assert cursor == 600 and sum(q['edits'] for q in data) == len(edits) == 323
    assert [count(v[2]) for v in keys.values()] == [49, 11, 44]
    return data, pictures, keys


def movies(data, frames):
    results = {}
    for name, speed, hit in [('real', 1, False), ('hit', 1, True), ('slow', 4, False)]:
        delays = [q['hold'] * speed + (q['stop'] if hit else 0) for q in data]
        for fmt in ('apng', 'gif'):
            path = OUT / (name + '.' + fmt)
            pics, times = frames, delays
            if fmt == 'gif':
                # Browser-friendly 20 ms minimum. Sample the centre of each window.
                ends = list(accumulate(delays))
                boundaries = list(range(0, ends[-1] - 19, 20)) + [ends[-1]] if speed == 1 else [0] + [round(t / 10)*10 for t in ends]
                pics, times = [], []
                for start, end in zip(boundaries, boundaries[1:]):
                    idx = next(i for i, t in enumerate(ends) if (start + end)/2 < t)
                    if pics and pics[-1] is frames[idx]:
                        times[-1] += end - start
                    else:
                        pics.append(frames[idx])
                        times.append(end - start)
                pics = [p.quantize(256, dither=Image.Dither.NONE).resize((512, 384), Image.Resampling.NEAREST) for p in pics]
            pics[0].save(path, format='PNG' if fmt == 'apng' else 'GIF', save_all=True,
                         append_images=pics[1:], duration=times, loop=0, optimize=False)
            with Image.open(path) as seq:
                assert seq.n_frames == len(times), path
                for i, (pic, delay) in enumerate(zip(pics, times, strict=True)):
                    seq.seek(i)
                    assert seq.convert('RGB').tobytes() == pic.convert('RGB').tobytes(), (path, i)
                    assert seq.info['duration'] == delay, (path, i)
                assert sum(times) == sum(delays)
            results[path.name] = dict(frames=len(pics), ms=sum(times), delays=times)
    return results


def contact(keys):
    board = Image.new('RGB', (1304, 1012), '#151f30')
    draw = ImageDraw.Draw(board)
    regular = ImageFont.truetype('msyh.ttc', 18)
    bold = ImageFont.truetype('msyhbd.ttc', 25)
    draw.text((26, 12), '破势    /    H9  ×  F1      修补前后', font=bold, fill='#f2f6fc')
    draw.text((884, 20), '同一组刀光   ·   局部 4×   ·   粉色仅标注补点', font=regular, fill='#b7c7db')
    for x, title in [(24, '修后全帧    1×'), (320, '修前'), (646, '修补位置'), (972, '修后')]:
        draw.text((x, 66), title, font=regular, fill='#a9c5d9')
    for i, (t, (before, after, changed)) in enumerate(keys.items()):
        y = 106 + 300 * i
        draw.text((24, y+4), f'{t} ms' + ('  ·  命中' if t == 343 else ''), fill='#ffc671' if t == 343 else '#85e1cd', font=bold)
        board.paste(display(after), (24, y+48))
        draw.text((24, y+250), f'透明缺口   {count(changed)} → 0 px', font=regular, fill='#d6e2f4')
        mark = before.copy()
        mark.paste('#fc4579', (0, 0, *SIZE), changed)
        for j, pic in enumerate([before, mark, after]):
            detail = display(pic, '#667f98').crop((104, 109, 180, 181))
            board.paste(detail.resize((304, 288), Image.Resampling.NEAREST), (320+326*j, y))
    board.save(OUT / 'compare.png')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O; review uses assertions.')
    checks, pictures, keyframes = inspect()
    contact(keyframes)
    previews = movies(checks, pictures)
    summary = dict(poses=len(checks), fixed_frames=sum(q['edits'] > 0 for q in checks),
                   repaired_pixels=sum(q['edits'] for q in checks), holes_after=0, five_piece_delta=0,
                   front_body=0, front_grip=0, old_f1_preview_delta=0, input_count=len(INPUTS),
                   lit_interval_ms=[235, 420], hit_ms=343, hitstop_ms=90)
    output = dict(summary=summary, frames=checks, decoded=previews, inputs_sha256=INPUTS)
    (OUT / 'checks.json').write_text(json.dumps(output, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(summary)
    print({name: (m['frames'], m['ms']) for name, m in previews.items()})
