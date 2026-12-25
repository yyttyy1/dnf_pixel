"""Re-read original RGBA sheets, compare the M4 clock, and publish only in this folder."""
import hashlib
import json
import math
import struct
import subprocess
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parent
ART = OUT.parent
REPO = OUT.parents[3]
M4 = REPO / '.agents/plans/m4'
TABLE = M4 / 'data-bridge/candidate/Assets/Data/CombatConfig.json'
OLD = ART / 'fx-four-recovery'
PACKS = ['F5-whirlwind', 'F6-parry', 'F7-skyfall', 'F8-edge-storm']
STEP = struct.unpack('f', struct.pack('f', 1000 / 120))[0]


def require(test, label):
    if not test:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_text('utf-8'))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', 'utf-8')
    require(load(path) == data, f'output readback: {path}')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def timing(a, table, runs, old):
    skill, = (s for s in table['skills'] if s['id'] == a['skillId'])
    require(skill['facing'] == 'input' and skill['interruptible'] and not skill['moveAllowed'], 'casting contract')
    anims = {x['id']: x for x in table['animations']}
    segments, events, freezes = [], [], []
    t = stopped = 0
    for s in skill['segments']:
        anim = anims[s['anim']]
        duration = len(anim['frames']) * anim['frameMs'] * s['durationScale']
        segments.append(dict(id=s['id'], atMs=t, duration=duration, carrier=s['carrier'], cancelWindow=s['cancelWindow']))
        for e in sorted(s['events'], key=lambda e: e['at']):
            if e['type'] != 'hitbox' or not e['active']:
                continue
            active = t + duration * e['at']
            wall = active + stopped
            events.append(dict(e, activeMs=active, wallMsIfAllHit=wall))
            freezes.append(dict(event=len(events), activeMs=active, hitstopMs=e['hitstopMs'],
                                freezeStartMs=wall, freezeEndMs=wall + e['hitstopMs'], allHitWallMs=wall))
            stopped += e['hitstopMs']
        t += duration
    require(segments == a['segments'] and events == a['events'], 'M4 segment / hitbox data')
    require(t == a['activeMs'] and t + stopped == a['allHitMs'], 'duration mismatch')
    expected = dict(skillId=skill['id'], name=skill['name'], frameSize=a['frameSize'], pivot=a['pivot'],
                    durationMs=t, facing=skill['facing'], moveAllowed=skill['moveAllowed'],
                    interruptible=skill['interruptible'], segments=segments, events=events, allHitMs=t+stopped, effectOnly=True)
    for k, v in expected.items():
        require(old[k] == v, 'old timing data: ' + k)
    corrections = []
    require(len(old['hitstopTimeline']) == len(freezes), 'old hitstop count')
    for previous, corrected in zip(old['hitstopTimeline'], freezes):
        if previous != corrected:
            require(previous == dict(corrected, freezeStartMs=corrected['activeMs'],
                                     freezeEndMs=corrected['activeMs'] + corrected['hitstopMs']), 'unexplained legacy difference')
            corrections.append(dict(before=previous, after=corrected))
    require([r['mask'] for r in runs] == list(range(1 << len(events))), 'collision masks')
    for run in runs:
        require(len(run['events']) == len(events), 'clock event count')
        pause = 0
        for i, (observed, e) in enumerate(zip(run['events'], events)):
            seg, = (s for s in segments if s['id'] == observed['segment'])
            require(abs(seg['atMs'] + observed['withinMs'] - e['activeMs']) < .0001, 'clock event position')
            require(all(observed[k] == e[k] for k in ('size', 'offset', 'damage', 'hitstopMs')), 'clock hitbox')
            require(observed['landed'] == bool(run['mask'] & (1 << i)), 'clock hit mask')
            require(observed['tick'] == math.ceil((e['activeMs'] + pause) / STEP), 'clock tick')
            if observed['landed']:
                pause += e['hitstopMs']
        require(run['stoppedMs'] == pause and run['endTick'] == math.ceil((t + pause) / STEP), 'clock end')
    expected.update(hitstopTimeline=freezes, clock='freezeStartMs/EndMs: elapsed wall ms if all hit; activeMs excludes all freezes',
                    allHitTicks=[e['tick'] for e in runs[-1]['events']], endTick=runs[-1]['endTick'],
                    placement=a['placement'], ppu=a['ppu'])
    return expected, corrections


