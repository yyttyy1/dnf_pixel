"""Offline, private probes only. The installed copies are verified before any probe."""
import argparse, json, runpy, tempfile, sys, shutil
from pathlib import Path
from assemble import GAME,HERE,WORK,RT,TMP,read,write,index,manifest,need,once,layout,PINS

# Keep each fixture on the reader it was written for, without rewriting upstream files.
import check as festival
sys.modules.pop('join')
sys.modules.pop('check')
sys.path[:0]=[str(GAME/'HubJoin'),str(GAME/'V13')]
controls=runpy.run_path(str(GAME/'HubJoin/verify.py'))
import check as sailing
DATA=festival.DATA


def mixed(archive,out):
    # This is a different downgrade boundary from V13: V14 knows the directory
    # marker and recognizes both activities, but still writes envelope v6.
    need(archive.resolve(strict=True)==archive and archive.is_relative_to(WORK),archive)
    src=archive/'升级/CampaignProfile'
    need(read(src/'adventures.version')==b'v14','marker')
    seats=list(src.rglob('save.json'))
    need(sorted(json.loads(read(f))['version'] for f in seats)==[6,7],'expected mixed v6/v7')
    for f in seats:
        need(read(Path(str(f)+'.v6.original'))==read(archive/'角色原件/CampaignProfile'/f.relative_to(src)),'original v6 changed')
    def old(p,c,s):
        text=read(GAME/'V14/Archive.cs').decode()
        text=once(text,'Need(version==(task=="upgrade"?14:13),','Need(version==14 && SaveEnvelope.CurrentVersion==6,')
        text=once(text,'PASS V13 rejects live v14 marker in isolated clone','PASS V14/v6 rejected mixed v6/v7 at marker v14; two original v6 copies preserved')
        write(c/'Old.cs',text.encode()); s.append(c/'Old.cs')
    case=out/'same-marker'
    festival.compile_project(TMP/'p4-game-v14/Project',case,old)
    clone=case/'副本/CampaignProfile'
    shutil.copytree(src,clone)
    before=index(clone.parent)
    festival.run(case,'reject','Game.dll','reject','副本')
    need(before==index(clone.parent),'same-marker downgrade wrote data')


def night(p,case,sources):
    sailing.matrix(p,case,sources)
    for src in [case/'Replay.cs',GAME/'V13/Voyage.cs']:
        text=read(src).decode().replace(',13)',',14)')
        dst=case/('Night'+src.name)
        write(dst,text.encode())
        sources[sources.index(src)]=dst


def book(p,case,sources):
    festival.chorus(p,case,sources)
    board=read(p/RT/'Features/Market/JournalBoard.cs').decode()
    first=festival.part(board,'string journalFeedback;', 'void DrawJournalBoard()')
    write(case/'First.cs', ('namespace DnfPixel.Adventure { internal sealed partial class RecordedBook { '+first+' }}').encode())
    sources.append(case/'First.cs')


def pages(p,case,sources):
    controls['hub'](p,case,sources)
    src=GAME/'HubJoin/Recorder.cs'
    rec=read(src).decode()
    # Lantern notices have their own full draw recorder in the lamp test.
    rec=once(rec,'void DrawEchoHunt() {}','void DrawLanternNotice()=>throw new Exception("unexpected lantern notice"); void DrawEchoHunt() {}')
    path=p/RT/'Features/Market/M4Game.Exchange.cs'
    if path.exists():
        exchange=read(path).decode().replace('using UnityEngine;', 'using Capture;').replace('UnityEngine.Input.compositionString','RecordedHub.Composition')
        exchange=once(exchange,'public sealed partial class M4Game','internal sealed partial class RecordedHub')
        write(case/path.name,exchange.encode()); sources.append(case/path.name)
        rec=once(rec,'internal TextAnchor alignment;', 'internal object font; internal TextAnchor alignment;')
        rec=once(rec,'internal static Color backgroundColor;', '''internal static Color backgroundColor;
        internal static (GUIStyle textField,int dummy) skin;
        internal static string TextField(Rect rect,string value,int limit,GUIStyle style)=>value;''')
        rec=once(rec,'GUIStyle style) => false;', '''GUIStyle style) => Labels.Count>0 && click!=null && Hit(Labels.Last());''')
        rec=once(rec,'string RosterName=>game.P.classId;', '''string RosterName=>game.P.classId;
        string RosterId=>game.P.classId;
        string DataFolder=>Environment.CurrentDirectory;
        object font;
        void LobbyBackground(bool active) {}''')
        rec=once(rec,'            Draw("邮箱"); Check(tradeDesk==null', '''            Draw("联机寄售");
            Check(atlas==ExchangePage && tradeDesk==null && Draw().Contains("创建寄售房") && exchangeRoom!=null,"market setup");
            KeyPress(InputKey.Escape); Check(atlas==AtlasPage.HubTrade && exchangeRoom==null,"return from market");
            Draw("联机寄售"); Draw("邮箱"); Check(exchangeRoom==null,"switch closes market"); Check(tradeDesk==null''')
    write(case/'Recorder.cs',rec.encode()); sources[sources.index(src)]=case/'Recorder.cs'


