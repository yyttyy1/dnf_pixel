"""Capture three town HUDs on a pinned Windows player; do not launch a source build."""
from pathlib import Path
import argparse
import json
import os
import re
import sys
import time

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / 'WalkQA'))
import native
from native import TMP, check, digest, w

native.OUT = TMP/'p4-towncapture'
BUILD = TMP/'p4-townbuild'
BASE = TMP/'p4-walkqa/review-lkovzxcr/south-gate.png'
BASE_SHA = 'ea2804c9fdbb0f53564666dda73cfe5e1ef36cc0b5c8b0a87bd7d7dbe8e3868a'
PARK = (956, 210)
HOVER_A = ('style', 'run', 'map', 'task', 'book', 'settings')
MOVES = {'left': (0x25, 0x4b, 1), 'up': (0x26, 0x48, 1), 'esc': (0x1b, 0x01, 0), 'z': (0x5a, 0x2c, 0)}
HUD = {
    'A': dict(style=(901,45), run=(967,45), map=(1033,45), task=(1099,45), book=(1165,45), settings=(1231,45), site=(640,660)),
    'B': dict(style=(1224,522), run=(1224,202), map=(1224,282), task=(1224,362), book=(1224,442), settings=(1224,602), site=(640,508)),
    'C': dict(style=(453,658), run=(529,658), map=(605,658), task=(681,658), book=(757,658), settings=(833,658), site=(1078,658)),
}
PICK = {'A': (495,586), 'B': (692,586), 'C': (889,586)}
RETURN, NIGHT, APPLY = (1154,42), (965,42), (1127,673)


def plan(v2=False):
    """Delays are relative to completion, so frame readback cannot eat button dwell."""
    steps = []
    add = lambda *event: steps.append(event)

    def click(xy, name=None):
        add(.055, 'move', xy)
        if name:
            add(.32, 'frame', name)
        add(.085, 'press', xy)
        add(.095, 'lift', xy)
        add(.075, 'move', PARK)
        add(.21, 'settle', None)

    def key(name):
        add(.05, 'down', name)
        add(.105, 'up', name)
        add(.215, 'settle', None)

    def shot(name, wait=.12):
        add(wait, 'frame', name)

    def select(current, target, scene):
        click(HUD[current]['style'])
        shot(scene + '-' + current + '-style')
        click(PICK[target])
        if scene == 'day':
            shot(scene + '-' + target + '-picked')
        click(RETURN)
        shot(scene + '-' + target, .32)

    # All six comparisons are made before movement or any quest/menu changes.
    add(0, 'move', PARK)
    shot('day-A', .25)
    select('A', 'B', 'day')
    select('B', 'C', 'day')
    click(HUD['C']['style'])
    shot('day-C-style')
    click(NIGHT)
    shot('night-preview')
    click(APPLY)
    shot('night-C', .35)
    select('C', 'B', 'night')
    select('B', 'A', 'night')

    if v2:
        for action in HOVER_A:
            add(.055, 'move', HUD['A'][action])
            shot('A-hover-'+action, .23)
        add(.055, 'move', PARK)
        shot('A-hover-clear', .32)

    for i, theme in enumerate('ABC'):
        if i:
            click(HUD['ABC'[i-1]]['style'])
            click(PICK[theme])
            key('esc')
        for name in ('map', 'task', 'book', 'settings', 'site'):
            click(HUD[theme][name], theme+'-hover' if name=='map' else None)
            shot(theme+'-'+name)
            key('esc')
            shot(theme+'-back-'+name, .065)
        click(HUD[theme]['run'])
        shot(theme+'-run')
        click(HUD[theme]['run'])

    key('z')
    shot('keyboard-site')
    key('esc')
    add(.2, 'down', 'left')
    shot('walk-left', .25)
    add(.14, 'up', 'left')
    shot('halt', .45)
    add(.05, 'down', 'up')
    shot('walk-up', .8)
    add(.24, 'up', 'up')
    shot('street', .4)
    add(.2, 'end', None)
    return steps


