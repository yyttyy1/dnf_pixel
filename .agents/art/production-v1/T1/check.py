"""Offline motion delivery check. All derived files stay below T1/reports/."""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

from PIL import Image

import review
from sources import HERE, attack, config, walk


def load(key):
    if key == 'attack-v03':
        return attack()
    if key == 'walk-v3':
        return walk()
    path = HERE / 'samples' / key / 'manifest.json' if key in ('good', 'bad') else Path(key).resolve()
    return path.parent, json.loads(path.read_bytes())


def check_timing(frames, rule, error):
    blocks, marks, elapsed = defaultdict(int), [], 0
    seen = set()
    for i, frame in enumerate(frames):
        pose, ms, hold = frame['pose_id'], frame['source_ms'], frame['hold_ms']
        if pose in seen or ms != elapsed:
            error('ORDER', f'{pose}: source={ms}, play={elapsed} ms')
        seen.add(pose)
        if type(hold) is not int or hold <= 0:
            raise ValueError(f'{pose}: hold_ms must be a positive integer')
        if frame['event'] in ('hit', 'hitbox'):
            marks.append(elapsed)
        blocks[frame['segment']] += hold
        seg = next((s for s in rule['segments'] if s['start'] <= elapsed < s['start'] + s['duration']), None)
        if not seg or frame['segment'] != seg['id'] or elapsed + hold > seg['start'] + seg['duration']:
            error('SEGMENT_WINDOW', f'{pose}: {frame["segment"]} [{elapsed},{elapsed+hold})')
        if rule['loop']:
            seq = rule['segments'][0]
            if i >= len(seq['frames']) or pose != seq['frames'][i] or Path(frame['file']).stem != pose:
                error('FRAME_NAME', f'#{i}: {pose} / {frame["file"]}')
            if hold != seq['frame_ms']:
                error('FRAME_HOLD', f'{pose}: {hold} vs {seq["frame_ms"]} ms')
        elapsed += hold
    for segment in rule['segments']:
        name = segment['id']
        if blocks[name] != segment['duration']:
            error('SEGMENT_DURATION', f'{name}: {blocks[name]} vs {segment["duration"]} ms')
    wanted = [e['ms'] for e in rule['events'] if e['type'] == 'hitbox']
    if marks != wanted:
        error('HIT', f'{marks} vs {wanted} ms')
    return dict(segments_ms=dict(blocks), total_ms=elapsed, hit_ms=marks)


def check_image(path, canvas, scale, error):
    try:
        with Image.open(path) as src:
            if src.format != 'PNG' or src.n_frames != 1 or src.size != tuple(n*scale for n in canvas):
                error('CANVAS', f'{path.name}: {src.format} {src.size} x {src.n_frames}')
                return None
            image = src.convert('RGBA')
    except OSError as problem:
        error('IMAGE', str(problem))
        return None
    alpha = image.getchannel('A')
    box = alpha.getbbox()
    if not box or alpha.getextrema()[0] > 0:
        error('ALPHA', f'{path.name}: empty or no transparent pixels')
    elif min(box[0], box[1], image.width-box[2], image.height-box[3]) < scale:
        error('EDGE', f'{path.name}: less than 1 transparent px, raw bbox={box}')
    if scale != 1:
        image = image.resize(tuple(canvas), Image.Resampling.BOX)
    return image


def check_anchors(data, images, loop, error):
    locked = {}
    peaks = dict(grip_px=0, ground_y_px=0, planted_drift_px=0)
    feet = []
    for frame, image in zip(data['frames'], images):
        pose = frame['pose_id']
        alpha = image.getchannel('A') if image else None
        for group in ('contacts', 'hands', 'grips'):
            if not frame[group] or group != 'contacts' and set(frame[group]) != {'L', 'R'}:
                error('ANCHOR', f'{pose}: incomplete {group}')
            for name, (x, y) in frame[group].items():
                if not (0 <= x < data['canvas'][0] and 0 <= y < data['canvas'][1]):
                    raise ValueError(f'{pose}: anchor outside canvas')
                # Test occupancy only. A nearby visible pixel does not identify the limb.
                if alpha and not alpha.crop((int(x)-1, int(y)-1, int(x)+2, int(y)+2)).getbbox():
                    error('ANCHOR_ALPHA', f'{pose}: {group}.{name} over empty space')
        for hand in set(frame['hands']) & set(frame['grips']):
            delta = math.dist(frame['hands'][hand], frame['grips'][hand])
            peaks['grip_px'] = max(peaks['grip_px'], delta)
            if delta > 1:
                error('GRIP', f'{pose}.{hand}: {delta:.3f} px')
        dx, dy = frame['root_offset']
        feet.append({})
        for foot, (x, y) in frame['contacts'].items():
            delta = abs(y + dy - data['ground_y'])
            peaks['ground_y_px'] = max(peaks['ground_y_px'], delta)
            if delta > 1:
                error('GROUND', f'{pose}.{foot}: {delta:.3f} px')
            feet[-1][foot] = (x + dx + frame.get('preview_x', 0), y + dy)
    if loop:
        feet.append({k: (x + data.get('stride_px', 0), y) for k, (x, y) in feet[0].items()})
    for i, row in enumerate(feet):
        locked = {k: locked.get(k, v) for k, v in row.items()}
        for key, point in row.items():
            delta = math.dist(point, locked[key])
            peaks['planted_drift_px'] = max(peaks['planted_drift_px'], delta)
            if delta > 1:
                error('SLIP', f'#{i}.{key}: {delta:.3f} px')
    return {key: round(value, 6) for key, value in peaks.items()}


