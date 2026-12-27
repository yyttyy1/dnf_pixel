"""Offline four assemblies, V13 replays, dual-class controls, market transactions and rollback."""
from compose import ADV, MARKET, HERE, WORK, V13, parent_index, undo, read, need, files, listing, sha, write, manifest, once
from check import DATA, TOWN, compile_project, run, matrix, chorus, part, keyboard, copy
from pathlib import Path
import argparse, re, sys, tempfile, json, shutil

UI = HERE.parents[1]/'ui'
sys.path.insert(0,str(UI/'Hub'))
from install import compile_groups


def ledger(p,case,sources):
    sources.extend([UI/'Ledger/CheckLedger.cs', UI/'Economy/CheckEconomy.cs', UI/'Auction/AuctionTests.cs'])


def book(p,case,sources):
    # The V13 recorder extracts OpenJournal; it now delegates the first selection to the Hub board.
    chorus(p,case,sources)
    method = part(read(p/MARKET/'JournalBoard.cs').decode(),'string journalFeedback;', 'void DrawJournalBoard()')
    target = case/'First.cs'
    write(target, ('namespace DnfPixel.Adventure { internal sealed partial class RecordedBook { '+method+' }}').encode())
    sources.append(target)


def hub(p,case,sources):
    # Compile the actual menu, panels and input paths a second time against a managed draw recorder.
    # Do not replace any production files on disk. The original runtime remains in this assembly.
    keyboard(p,case,sources,'DnfPixel.Adventure.RecordedHub')
    def emit(name,text):
        dest = case/(name+'.cs')
        text = text.replace('using UnityEngine.SceneManagement;', '').replace('using UnityEngine;', 'using Capture;')
        text = text.replace('UnityEngine.Input.compositionString','RecordedHub.Composition')
        text = text.replace('public sealed partial class M4Game','internal sealed partial class RecordedHub')
        write(dest,text.encode())
        sources.append(dest)
    def src(k): return read(p/(k+'.cs')).decode()
    for name in ['TownHub','JournalBoard','CharacterView','BagPage','BattleResultHud','M4Game.AuctionView',
                 'M4Game.Mail','M4Game.Trade','ShopHud','SalvageHud','StreetRouteHud']:
        text = src(MARKET+name)
        if name == 'BattleResultHud': text = text.replace(part(text,'    internal sealed partial class Campaign','    public sealed partial class M4Game'),'')
        if name == 'ShopHud': text = text.replace('ResidentStreet.Art(shopMerchant, true)','Portrait()')
        emit(name,text)
    text = src(ADV+'TownAtlas')
    emit('TownAtlas',once(text,'SceneManager.LoadScene(gameObject.scene.name);','throw new System.NotSupportedException();'))
    emit('JournalHud',src(ADV+'JournalHud'))
    emit('TownStyleHud',src(ADV+'TownStyleHud').replace('TownCanvas','PreviewCanvas').replace('UnityEngine.Object.Destroy','ImageStore.Release'))
    hud = src(ADV+'CampaignHud')
    methods = part(hud,'        void StreetMap()', '            Panel(28,24,1224,82);') + '        }\n'
    methods += part(hud,'        void ResultMenu()', '        partial void ShowBoss1')
    methods += part(hud,'        JournalBook journal;', '        void ShowJournal()')
    methods += part(hud,'        static string GearEmpty(', '        void GearCard(')
    methods += part(hud,'        string GearEffect(', '        // Commits replace GameProfile')
    main = src(ADV+'M4Game')
    methods += part(main,'        void SyncPanel()', '        void DrawStage()')
    methods += part(main,'        void OnApplicationFocus(', '        void OnDestroy()')
    methods += part(src(ADV+'QuayHud'),'        partial void BlockAtlasShortcut','        void AttachTravel()')
    rt = ADV.removesuffix('Adventure/')
    methods += part(src(rt+'Features/j01/WhiteStoneHud'),'        double j01NextPath;', '        void DrawTrailWorld()')
    guide = part(src(rt+'Features/guide/GuideHud'),'        void UpdateGuidePath(', '        void GuideMapTo(')
    methods += guide.replace('TownCanvas.Bytes(variant)','Mask(variant)').replace('guideMap = Resources.Load<Texture2D>("P4/guide/" + variant);','')
    emit('Hooks',hud[:hud.index('        static readonly Color Gold')] + methods + '\n}}')
    for name in ['broken','repaired','town_base']+['town_style_'+n for n in ['spring','harbor','snow','lantern']]:
        key = TOWN/(name+'.bytes')
        copy(p/key,case/key)
    sources.append(HERE/'Recorder.cs')


