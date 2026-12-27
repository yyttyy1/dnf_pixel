"""Frozen WalkJoin -> standalone entry. No Editor, Player, network, package export or real saves."""
from pathlib import Path
import argparse, json, os, subprocess, sys, tempfile
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PREV=HERE.parent/'Win15Ready'
sys.path.insert(0,str(PREV))
import ready, verify_solo
from ready import TMP,P4,need,sha,write,read,manifest,listing,once,tools

WORK=TMP/'p4-win15walk'
SOURCE=TMP/'p4-game-walkjoin/merge-6uaqzqcb/Walk'
PIN='7a0430658ed83edd2faee68b3c67015d103378004f3298741388b78ca8acf0b7'
CANDIDATE='e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f'
WALK=P4/'game/WalkJoin'
EXT=P4/'game/Extend15'
ready.WORK=WORK


def freeze():
    need(WORK.resolve()==WORK,WORK)
    WORK.mkdir(exist_ok=True)
    table=manifest(PREV/'evidence.sha256','5cbe2403e43807a481062ce7e940f723205796c6a288b947b153739a999fefbd')
    for key in ['ready.py','entry.py','verify_solo.py','Solo.cs','report.json','offline-manifest.json',
                'changes.patch','delta.sha256']: read(PREV/key,table[key])
    base=manifest(WALK/'candidate.sha256',PIN)
    need(len(base)==2065 and base==manifest(SOURCE/'candidate.sha256',PIN),'signed input')
    nine=manifest(WALK/'delta.sha256')
    art='Assets/Resources/P4/'
    need(set(nine)=={art+'j51/town/'+f for f in ['index.json']+[f'page{i}.png' for i in range(6)]}|
         {art+'cloth-swordsman-town'+s+'.bytes' for s in ('','-index')},'walk/cloth set')
    pace=manifest(EXT/'Pace/delta.sha256')
    summit=manifest(EXT/'Summit/delta.sha256')
    need(len(pace)==3 and len(summit)==14 and len(summit|pace|nine)==26,'signed deltas')
    for k,v in (summit|pace|nine).items(): need(base[k]==v,k)
    read(EXT/'Summit/comparison.sha256','d6f2b3d3f1707b76bdb8c5c7e70340c2cdf2baa13a7de16cbeb3f56f69b5003b')
    read(HERE/'journal.txt','bed611e6bd201b7b810f97820a38907fee61e040f20b8bd4c1017910892ecc7e')
    return base,summit|pace|nine


def menu(p,case,sources):
    verify_solo.pages(tools,p,case,sources)
    path=case/'Recorder.cs'
    rec=once(read(path).decode(),'            Draw("街区图"); Check(tab==5', '''            foreach (var target in new[]{AtlasPage.Wardrobe,AtlasPage.Codex,AtlasPage.Story})
            {
                KeyPress(InputKey.J); Check(tab==4,"journal shortcut");
                Draw("轻松 3");
                for(int i=0; i<(target==AtlasPage.Wardrobe ? 0 : target==AtlasPage.Codex ? 1 : 2); ++i)
                    KeyPress(InputKey.DownArrow);
                Check(Draw().Contains("直接打开"),"leisure link");
                KeyPress(InputKey.Z); Check(atlas==target && game.HasJournalPin,"retained street pin");
                Draw("返回街上"); Street();
            }
            KeyPress(InputKey.J); Draw("挑战 1");
            Check(Draw().Contains("取消追踪"),"challenge reflects existing pin");
            KeyPress(InputKey.Escape); Street(); Check(game.HasJournalPin,"escape");
            Draw("街区图"); Check(tab==5''')
    path.write_bytes(rec.encode())


def finale(p,case,sources):
    sources.extend(P4/'prep'/n for n in ('P13/Checks/RaidPilot.cs','P16/Checks/RaidProfiles.cs','P82/Check.cs'))
    text=once(read(p/'Assets/Campaign/Runtime/Adventure/SoloAbilityHud.cs').decode(),
              'public sealed partial class M4Game','internal sealed partial class Recorded')
    write(case/'Recorded.cs',text.encode()); sources.append(case/'Recorded.cs')