def read_images(pack, a, previous):
    w, h = a['frameSize']
    meta = a['meta']
    grid = meta['pixelfx']
    cols = grid['columns']
    # Compare the two dimensions explicitly. Metadata is an object; PNG.size is a pair.
    size = (meta['size']['w'], meta['size']['h'])
    require(size == (cols*w, math.ceil(len(a['frames']) / cols)*h), 'sheet grid')
    require(grid['frames'] == len(a['frames']) and grid['frameSize'] == [w, h], 'frame count/size')
    x0, y0 = a['pivot']
    require(0 <= x0 < w and 0 <= y0 < h and grid['pivot'] == [x0, y0] and a['ppu'] == 32, 'anchor')
    require(a['placement']['unityPivot'] == [x0/w, 1-y0/h], 'Unity pivot')
    require(set(a['layers']) == {'back', 'front', 'hit'} and meta['image'] == 'atlas.png', 'layer paths')
    images, files = {}, {}
    for name, rel in {'atlas': meta['image'], **a['layers']}.items():
        path = pack / rel
        with Image.open(path) as im:
            require(im.size == size and im.mode == 'RGBA' and im.format == 'PNG', f'{name} dimensions / format')
            alpha = im.getchannel('A')
            # F8's back layer is entirely translucent, as archived. Check its exact peak too.
            expected_peak = 253 if (pack.name, name) == ('F8-edge-storm', 'back') else 255
            require(alpha.getextrema() == (0, expected_peak) and sum(alpha.histogram()[1:255]) > 0, name+' transparency')
            images[name] = im.copy()
            files[name] = dict(size=list(im.size), mode=im.mode, alphaExtrema=list(alpha.getextrema()), sha256=digest(path))
    require(files == previous['artFiles'], 'files changed since original readback')
    merged = Image.alpha_composite(images['back'], images['front'])
    require(merged.tobytes() == images['atlas'].tobytes(), 'atlas differs from back + front')
    frames = []
    t = last = 0
    counts = dict.fromkeys(images, 0)
    events = {e['activeMs']: i for i, e in enumerate(a['events'], 1)}
    require(len(events) == len(a['events']), 'overlapping hit events')
    for i, f in enumerate(a['frames']):
        x, y = i % cols * w, i // cols * h
        require(f['frame'] == dict(x=x, y=y, w=w, h=h), 'non-grid or overlapping rect')
        require(f['activeMs'] == t and f['duration'] > 0, 'non-contiguous timeline')
        segment, = (s for s in a['segments'] if s['atMs'] <= t < s['atMs'] + s['duration'])
        require(f['segment'] == segment['id'] and t + f['duration'] <= segment['atMs']+segment['duration'], 'segment cut')
        last = events.get(t, last)
        require(f['event'] == events.get(t) and f['hitSource'] == (last or None), 'event / hit source mismatch')
        crops = {n: v.crop((x, y, x+w, y+h)) for n, v in images.items()}
        visible = {n: v.getchannel('A').getbbox() is not None for n, v in crops.items()}
        for n in counts:
            counts[n] += int(visible[n])
        require(last or not visible['hit'], 'hit pixels before first event')
        if f['event']:
            require(all(visible.values()), 'event missing a visible layer')
        frames.append((crops['atlas'], Image.alpha_composite(crops['atlas'], crops['hit'])))
        t += f['duration']
    require(t == a['activeMs'] and not any(visible.values()), 'end time / clear last frame')
    require([f['activeMs'] for f in a['frames'] if f['event']] == list(events), 'missing event frame')
    for i in range(len(frames), size[0]*size[1]//w//h):
        x, y = i % cols*w, i // cols*h
        require(all(not im.crop((x, y, x+w, y+h)).getbbox() for im in images.values()), 'nonempty padding')
    return files, counts, frames


def preview(path, a, frames, landed):
    images = [pair[int(landed)] for pair in frames]
    durations = [f['duration'] + (a['events'][f['event']-1]['hitstopMs'] if landed and f['event'] else 0)
                 for f in a['frames']]
    # SOURCE replaces transparent pixels too. APNG preserves millisecond delays (including a 2 ms cut).
    images[0].save(path, format='PNG', save_all=True, append_images=images[1:], duration=durations,
                   loop=0, disposal=0, blend=0)
    t = 0
    with Image.open(path) as im:
        intervals = []
        for i in range(im.n_frames):
            im.seek(i)
            intervals.append((t, t+im.info['duration'], im.tobytes()))
            t += im.info['duration']
    require(t == a['allHitMs' if landed else 'activeMs'], 'APNG length')
    start = 0
    for image, duration in zip(images, durations):
        # PIL can merge adjacent identical empty frames. Check every overlapping interval.
        for left, right, pixels in intervals:
            if left < start+duration and right > start:
                require(image.tobytes() == pixels, f'{path.name} frame at {start}')
        start += duration
    return dict(durationMs=t, encodedFrames=len(intervals), sha256=digest(path))


def main():
    summary_path = OUT / 'readback-summary.json'
    save(summary_path, {'passed': False, 'status': 'incomplete: see review.py stderr'})
    check = subprocess.run(['node', 'tools/check.mjs', *['dnf/'+p[3:] for p in PACKS]],
                           cwd=OLD/'engine', check=True, capture_output=True, encoding='utf-8')
    print(check.stdout)
    require('4 effects: 4 pass, 0 fail' in check.stdout, 'pixelfx check failed')
    trace = subprocess.check_output(['pwsh', '-NoProfile', '-File', str(OUT/'trace.ps1')], encoding='utf-8')
    runs = json.loads(trace)
    save(OUT/'clock.json', runs)
    table = load(TABLE)
    legacy = load(OLD/'readback-summary.json')
    results = []
    for folder in PACKS:
        path = ART/folder
        a = load(path/'atlas.json')
        require(a['skillId'] == 'swordsman_'+folder[3:].replace('-', '_'), 'folder skill ID')
        before, = (p for p in legacy['packs'] if p['folder'] == folder)
        require(before == load(path/'readback.json'), 'original reports disagree')
        old = load(path/'timing-anchors.json')
        require(before['timing'] == old, 'original timing reports disagree')
        clocks = [r for r in runs if r['id'] == a['skillId']]
        anchors, fixes = timing(a, table, clocks, old)
        files, visible, frames = read_images(path, a, before)
        target = OUT/folder
        target.mkdir(exist_ok=True)
        save(target/'timing-anchors.json', anchors)
        previews = {n: preview(target/(n+'.png'), a, frames, flag) for n, flag in [('hit', True), ('miss', False)]}
        result = dict(folder=folder, skillId=a['skillId'], passed=True, configMatch=True, errors=[],
                      sourceAtlas='../'+folder+'/atlas.json', sourceAtlasSha256=digest(path/'atlas.json'),
                      frameCount=len(frames), durationSumMs=anchors['durationMs'], artFiles=files,
                      visibleFrames=visible, atlasRecompositionByteErrors=0, originalErrors=before['errors'],
                      timing=anchors, corrections=fixes, collisionMasks=len(clocks), previews=previews)
        save(target/'readback.json', result)
        results.append(result)
        print(folder, 'frames', len(frames), 'ticks', anchors['allHitTicks'], 'corrected intervals', len(fixes))
    inputs = [TABLE, REPO/'Assets/Scripts/Combat/SkillTimeline.cs', OLD/'readback-summary.json']
    save(summary_path, dict(passed=True, generatedBy='fx-four-review/review.py',
                            inputSha256={p.relative_to(REPO).as_posix():digest(p) for p in inputs},
                            pixelfx=check.stdout.strip(), packs=results))


if __name__ == '__main__':
    main()
