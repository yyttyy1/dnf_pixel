"""Read frozen H0/H4 releases, never execute their render/build scripts."""
import csv
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageSequence

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
HERO = HERE.parents[1] / 'swordsman/2026-12-25'


def table(path):
    with path.open(encoding='utf-8-sig', newline='') as src:
        return list(csv.DictReader(src))


def config(action):
    def read(name):
        return table(ROOT / 'Config' / (name + '.csv'))
    animations = {r['Id']: r for r in read('Animation')}
    skills = {r['Id'] for r in read('Skill')}
    parts = [r for r in read('SkillSegment') if r['SkillId'] == action]
    hits = [r for r in read('SkillEvent') if r['SkillId'] == action and int(r['Active'])]
    if action in animations:
        parts = [dict(Index=1, Id=action, Anim=action, DurationScale=1)]
    elif action not in skills or not parts:
        raise ValueError('Unknown action: ' + action)
    at, segments, events = 0, [], []
    for part in sorted(parts, key=lambda p: int(p['Index'])):
        anim = animations[part['Anim']]
        names = anim['Frames'].split('|')
        ms = float(anim['FrameMs']) * float(part['DurationScale'])
        length = ms * len(names)
        segments.append(dict(id=part['Id'], start=at, duration=length, frames=names,
                             frame_ms=ms, loop=bool(int(anim['Loop']))))
        for hit in hits:
            if int(hit['SegmentIndex']) == int(part['Index']):
                events.append(dict(type=hit['Type'], ms=at + length * float(hit['At']),
                                   hitstop_ms=int(hit['HitstopMs'])))
        at += length
    return dict(segments=segments, duration=at, events=events, loop=len(segments) == 1 and segments[0]['loop'])


def anchors(screen, feet):
    return dict(contacts={key: screen[key] for key in feet},
                hands={key: screen['hand.' + key] for key in 'RL'},
                grips={'R': screen['Grip_Main'], 'L': screen['Grip_Off']})


def walk():
    base = HERO / 'walk-v3'
    data = json.loads((base / 'samples.json').read_bytes())
    samples = {s['t_ms']: s for s in data['samples'] if s['clip'] == 'walk'}
    frames = []
    for row in table(base / 'frames.csv'):
        t = int(row['source_ms'])
        record = samples[t]
        contacts = row['contacts'].split('|')
        if set(contacts) != set(record['contacts_world_px']):
            raise ValueError(f'{t} ms: contact list mismatches walk-v3/samples.json')
        frames.append(dict(pose_id=row['pose_id'], file='frames/' + row['pose_id'] + '.png',
                           segment='walk', event=row['event'], source_ms=t, hold_ms=int(row['hold_ms']),
                           root_offset=[float(row['root_offset']), 0],
                           preview_x=float(row['travel_preview_only_px']),
                           **anchors(record['evaluated_px'], contacts)))
    period = data['period_ms']
    with Image.open(base / 'render/walk-000.png') as first, Image.open(base / f'render/walk-{period}.png') as last:
        closed = first.size == last.size and first.convert('RGBA').tobytes() == last.convert('RGBA').tobytes()
    return base, dict(action='walk', canvas=data['canvas'], ground_y=data['pixel_origin'][1], frames=frames,
                      stride_px=data['stride_px'], period_ms=period, closed=closed,
                      source='walk-v3/frames.csv + samples.json', license='Project original / H4 study')


def attack():
    base = HERO / 'horizontal-draw-v2/action'
    rig = json.loads((base / 'rig-check.json').read_bytes())
    readback = json.loads((HERO / 'draw-review-v3/readback/samples.json').read_bytes())
    sha = hashlib.sha256((base / 'horizontal-draw.blend').read_bytes()).hexdigest()
    if sha != '188bedcc53aee32d6b859d9cfc090788baca9a25b95fa891b56c8fb4e906987e':
        raise ValueError('v03 baseline changed: review inputs before updating this adapter')
    if readback['inputs']['action/horizontal-draw.blend'] != sha:
        raise ValueError('H3 screen coordinates are from a different motion')
    # Frozen H0 preview.py selection; terminal 520 is a pose check, never a timed frame.
    times = [0, 32, 56, 80, 104, 128, 145, 160, 176, 190, 200, 210, 220, 235, 249,
             260, 270, 285, 300, 315, 328, 340, 368, 373, 392, 420, 448, 472, 490, 520]
    frames = []
    for t, end in zip(times, times[1:]):
        entry = rig['samples'][str(t)]
        marker = readback['markers'].get(str(t), '').partition('|')[2].strip()
        feet = ['ball.R']
        if entry['sole_min_z']['L'] < .001:
            feet += ['heel.L', 'ball.L']
        frames.append(dict(pose_id=f'H0_{t:03}', file=f'frames/main/{t:03}.png',
                           segment='windup' if t < 200 else 'strike' if t < 340 else 'recovery',
                           source_ms=t, hold_ms=end - t, event=marker, root_offset=[0, 0],
                           **anchors(readback['samples'][str(t)]['game'], feet)))
    with Image.open(base / 'attack.apng') as preview:
        holds = [f.info['duration'] for f in ImageSequence.Iterator(preview)]
    with Image.open(base / frames[-1]['file']) as a, Image.open(base / 'frames/main/520.png') as b:
        settled = a.size == b.size and a.convert('RGBA').tobytes() == b.convert('RGBA').tobytes()
    return base, dict(action='swordsman_basic_attack', canvas=[256, 192], ground_y=179.5, scale=3,
                      frames=frames, source='H0 188bedc / rig-check.json + preview.py; H3 readback/samples.json',
                      license='Project original / H0 study', original_preview_holds_ms=holds,
                      original_tail_ms=800, settled=settled)