def verify(out,qa,name):
    p=out/'Project'
    case=qa/name
    if name=='compile':
        groups=tools['compile_groups'](qa,p)
        need(groups==json.loads(read(WALK/'groups.json')),'unexpected compile groups')
        print({k:g['files'] for k,g in groups.items()},flush=True)
        write(qa/'groups.json',json.dumps(groups,indent=2).encode())
        assets=verify_solo.resources(p,qa)
        prior=json.loads(read(PREV/'report.json'))['resources']
        need(assets==prior|dict(guids=1054,actors=prior['actors']|dict(cells=21928)),assets)
        write(qa/'resources.json',json.dumps(assets,indent=2,ensure_ascii=False).encode())
    elif name=='packages':
        packages=verify_solo.packages(p,qa)
        need(packages==json.loads(read(PREV/'report.json'))['offline'],'dependency drift')
        need(read(qa/'offline-manifest.json')==read(PREV/'offline-manifest.json'),'offline package pins')
    elif name in ['menu','finale']:
        tools['compile_project'](p,case,menu if name=='menu' else finale)
        result=tools['run'](case,'run','Game.dll')
        if name=='menu': need(b'PASS isolated' in result and all(job+b': 274 checks;' in result for job in (b'swordsman',b'summoner')),result)
        else:
            refs=manifest(EXT/'Summit/comparison.sha256')
            for file in ['matrix.csv','hud.txt']: read(case/file,refs['disabled/'+file])
    else:
        subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/'fixtures.py'),name,str(qa)],check=True,cwd=qa)
    print('PASS',name,flush=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--existing',type=Path)
    ap.add_argument('--undo',action='store_true')
    ap.add_argument('--stage-only',action='store_true')
    args=ap.parse_args()
    base,protected=freeze()
    need(not args.undo or args.existing,'must supply private stage')
    out=args.existing.absolute() if args.existing else ready.stage(SOURCE,PIN)
    need(out.parent==WORK and out.name.startswith('ready-') and out.resolve(strict=True)==out,out)
    expected=base|{k:sha(data) for k,data in ready.edits(SOURCE/'Project').items()}
    need(len([k for k in expected if expected[k]!=base[k]])==25,'entry drift')
    pin=sha(listing(expected))
    need(pin==CANDIDATE,'unexpected standalone version')
    for key in ('changes.patch','delta.sha256'): need(read(out/key)==read(PREV/key),key)
    if args.undo:
        dst=Path(tempfile.mkdtemp(prefix='undo-',dir=WORK))/'Project'
        return ready.undo(out,dst,PIN,pin)
    need(ready.checked(out,pin)==expected and ready.checked(out/'rollback',PIN)==base,'stage drift')
    need(all(expected[k]==v for k,v in protected.items()),'entry replaced a protected layer')
    if args.stage_only: return
    qa=Path(tempfile.mkdtemp(prefix='qa-',dir=out))
    print('QA',qa,flush=True)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',
                      **{k:str(qa) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    write(qa/'protected.sha256',listing(protected))
    for task in ['compile','menu','finale','pixels','journal','packages']:
        verify(out,qa,task)
    need(ready.checked(SOURCE,PIN)==base and ready.checked(out,pin)==expected,'input changed')
    results=['groups.json','resources.json','menu/run.log','finale/run.log','finale/matrix.csv','finale/hud.txt',
             'pixels/pixels.txt','pixels/proportions.png','pace/run.log','protected.sha256','cache.sha256','offline-manifest.json']
    write(qa/'success.json',json.dumps(dict(parent=PIN,candidate=pin,files=len(expected),rollback=PIN,
        protected=len(protected),editor=False,player=False,release=False,
        results={file:sha(read(qa/file)) for file in results}),indent=2).encode())
    print('PASS',qa,flush=True)

if __name__=='__main__': main()
