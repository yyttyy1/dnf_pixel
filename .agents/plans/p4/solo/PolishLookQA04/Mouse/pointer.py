"""Click the genuine IMGUI surfaces of one PID-checked, private Win64 QA player."""
from pathlib import Path
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time

from PIL import Image, ImageChops

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/'WalkQA'))
import native
import replay as qa
from native import check, digest, snapshot, fingerprint, w

QA_ROOT = qa.TMP/'polish-lookqa04'
OUT = QA_ROOT/'mouse'
SEED = qa.TMP/'polish-qa/rewards-gbvpu280/profile-extend'
SEED_SHA = '3bb66f080a75fbaacbd2a48d8a86dbd960b85a5c7a9cd5567fcc2d781c030157'


def plan():
    actions = [(0, 'move', (989, 129)), (.2, 'shot', 'street')]
    def click(x, y, name):
        # The commit writes and flushes a backup synchronously; let the player
        # finish one more repaint before taking these three window captures.
        settle = 1.65 if name in ('free','opened','equipped') else .38
        actions.extend([(.07, 'move', (x,y)), (.12, 'press', (x,y)), (.12, 'lift', (x,y)),
                        (.10, 'move', (989,129)), (settle, 'shot', name)])
    click(1165,45,'book')
    click(182,427,'character')
    click(182,485,'shop')
    click(675,231,'digits')
    click(594,310,'preview')
    click(930,165,'free')
    click(772,419,'locked')
    click(930,165,'blocked')
    click(1044,487,'review')
    click(560,536,'cancel')
    click(1044,487,'review2')
    click(930,536,'opened')
    click(930,165,'equipped')
    click(182,215,'character2')
    click(1128,185,'shortcut')
    click(1110,95,'town')
    actions.append((.2,'end',None))
    return actions


def run_clicks(run, case, info):
    (run/'Local').mkdir()
    profile = run/'User/CampaignProfile'
    os.environ.update(P4_SOLO_TEST='mouse', P4_SOLO_DIR=str(profile), LOCALAPPDATA=str(run/'Local'))
    log = run/'native.log'
    actions = plan()
    sent, photos, menus, disk = [], {}, {}, {}
    start = due = process = None

    def probe(proc, child, ui):
        nonlocal start, due, process
        now = time.perf_counter()
        if start is None:
            if not log.is_file() or 'M4 campaign ready:' not in log.read_text(encoding='utf8',errors='replace'):
                return False
            ui.PostMessageW.argtypes = [w.HWND,w.UINT,w.WPARAM,w.LPARAM]
            start = due = now+1.5
            process = proc
            info.update(pid=proc.pid, hwnd=child)
        check(process==proc and info['hwnd']==child,'window changed')
        if len(sent)==len(actions):
            check(now-due<6,'player did not close')
            return False
        wait, event, arg = actions[len(sent)]
        if now<due+wait: return False
        sent.append((round(now-start,4),event,arg))
        if event=='shot':
            frame = native.screenshot(child,True)
            check(frame.size==(1280,720) and frame.getcolors(64) is None, 'blank')
            path = run/(arg+'.png')
            frame.save(path,compress_level=2)
            photos[arg]=digest(path)
            status=re.findall(r' QA_MENU (.+)',log.read_text(encoding='utf8',errors='replace'))
            if status:
                atlas,*values=status[-1].split()
                menus[arg]=dict(atlas=atlas, **dict(s.split('=',1) for s in values if '=' in s))
            disk[arg]=fingerprint(snapshot(profile))
            print(arg, status[-1] if status else 'missing state',flush=True)
        elif event=='end': check(ui.PostMessageW(child,0x10,0,0),'close')
        else:
            x,y=arg
            check(ui.PostMessageW(child,{'move':0x200,'press':0x201,'lift':0x202}[event],int(event=='press'),x+(y<<16)),arg)
        due=time.perf_counter()
        return False

    native.play(run,case,info,probe,.007)
    info.update(sent=sent, menus=menus, photos=photos, disk=disk, exit=process.returncode)
    (run/'record.json').write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf8')
    check(process.returncode==0 and len(sent)==len(actions) and not (run/'Local/DnfPixel').exists(),'incomplete pass')


