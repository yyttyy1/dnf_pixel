"""Use real mouse messages on the private QA player; game movement alone is scripted."""
import argparse
import inspect
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

from PIL import Image, ImageChops

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SOLO = HERE.parents[1]
sys.path[:0] = [str(SOLO), str(SOLO/'WalkQA')]
import native
from native import w, check, digest, TMP
from PolishLookQA import fast

ROOT = TMP/'polish-qa06'
OUT = ROOT/'pointer'
fast.ROOT = ROOT


def actions():
    # Do not activate the window or move the desktop pointer. The old gate hot
    # zone must no longer open a route page, either on spawn or after cancelling.
    steps = [(0,'move',(960,122)), (.2,'shot','street')]

    def click(x, y, page):
        steps.extend([(.10,'move',(x,y)), (.16,'press',(x,y)), (.16,'lift',(x,y)),
                      (.10,'move',(960,122)), (.35,'shot',page)])

    def enter(page):
        steps.extend([(.08,'walk','DOWN'), (0,'wait','inside'), (.42,'shot',page)])

    click(1165,45,'book')
    click(182,427,'character')
    click(182,324,'bag')
    click(182,485,'shop')
    click(182,543,'mail')
    click(1110,95,'back')
    click(640,660,'no-shortcut')
    enter('gate')
    click(948,274,'locked-room')
    click(1060,102,'cancel')
    click(640,660,'still-closed')
    steps.extend([(.14,'walk','UP'), (0,'wait','outside'), (.32,'shot','left')])
    enter('again')
    click(958,520,'trail')
    steps.append((.25,'end',None))
    return steps


def log_rows(path):
    log = path.read_text(encoding='utf-8-sig',errors='replace')
    return re.findall(r' QA_MENU ([^\r\n]+)\r?\n', log)


def point(menu):
    coord = re.search(r' x=([-0-9.,]+) y=([-0-9.,]+)', menu)
    check(coord, ('missing coordinates',menu))
    return tuple(float(v.replace(',','.')) for v in coord.groups())


def move(run, value):
    # Readers never see a partial command. A brief sharing violation can occur
    # if Unity has the old command open at the moment of replacement.
    path = run/'User/move.txt'
    staging = run/'User/move.tmp'
    staging.write_text(value,encoding='ascii')
    for attempt in range(50):
        try:
            os.replace(staging,path)
            return
        except PermissionError:
            if attempt == 49:
                raise
            time.sleep(.003)


