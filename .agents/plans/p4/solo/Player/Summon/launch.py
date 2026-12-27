"""Offline Windows Player replay from a newly verified private J30-fix copy."""
import shutil, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import run
from run import check,digest
run.HERE=HERE
run.PIN='69fc6c32fd3571b65af2757da863d50ec5c81a394a1071e14ac10d1339116389'
run.SRC=run.TMP/'p4-j30-fix/Project'
run.OUT=run.OUT/'Summon'

def build():
    case=run.prepare()
    run.build(case,'offline')

def snapshot(folder):
    return {f.relative_to(folder).as_posix():digest(f) for f in folder.rglob('*') if f.is_file()}

def play(name,start,tasks):
    case=run.OUT/name
    check(case.resolve()==case and case.parent==run.OUT and name.startswith('solo-'),case)
    check(tasks and all(t.isalnum() for t in tasks),tasks)
    production=case/'Project/Builds/Campaign'
    check(not (case/'Project/Temp/UnityLockfile').exists() and 'Build Finished, Result: Success.' in
          (case/'offline.log').read_text(encoding='utf8',errors='replace'),'not built')
    check(not (production/'CampaignProfile').exists() and ('OfflineQA-'+case.name).encode() in
          (production/'Campaign_Data/app.info').read_bytes(),production)
    dll=run.compile_driver(case)
    stage=dll.parent
    player=stage/'Player'
    shutil.copytree(production,player,ignore=shutil.ignore_patterns('*DoNotShip*'))
    shutil.copyfile(dll, player/'Campaign_Data/Managed/DnfPixel.Campaign.dll')
    profile=player/'CampaignProfile'
    if start!='new':
        source=case/start
        check(source.resolve()==source and source.parent.parent==case and source.parent.name.startswith('driver-') and
              source.name.startswith('profile-'),source)
        shutil.copytree(source,profile)
        check(snapshot(source)==snapshot(profile),source)
    for task in tasks:
        log=stage/(task+'.log')
        before=snapshot(profile)
        extras={'P4_SOLO_TEST':task,'P4_SOLO_NAME':'暮铃召唤','P4_SOLO_DIR':str(profile)}
        run.process(player,player/'Campaign.exe',['-silent-crashes','-noaudio','-screen-fullscreen','0','-noanalytics'],log,300,extras)
        lines=log.read_text(encoding='utf-8-sig',errors='replace').splitlines()
        ok=[s for s in lines if ' PASS ' in s and s.startswith('SOLO ')]
        errors=[s for s in lines if 'Exception' in s or 'SOLO FAIL' in s or 'Assertion failed' in s]
        check(len(ok)==1 and 'class=summoner' in ok[0] and not errors,errors or log)
        print(ok[0][:125],flush=True)
        shutil.copytree(profile,stage/('profile-'+task))
        after=snapshot(profile)
        if ' PASS reopened ' in ok[0]:
            check(len(before)>=5 and before==after,task)
            print(task,len(before),'files unchanged',flush=True)

if __name__=='__main__':
    if len(sys.argv)==1: build()
    else: play(sys.argv[1],sys.argv[2],sys.argv[3:])