def audit(run, info):
    menus, disk = info['menus'], info['disk']
    def state(name, **expected):
        actual=menus.get(name,{})
        check(all(actual.get(k)==str(v) for k,v in expected.items()),(name,expected,actual))
    state('street',atlas='Closed',current=0,gold=120,remaining=4)
    state('book',atlas='Guide')
    state('character',atlas='HubCharacter')
    state('shop',atlas='HubShop',page=False)
    state('digits',atlas='HubShop',page=True,current=0,choice=0)
    state('preview',current=0,choice=1)
    state('free',current=1,choice=1,gold=120,remaining=4)
    for n in ['locked','blocked','review','cancel','review2']:
        state(n,current=1,choice=5,gold=120,remaining=4,review=n.startswith('review'))
        check(disk[n]==disk['free'],('unexpected write',n))
    check(disk['street']==disk['preview'] and disk['preview']!=disk['free'],'preview/equip save mismatch')
    won=int(menus['opened']['choice'])
    check(2<=won<=5,'invalid roll')
    state('opened',page=True,current=1,review=False,gold=100,remaining=3,error=False)
    state('equipped',current=won,choice=won,gold=100,remaining=3,error=False)
    state('character2',atlas='HubCharacter')
    state('shortcut',atlas='HubShop',page=True,current=won,choice=won,gold=100,remaining=3)
    state('town',atlas='Closed',current=won)
    check(disk['opened']!=disk['free'] and disk['opened']!=disk['equipped']==disk['town'],'purchase/equip persistence mismatch')
    after=qa.payload(run/'User/CampaignProfile')
    expected=qa.payload(SEED)
    expected['gold']-=20
    expected['market']['revision']+=1
    expected['features'].extend([f'digits.own.{won}', f'digits.use.{won}'])
    for p in [expected,after]: p['features'].sort()
    check(after==expected, ('unexpected save deltas',[k for k in expected if expected[k]!=after.get(k)]))
    for a,b in [('shop','digits'),('locked','review'),('review','cancel'),('character2','shortcut')]:
        with Image.open(run/(a+'.png')) as left, Image.open(run/(b+'.png')) as right:
            delta=ImageChops.difference(left.crop((314,132,1214,582)),right.crop((314,132,1214,582)))
            check(sum(delta.convert('L').histogram()[12:])>10000,(a,b))
    print('PASS 17 readbacks, unlocked & equipped',won,flush=True)
    manifest=run/'evidence.sha256'
    with manifest.open('x', encoding='utf8') as out:
        for p in sorted(run.iterdir()):
            if p.is_file() and p!=manifest: out.write(f'{digest(p)}  {p.name}\n')
    print('evidence',digest(manifest),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial',type=Path)
    parser.add_argument('raw')
    a=parser.parse_args()
    trial=a.trial.absolute()
    check(trial==trial.resolve(strict=True) and trial.is_relative_to(QA_ROOT) and not trial.is_relative_to(OUT),trial)
    base=json.loads((trial/'inputs.json').read_bytes())
    case=qa.TMP/'polish-build'/base['source']
    check(case.parent==qa.TMP/'polish-build' and case==case.resolve(strict=True) and not (case/'Project/Temp/UnityLockfile').exists(),case)
    check(a.raw==base['raw']==digest(case/'raw.sha256'),'wrong build')
    check(SEED.resolve(strict=True)==SEED and fingerprint(snapshot(SEED))==SEED_SHA,'seed changed')
    check(OUT.resolve()==OUT,OUT)
    OUT.mkdir(exist_ok=True,parents=True)
    run=Path(tempfile.mkdtemp(dir=OUT,prefix='click-'))
    print(run,flush=True)
    shutil.copyfile(trial/'DnfPixel.Campaign.dll',run/'DnfPixel.Campaign.dll')
    check(digest(run/'DnfPixel.Campaign.dll')==base['driver'],'probe changed')
    info=dict(script=digest(Path(__file__)),trial=trial.relative_to(qa.TMP).as_posix(),raw=base['raw'],
              preview=base['preview'],driver=base['driver'],seed=SEED_SHA,source=base['source'])
    if base['preview']:
        qa.prepare_player(case/'Project/Builds/Campaign',run,info)
    else:
        sys.path.insert(0,str(HERE.parent))
        import fast
        fast.from_trial(trial,run,info)
        info['fast_script']=digest(Path(fast.__file__))
    check(info['raw']==a.raw and info['qaIdentity']!=base['qaIdentity'] and info['campaign']==base['campaign'],'copy mismatch')
    info.update(origin=info['package'],native=info['copy'])
    shutil.copytree(SEED,run/'User/CampaignProfile')
    check(fingerprint(snapshot(run/'User/CampaignProfile'))==SEED_SHA,'seed copy mismatch')
    run_clicks(run,case,info)
    check(fingerprint(snapshot(SEED))==SEED_SHA and a.raw==digest(case/'raw.sha256'),'original changed')
    audit(run,info)


if __name__=='__main__': main()