def capture(case, raw):
    check(case.parent == BUILD and case.resolve(strict=True) == case and re.fullmatch('run-town[0-9a-z-]+', case.name), case)
    check(digest(case/'raw.sha256') == raw and digest(BASE)==BASE_SHA, 'unconfirmed raw list or baseline')
    run, info = native.private(case, 'town')
    check(info['raw'] == raw, 'raw list changed')
    profile = Path(os.environ['USERPROFILE'])/'AppData/LocalLow/DuskBell'/info['identity']/'CampaignProfile'
    check(profile.resolve()==profile and not profile.parent.exists(), 'new QA identity required')
    log = run/'native.log'
    start = due = player = None
    info['capture_script'] = digest(Path(__file__))
    schedule, sent, times, shots = plan(case.name!='run-town01'), [], [], {}

    def probe(proc, child, ui):
        nonlocal start, due, player
        now = time.perf_counter()
        if start is None:
            if not log.exists() or 'M4 campaign ready:' not in log.read_text(encoding='utf8',errors='replace'):
                return False
            player = proc
            ui.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
            info.update(hwnd=child, pid=proc.pid)
            start = due = now+1.65
        check(proc == player and child == info['hwnd'], 'window changed')
        if len(sent) == len(schedule):
            check(now-due < 4.0, 'player did not close')
            return False
        delay, event, arg = schedule[len(sent)]
        if now < due+delay:
            return False
        t = round(now-start, 6)
        sent.append((t,event,arg))

        def post(msg, wp, lp):
            check(ui.PostMessageW(child,msg,wp,lp), (child,msg,wp,lp))

        if event in ('move','press','lift'):
            x,y = arg
            post({'move':0x200, 'press':0x201, 'lift':0x202}[event], int(event=='press'), x+(y<<16))
        elif event in ('up','down'):
            vk, scan, extended = MOVES[arg]
            post(0x101 if event=='up' else 0x100, vk,
                 1 | scan<<16 | extended<<24 | (0xc0000000 if event=='up' else 0))
        elif event=='frame':
            frame = native.screenshot(child, True)
            if arg in ('day-A','day-B','day-C','night-A','night-B','night-C'):
                # Let the normal brief blink finish in the sample used for comparison.
                # This is a whole PrintWindow frame; no crop is composited into it.
                until = time.perf_counter()+.35
                while sum(1 for y in range(386,391) for x in range(638,655)
                          if (p:=frame.getpixel((x,y)))[2]-p[0]>75 and p[2]-p[1]>25)<18 and time.perf_counter()<until:
                    time.sleep(.025)
                    frame = native.screenshot(child, True)
            times.append((t,round(time.perf_counter()-start,6)))
            check(arg not in shots and frame.getcolors(64) is None, ('duplicated name or blank image',arg))
            image = run/(arg+'.png')
            frame.save(image, compress_level=2)
            shots[arg] = digest(image)
            print(t, image.name, flush=True)
        elif event=='end':
            post(0x10,0,0)
        else:
            check(event == 'settle', event)
        due = time.perf_counter()
        return False

    native.play(run, case, info, probe, .005)
    check(player is not None and player.poll()==0 and len(sent)==len(schedule), 'incomplete player run')
    check(digest(case/'raw.sha256') == raw and digest(BASE)==BASE_SHA, 'raw list or baseline changed')
    info.update(times=times, sent=sent, schedule=schedule, frames=shots, exit=player.returncode)
    (run/'record.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    verify(run, profile, info)


def verify(run, profile, info):
    text = (run/'native.log').read_text(encoding='utf8',errors='replace')
    check('H11, gate' in text and 'Lv.1' in text and 'Input System module state changed to: Shutdown.' in text, 'startup/shutdown')
    alerts = [s for s in text.splitlines() if re.search(r'error|exception|fail(?:ed|ure)|fatal|assertion|missing|could not|warning|not found|shader is unsupported|未载入',s,re.I)]
    check(not [s for s in alerts if not s.startswith('FMOD failed to initialize any audio devices')],alerts)
    check(profile.resolve()==profile and profile.exists(), 'isolated synthetic profile')
    style = profile/'town-style-v1.txt'
    check(style.resolve()==style and style.is_file() and style.read_bytes()==b'lantern', 'night style not saved')
    check(all(digest(run/(name+'.png'))==sha for name,sha in info['frames'].items()),'damaged frame')

    def delta(a,b,box=None):
        def load(name):
            with Image.open(BASE if name=='old' else run/(name+'.png')) as image:
                check(image.size==(1280,720), name)
                return image.convert('RGB').crop(box)
        return sum(ImageChops.difference(load(a),load(b)).convert('L').histogram()[12:])

    changes = {}
    def changed(a,b,minimum=10000,maximum=921600,box=None):
        value = delta(a,b,box)
        changes[a+'→'+b] = value
        check(minimum<=value<=maximum,(a,b,value))

    for theme in 'ABC':
        day, night = 'day-'+theme, 'night-'+theme
        changed('old',day)
        changed(day,night,55000)
        for page in ('map','task','book','site','settings'):
            changed(night,theme+'-'+page,50000)
            changed(night,theme+'-back-'+page,0,55000)
        changed(night,theme+'-run',24,55000)
        for other in 'ABC':
            if theme < other:
                changed(day,'day-'+other)
                changed(night,'night-'+other)
    changed('night-C','keyboard-site',50000)
    changed('night-C','walk-left',85000)
    if 'A-hover-clear' in info['frames']:
        for action in HOVER_A:
            changed('A-hover-clear','A-hover-'+action,1250,box=(700,16,1280,165))
    # South of the scrolling threshold the background remains stationary. Track the
    # top of the white hair against the gate, not the number of repainted tiles.
    def head(name):
        with Image.open(run/(name+'.png')) as frame:
            for y in range(265,440):
                if sum(1 for x in range(603,672) if (p:=frame.getpixel((x,y)))[0]>=207 and p[1]>=207 and p[2]>224)>=3:
                    return y
        raise ValueError('no white hair: '+name)
    position = {name:head(name) for name in ('halt','walk-up','street')}
    check(position['halt']-position['walk-up']>=8 and position['halt']-position['street']>=12,position)
    changed('halt','walk-up',2200,box=(588,309,676,465))
    report = dict(baseline=digest(BASE), changes=changes, style='lantern', identity=info['identity'],
                  raw=info['raw'], audio=alerts, head_y=position, validator=digest(Path(__file__)), source=info['source'])
    (run/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    evidence = sorted(p for p in run.iterdir() if p.is_file())
    (run/'evidence.sha256').write_text(''.join(f'{digest(p)}  {p.name}\n' for p in evidence),encoding='utf8')
    print('Pinned binary, log, input and image checks passed',run,digest(run/'evidence.sha256'))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('case', type=Path)
    cli.add_argument('raw_sha256', help='Hash pinned by the builder')
    args = cli.parse_args()
    capture(args.case.absolute(), args.raw_sha256)