def migrate(p,old,out):
    def older(old,case,sources):
        src=read(HERE.parent/'V12/Upgrade.cs').decode()
        src=once(src,'        var roster = new CharacterRoster(root);','''        if (args[0]=="reject")
        {
            try { CampaignDataFolder.UpgradeAdventures(root,cfg,13); }
            catch (Exception ex) when (ex is InvalidDataException || ex is InvalidOperationException)
            { Console.WriteLine("PASS: old V13 reader rejected v7 before roster writes"); return; }
            throw new Exception("accepted newer save");
        }
        var roster = new CharacterRoster(root);''')
        write(case/'Old.cs',src.encode()); sources.append(case/'Old.cs')
    seed=out/'old'; case=out/'migration'
    compile_project(old,seed,older)
    compile_project(p,case,lambda p,c,s:s.append(HERE/'Migration.cs'))
    run(seed,'seed','Game.dll','seed')
    src=seed/'旧安装/CampaignProfile'
    write(src/'adventures.version',b'v13')
    before=files(src)
    shutil.copytree(seed/'旧安装',case/'旧安装')
    run(case,'upgrade','Game.dll')
    saved=files(case/'旧安装')
    run(case,'reject',seed/'Game.dll','reject')
    need(saved==files(case/'旧安装'),'downgrade write')
    run(seed,'original','Game.dll','original')
    need(before==files(src),'originals altered')
    print('Original v6 saves unchanged. V13 rollback PASS',flush=True)


def verify(p,out,stages):
    print('Output:',out,flush=True)
    if 'assets' in stages:
        from PIL import Image
        index = manifest(HERE/'candidate.sha256')
        need(files(p)==index,'candidate drift')
        guids=set()
        for k in index:
            if not k.endswith('.meta'): continue
            match=re.search(rb'^guid: ([a-f0-9]{32})\s*$',read(p/k),re.M)
            need(match and match[1] not in guids and (p/k[:-5]).exists(), k)
            guids.add(match[1])
        scenes=set()
        for name in ['town_base']+['town_style_'+n for n in ['spring','harbor','snow','lantern']]:
            key=(TOWN/(name+'.bytes')).as_posix()
            with Image.open(p/key) as img:
                need(img.size==(1536,864) and img.format=='PNG' and not img.is_animated and
                     img.convert('RGBA').getchannel('A').getextrema()==(255,255),name)
            scenes.add(index[key]); print(name,index[key],flush=True)
        need(len(scenes)==5,'duplicate town')
        print('GUIDs',len(guids),'files',len(index),sha(listing(index)),flush=True)
    if 'compile' in stages:
        groups = compile_groups(out,p)
        print('Compiled', groups,flush=True)
        write(out/'groups.json',json.dumps(groups,indent=2).encode())
    if 'ledger' in stages:
        case = out/'ledger'
        compile_project(p,case,ledger)
        for mode in ('prepare','reopen'): run(case,mode,'Game.dll',DATA,mode)
    for stage,probe,actual,expected in [('matrix',matrix,'matrix.csv','matrix.csv'),('chorus',book,'replay.csv','chorus.csv')]:
        if stage not in stages: continue
        case = out/stage
        compile_project(p,case,probe)
        run(case,'run','Game.dll')
        need(read(case/actual)==read(HERE.parent/'V13'/expected),stage+' CSV drift')
        print('V13 identical:',stage,flush=True)
    if 'hub' in stages:
        case = out/'hub'
        compile_project(p,case,hub)
        run(case,'run','Game.dll')
    if 'undo' in stages:
        old=undo(p,out/'rollback')
        migrate(p,old,out)
    elif 'migration' in stages:
        old=WORK/'rollback/Project'
        need(files(old)==parent_index(),'V13 rollback drift')
        migrate(p,old,out)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,default=WORK/'Project')
    parser.add_argument('--stages',nargs='+',default=['assets','compile','ledger','matrix','chorus','hub','undo'])
    args = parser.parse_args()
    p = args.project.absolute()
    need(p.resolve(strict=True)==p and p.is_relative_to(WORK) and p.name=='Project',p)
    need(manifest(p.parent/'candidate.sha256')==manifest(HERE/'candidate.sha256'),'wrong project')
    out=Path(tempfile.mkdtemp(prefix='verify-',dir=WORK))
    verify(p,out,args.stages)
    print('Verified',args.stages,flush=True)
