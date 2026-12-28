"""Verify town navigation by sending mouse input only to a private, PID-checked window."""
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
from verify import HERE, OUT, BUILD, qa, check, digest, old, snapshot, fingerprint
sys.path.insert(0,str(HERE.parent/'WalkQA'))
import native
from native import w


def plan():
    actions=[(0,'move',(960,122)),(.2,'shot','street')]
    def click(x,y,name):
        actions.extend([(.08,'move',(x,y)),(.13,'press',(x,y)),(.15,'lift',(x,y)),
                        (.12,'move',(960,122)),(.32,'shot',name)])
    click(1165,45,'book')
    click(648,511,'pins')
    click(382,470,'dojo')
    click(879,216,'main')
    click(182,427,'character')
    click(182,324,'bag')
    click(182,485,'shop')
    click(182,543,'mail')
    click(1110,95,'back')
    click(640,660,'gate')
    click(1077,619,'back-gate')
    click(640,660,'again')
    click(1077,528,'trail')
    actions.append((.2,'end',None))
    return actions


def check_rewards(case,run,trial,info):
    # Separate copy. Start with the verified first-win checkpoint; no grants or save edits.
    checkpoint=trial/'profile-reopen'
    check(snapshot(checkpoint)==snapshot(trial/'profile-fresh') and qa.payload(checkpoint)['encounterCounter']==1,checkpoint)
    shutil.copytree(checkpoint,run/'User/CampaignProfile')
    check(snapshot(checkpoint)==snapshot(run/'User/CampaignProfile'),'checkpoint mismatch')
    qa.play(run,run/'Player/Campaign.exe','extend',gui=True)
    text=(run/'extend.log').read_text(encoding='utf-8-sig',errors='replace')
    check('QA_DONE wins=3' in text and 'QA_FAIL' not in text,'first chapter did not finish')
    profile=qa.payload(run/'profile-extend')
    check({key:profile[key] for key in old.FIELDS}==old.baseline()['extend'],'first chapter result changed')
    for room in ['02','03','04']:
        shot=run/('extend-C1-'+room+'-clear.png')
        with Image.open(shot) as frame:
            check(frame.size==(1280,720) and frame.getcolors(64) is None,shot)
    check(fingerprint(snapshot(case/'Project/Builds/Campaign'))==info['origin'] and
          fingerprint(snapshot(run/'Player'))==info['native'],'changed player')
    (run/'record.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    manifest=run/'evidence.sha256'
    manifest.write_text(''.join(f'{digest(p)}  {p.name}\n' for p in sorted(run.iterdir()) if p.is_file()),encoding='utf8')
    print('PASS first chapter',digest(manifest),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial',type=Path)
    parser.add_argument('raw')
    parser.add_argument('--rewards',action='store_true',help='Check dense, eight-slot first-boss settlement instead of mouse input.')
    args=parser.parse_args()
    trial=args.trial.absolute()
    check(trial.resolve()==trial and trial.parent==OUT and trial.name.startswith('trial-'),trial)
    base=json.loads((trial/'inputs.json').read_bytes())
    case=qa.TMP/base['case']
    check(case.parent==BUILD and case==case.resolve(strict=True) and not (case/'Project/Temp/UnityLockfile').exists(),case)
    check(digest(case/'raw.sha256')==base['raw']==args.raw and base['script']==digest(HERE/'verify.py'),'unconfirmed build')
    run=Path(tempfile.mkdtemp(dir=OUT,prefix=('rewards-' if args.rewards else 'pointer-')))
    print(run,flush=True)
    shutil.copyfile(trial/'DnfPixel.Campaign.dll',run/'DnfPixel.Campaign.dll')
    check(digest(run/'DnfPixel.Campaign.dll')==base['driver'],'different probe')
    info={'script':digest(Path(__file__)), 'trial':trial.name}
    qa.prepare_player(case/'Project/Builds/Campaign',run,info)
    check(info['raw']==args.raw and info['qaIdentity']!=base['qaIdentity'] and info['campaign']==base['campaign'],'wrong private copy')
    info.update(origin=info['package'], native=info['copy'])
    if args.rewards: return check_rewards(case,run,trial,info)
    (run/'Local').mkdir()
    os.environ.update(P4_SOLO_TEST='mouse', P4_SOLO_DIR=str(run/'User/CampaignProfile'),LOCALAPPDATA=str(run/'Local'))
    log=run/'native.log'
    actions=plan()
    sent=[]
    photos={}
    menus={}
    start=due=process=None
    def probe(proc,child,ui):
        nonlocal start,due,process
        now=time.perf_counter()
        if start is None:
            if not log.is_file() or 'M4 campaign ready:' not in log.read_text(encoding='utf8',errors='replace'): return False
            ui.PostMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
            start=due=now+1.5
            process=proc
            info.update(pid=proc.pid, hwnd=child)
        check(process==proc and info['hwnd']==child,'window changed')
        if len(sent)==len(actions):
            check(now-due<6,'player did not close')
            return False
        wait,event,arg=actions[len(sent)]
        if now<due+wait: return False
        sent.append((round(now-start,4),event,arg))
        if event=='shot':
            frame=native.screenshot(child,True)
            check(frame.size==(1280,720) and frame.getcolors(64) is None,'blank')
            path=run/(arg+'.png')
            frame.save(path,compress_level=2)
            photos[arg]=digest(path)
            status=re.findall(r' QA_MENU (.+)',log.read_text(encoding='utf8',errors='replace'))
            menus[arg]=status[-1] if status else None
            print(arg,menus[arg],flush=True)
        elif event=='end': check(ui.PostMessageW(child,0x10,0,0),'close')
        else:
            x,y=arg
            check(ui.PostMessageW(child,{'move':0x200,'press':0x201,'lift':0x202}[event],int(event=='press'),x+(y<<16)),arg)
        due=time.perf_counter()
        return False
    native.play(run,case,info,probe,.007)
    info.update(sent=sent,menus=menus,photos=photos,exit=process.returncode)
    (run/'record.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    check(process.returncode==0 and len(actions)==len(sent) and (run/'User/CampaignProfile').is_dir(),'incomplete pass')
    for page,name in [('book','Guide'),('character','HubCharacter'),('bag','HubItems'),('shop','HubShop'),('mail','HubMail'),('back','Closed'),('back-gate','Closed')]:
        check(menus[page].startswith(name+' '),page)
    check('site=gate' in menus['gate'] and 'site=gate' not in menus['back-gate'] and 'trail=True' in menus['trail'],menus['trail'])
    check(menus['dojo']!=menus['book'] and menus['main']==menus['book'],'guide destination unchanged')
    for a,b,threshold in [('book','pins',10000),('pins','dojo',10000),('street','gate',45000),('again','trail',120000)]:
        with Image.open(run/(a+'.png')) as left, Image.open(run/(b+'.png')) as right:
            check(sum(ImageChops.difference(left,right).convert('L').histogram()[12:])>=threshold,(a,b))
    manifest=run/'evidence.sha256'
    manifest.write_text(''.join(f'{digest(p)}  {p.name}\n' for p in sorted(run.iterdir()) if p.is_file()),encoding='utf8')
    print('PASS',len(photos),'frames',digest(manifest),flush=True)


if __name__=='__main__': main()