def play(case, run, info):
    (run/'Local').mkdir()
    (run/'User').mkdir()
    move(run,'NONE')
    os.environ.update(P4_SOLO_TEST='mouse',P4_SOLO_DIR=str(run/'User/CampaignProfile'),
                      LOCALAPPDATA=str(run/'Local'))
    log = run/'native.log'
    sequence = actions()
    sent, menus, photos = [], {}, {}
    process = start = due = None

    def probe(proc, child, ui):
        nonlocal process, start, due
        now = time.perf_counter()
        if start is None:
            if not log.is_file() or not log_rows(log):
                return False
            ui.PostMessageW.argtypes = [w.HWND,w.UINT,w.WPARAM,w.LPARAM]
            process = proc
            info.update(pid=proc.pid,hwnd=child)
            start = due = now+1.2
        check(proc == process and child == info['hwnd'],'window changed')
        if len(sent)==len(sequence):
            check(now-due<30,'window failed to exit')
            return False
        delay, action, arg = sequence[len(sent)]
        if now<due+delay:
            return False
        if action=='wait':
            menu = log_rows(log)[-1]
            check(now-due<105,('walk timeout',arg,menu))
            if arg=='inside' and 'site=gate ' not in menu:
                return False
            if arg=='outside' and point(menu)[1]>710:
                return False
            move(run,'NONE')
        elif action=='walk':
            move(run,arg)
        elif action=='shot':
            menu = log_rows(log)[-1]
            image = native.screenshot(child,True)
            check(image.size==(1280,720) and image.getcolors(64) is None,'blank render')
            path = run/(arg+'.png')
            image.save(path,compress_level=2)
            photos[arg] = digest(path)
            menus[arg] = menu
            print(arg,menu,flush=True)
        elif action=='end':
            check(ui.PostMessageW(child,0x10,0,0),'close player')
        else:
            x,y = arg
            msg = {'move':0x200,'press':0x201,'lift':0x202}[action]
            check(ui.PostMessageW(child,msg,int(action=='press'),x+(y<<16)),arg)
        sent.append((round(now-start,4),action,arg))
        due = time.perf_counter()
        return False

    # This pass also walks to the southern gate twice. Retain the historical
    # PID/handle checks, but allow a slower D3D startup plus both approaches.
    runner = native.replace(inspect.getsource(native.play), "'time.monotonic()+60'", "'time.monotonic()+360'")
    namespace = dict(vars(native))
    exec(runner, namespace)
    namespace['play'](run,case,info,probe,.012)
    info.update(sent=sent,menus=menus,photos=photos,exit=process.returncode)
    (run/'record.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    check(process.returncode==0 and len(sent)==len(sequence),'incomplete sequence')
    check((run/'User/CampaignProfile').is_dir() and not (run/'Local/DnfPixel').exists(),'profile isolation')
    for page, expected in [('book','Guide'),('character','HubCharacter'),('bag','HubItems'),
                           ('shop','HubShop'),('mail','HubMail')]:
        check(menus[page].startswith(expected+' '),(page,menus[page]))
    for key in ['street','back','no-shortcut','cancel','still-closed','left']:
        check(menus[key].startswith('Closed site= ') and 'trail=False' in menus[key],(key,menus[key]))
    check(point(menus['street'])==point(menus['no-shortcut'])==(720,716),'incorrect spawn')
    check(point(menus['gate'])==point(menus['cancel'])==point(menus['still-closed']),'moved on cancel')
    check(point(menus['left'])[1]<=710,'did not walk out')
    for key in ['gate','locked-room','again']:
        x,y = point(menus[key])
        check('site=gate ' in menus[key] and 'trail=False' in menus[key] and
              ((x-720)/46)**2+((y-764)/18)**2 <= 1.0001,menus[key])
    check('trail=True' in menus['trail'] and 'site=gate ' not in menus['trail'],menus['trail'])
    rows = log_rows(log)
    opened = ['site=gate ' in row for row in rows]
    check(sum(v and not prev for v,prev in zip(opened,[False]+opened))==2,'expected exactly two entries')
    for a,b in [('street','book'),('gate','cancel'),('still-closed','again'),('again','trail')]:
        with Image.open(run/(a+'.png')) as left, Image.open(run/(b+'.png')) as right:
            changed = sum(ImageChops.difference(left,right).convert('L').histogram()[12:])
            check(changed>45000,(a,b,changed))
    evidence = run/'evidence.sha256'
    evidence.write_text(''.join(f'{digest(p)}  {p.name}\n' for p in sorted(run.iterdir()) if p.is_file()),encoding='utf8')
    print('PASS',info['source'],len(photos),'frames',digest(evidence),flush=True)


def main(trial, raw):
    check(trial.resolve(strict=True)==trial and trial.parent==ROOT and OUT.resolve()==OUT,trial)
    meta = json.loads((trial/'inputs.json').read_bytes())
    check(meta['source'] in ('run-polish04','run-polish06'),meta['source'])
    case = TMP/'polish-build'/meta['source']
    check(case==TMP/meta['case'] and case.resolve(strict=True)==case,case)
    check(raw==meta['raw']==digest(case/'raw.sha256')==json.loads((case/'validated.json').read_bytes())['raw.sha256'],'package mismatch')
    check(not (case/'Project/Temp/UnityLockfile').exists(),'project busy')
    OUT.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=OUT,prefix=('rehearse-' if meta['source']=='run-polish04' else 'mouse-')))
    print(run,flush=True)
    dll = run/'DnfPixel.Campaign.dll'
    shutil.copyfile(trial/dll.name,dll)
    check(digest(dll)==meta['driver'],'probe mismatch')
    info = dict(trial=trial.name,source=meta['source'],driver=meta['driver'],script=digest(Path(__file__)))
    fast.from_trial(trial,run,info)
    check(info['raw']==raw and info['qaIdentity']!=meta['qaIdentity'],'wrong QA identity')
    info.update(origin=info['package'],native=info['copy'])
    play(case,run,info)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial',type=Path)
    parser.add_argument('raw')
    args = parser.parse_args()
    main(args.trial.absolute(),args.raw)