def inspect(key):
    base, data = load(key)
    rule = config(data['action'])
    frames, issues = data['frames'], []
    if not frames:
        raise ValueError('No poses')
    out = HERE / 'reports' / (key if key in CASES else 'custom')
    out.mkdir(exist_ok=True, parents=True)

    def error(code, detail):
        issues.append(dict(level='error', code=code, detail=detail))

    measured = check_timing(frames, rule, error)
    images = [check_image(base / f['file'], data['canvas'], data.get('scale', 1), error) for f in frames]
    measured.update(check_anchors(data, images, rule['loop'], error))
    if rule['loop'] and all(images):
        if images[0].tobytes() == images[-1].tobytes() or data.get('closed') is False:
            error('LOOP', 'Duplicate last frame or failed terminal closure')
    if 'original_preview_holds_ms' in data:
        if not review.compare_h0(data) or not data['settled']:
            error('H0_CLOCK', 'Source APNG timing or terminal hold mismatch')
        measured['excluded_tail_ms'] = data['original_tail_ms']
    if 'stride_px' in data:
        slide = abs(data['stride_px']) / data['period_ms'] * max(f['hold_ms'] for f in frames)
        measured['static_hold_travel_px'] = round(slide, 4)
        if slide > 1:
            issues.append(dict(level='warning', code='HELD_SLIDE', detail=f'Continuous preview root + held still: up to {slide:g} px'))
    if all(images):
        for factor, name in [(1, 'native'), (4, 'slow')]:
            measured[name + '_ms'] = review.export_movie(out / (name+'.apng'), frames, images, factor, rule['loop'])
        review.onion(out / 'onion.png', frames, images, rule['loop'])
    result = dict(source=data['source'], action=data['action'], count=len(frames), config=rule, measured=measured,
                  issues=issues, status='fail' if any(i['level']=='error' for i in issues) else 'warn' if issues else 'pass',
                  manual_review=['剪影、手指贴柄及遮挡', '过渡与手感、实机位移、规则顿帧', '五件清稿与换装'])
    (out / 'report.json').write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(f'{out.name}: {result["status"]} | {len(frames)} poses | {measured["total_ms"]} ms |', ', '.join(i['code'] for i in issues))
    return result


CASES = ['good', 'bad', 'walk-v3', 'attack-v03']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', nargs='?', default='verify', help='good | bad | walk-v3 | attack-v03 | verify | path/to/manifest.json')
    key = parser.parse_args().input
    if key != 'verify':
        return int(inspect(key)['status'] == 'fail')
    good, bad, walking, attack_report = map(inspect, CASES)
    expected = {'EDGE', 'ORDER', 'FRAME_NAME', 'GROUND', 'SLIP', 'GRIP', 'FRAME_HOLD', 'SEGMENT_DURATION'}
    if not expected.issubset({i['code'] for i in bad['issues']}):
        raise ValueError('Fixture defects escaped')
    if [r['status'] for r in (good, bad, walking, attack_report)] != ['pass', 'fail', 'warn', 'pass']:
        raise ValueError('Unexpected result, see reports/')
    # A wrong split can retain the correct total and still move the impact by one ms.
    rows = attack()[1]['frames']
    rows[0]['hold_ms'] += 1
    rows[-1]['hold_ms'] -= 1
    defects = set()
    check_timing(rows, attack_report['config'], lambda code, detail: defects.add(code))
    if not {'HIT', 'SEGMENT_DURATION', 'SEGMENT_WINDOW'} <= defects:
        raise ValueError('Missed shifted segment boundary or hit')
    print('same-total counterexample: 520 ms, shifted segments and 250 ms hit rejected')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, IndexError, TypeError) as problem:
        raise SystemExit(f'Cannot verify: {problem}') from problem