def lamp(p,case,original=festival.matrix):
    sources=original(p,case)
    rt=case/'Project'/RT
    market=rt/'Features/Market'
    for prefix in ('Market*','Auction*','StreetRoute'):
        sources.extend(sorted(market.glob(prefix+'.cs')))
    sources.extend([rt/'Adventure/TownStyle.cs',rt/'Adventure/TownStyleHud.cs', HERE/'LampBoundary.cs'])
    driver=case/'Check.cs'
    text=once(read(driver).decode(),'internal static InputActionId Key;', '''internal static InputActionId Key;
        internal static bool Rescue(InputRouter keys)=>false;''')
    text=once(text,'Layer(title,scene);','Layer(title,scene); CheckStyles(title,scene);')
    text=once(text,'game.SiteRow(0).title=="冒险手记"','game.SiteRow(0).title=="任务  ·  冒险手记"')
    # The original V14 fixture synthesizes 16 chapter wins without paying each one.
    # Initialize the new v7 book exactly as a pre-v7 save with those 16 wins is loaded.
    text=once(text,'p.encounterCounter = 16;','p.encounterCounter = 16; p.market = MarketBook.Start(p);')
    driver.write_bytes(text.encode())
    return sources


def probe(p,out,name):
    case=out/name
    if name=='compile':
        groups=controls['compile_groups'](out,p)
        write(out/'groups.json',json.dumps(groups,indent=2).encode())
        print('Groups:',groups,flush=True)
        return
    if name=='archive':
        festival.migrate(p,TMP/'p4-game-v13/Project',out)
        mixed(case,out)
        return
    if name in ('Exchange','ExchangeJoin'):
        test=GAME/name/('CheckExchange.cs' if name=='Exchange' else 'CheckJoin.cs')
        festival.compile_project(p,case,lambda p,c,s:s.append(test))
        for step in ('prepare','resume','verify'): festival.run(case,step,'Game.dll',DATA,step)
        return
    if name=='ledger':
        festival.compile_project(p,case,controls['ledger'])
        for step in ('prepare','reopen'): festival.run(case,step,'Game.dll',DATA,step)
        return
    # The V14 standalone renderer probe uses its own managed Unity boundary.
    if name=='lamp': festival.matrix=lamp
    probe={'night':night,'book':book,'pages':pages,'lamp':lamp}[name]
    festival.compile_project(p,case,probe)
    festival.run(case,'run','Game.dll')
    if name=='lamp':
        rows=read(case/'styles.csv').splitlines()
        need(len(rows)==271 and len(set(rows))==271,'five styles x 54 lamp cases')
    for src,reference in {'night':[('matrix.csv','V13/matrix.csv')], 'book':[('replay.csv','V14/chorus.csv')],
                          'lamp':[('routes.csv','V14/routes.csv'),('layers.csv','V14/layers.csv')]}.get(name,[]):
        need(read(case/src)==read(GAME/reference),src+' drift')
        print('Identical:',reference,flush=True)


def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('layer',type=Path)
    parser.add_argument('tasks',nargs='*')
    args=parser.parse_args()
    layer=args.layer.absolute()
    need(layer.is_relative_to(WORK) and layer.resolve(strict=True)==layer and layer.name in PINS,layer)
    p=layer/'Project'
    pin=PINS[layer.name]
    before=manifest(HERE/layer.name/'candidate.sha256',pin)
    need(before==manifest(layer/'candidate.sha256',pin)==index(p),'candidate drift')
    print(len(before),'files;',layout(p,before),'GUIDs',flush=True)
    out=Path(tempfile.mkdtemp(prefix='qa-',dir=layer))
    print(out,flush=True)
    tasks=args.tasks or (['compile','ledger','pages','book','night','lamp','archive']+(['Exchange','ExchangeJoin'] if layer.name=='Market' else []))
    for name in tasks:
        probe(p,out,name)
        print('PASS',name,flush=True)


if __name__=='__main__': run()
