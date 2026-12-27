"""J34 → solo Entry → Route → Journal → Hub. Real graph, masks, movement and saves; no editor/player."""
from pathlib import Path
import hashlib, os, runpy, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
UI, P4 = HERE.parent, HERE.parents[1]
TMP = P4.parents[1]/'tmp'
WORK = TMP/'p4-ui-route'
J34 = TMP/'p4-j34'
P73 = P4/'prep/P73'
RT = Path('Assets/Campaign/Runtime')
MARKET = RT/'Features/Market'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def once(s, old, new):
    if s.count(old) != 1: raise ValueError('Missing anchor: '+old)
    return s.replace(old,new)


def stage(folder, production=False, styles=False):
    manifest = J34/'candidate.sha256'
    assert sha(manifest) == 'a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78'
    shared = ['Assets/Data/Campaign.json'] + ['Assets/Resources/TownV02/'+s+'.bytes' for s in
              ('broken','repaired','Quay/bell_quay_objects','Quay/bell_quay_walkmask')]
    for line in manifest.read_text('utf8').splitlines():
        h,name = line.split('  ',1)
        source = name.startswith('Assets/') and name.endswith(('.cs','.asmdef')) if production else (
            name.endswith('.cs') and name.startswith(('Assets/Campaign/Runtime/','Assets/Scripts/Characters/')))
        if name not in shared and not source: continue
        dst = folder/name
        dst.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(J34/'Project'/name,dst)
        assert sha(dst) == h
    runpy.run_path(str(P4/'solo/WinSword/Entry/entry.py'))['apply'](folder)
    hub = runpy.run_path(str(UI/'Hub/install.py'))
    names = hub['packages'](['Route','Journal'])
    inputs = hub['inputs'](names,False)
    snapshot = lambda: {p:sha(p) for p in (folder/RT).rglob('*.cs')}
    original = snapshot()
    for name in ('Route','Journal'): hub['patch'](folder,UI/name/(name+'.patch'))
    for name in ('Journal','Route'):
        subprocess.run(['git','apply','--no-index','--reverse','--whitespace=error','-'],check=True,
            cwd=folder,input=(UI/name/(name+'.patch')).read_bytes(),env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(folder.parent)))
    assert snapshot()==original
    hub['install'](folder,names,inputs)
    print('PASS J34 checked, Entry, Route/Journal forward + byte-exact reverse and Hub install', flush=True)
    if styles:
        town = runpy.run_path(str(UI/'TownSwitch/install.py'))
        masks = [folder/'Assets/Resources/TownV02'/(name+'.bytes') for name in ('broken','repaired')]
        before = list(map(sha,masks))
        town['apply'](folder)
        assert before == list(map(sha,masks))
        print('PASS TownSwitch installed, both masks identical',flush=True)
        for path in [UI/'TownSwitch/install.py',*sorted((UI/'TownSwitch/Runtime').glob('*.cs')),
                     *(UI/('Town'+style)/'town_base.png' for style in town['STYLES'])]:
            inputs[path.relative_to(P4).as_posix()] = sha(path)
    (folder/'inputs.sha256').write_bytes(hub['manifest'](inputs))
    if production:
        print('PASS production C# assembly source counts:',{k:v['files'] for k,v in hub['compile_groups'](folder,folder).items()})


def record(folder):
    # Mirror the render methods into P73's offline recorder. The only device input queried by
    # the mouse transfer path is IsHeld(Interact); no Unity keyboard is present in this process.
    adapter = folder/RT/'Input/UnityKeyboardAdapter.cs'
    adapter.write_bytes(once(adapter.read_text('utf8'), 'key != InputKey.None && UnityEngine.Input.GetKey(ToKeyCode(key))', 'false').encode())
    hud = (folder/RT/'Adventure/CampaignHud.cs').read_text('utf8')
    start = hud.index('        JournalBook journal;')
    hooks = hud[start:hud.index('\n    }',start)]
    guide = (folder/RT/'Features/guide/GuideHud.cs').read_text('utf8')
    update = guide[guide.index('        void UpdateGuidePath'):guide.index('        void GuideMapTo')]
    update = once(update,'TownCanvas.Bytes(variant)','Floor(variant)')
    update = once(update,'guideMap = Resources.Load<Texture2D>("P4/guide/" + variant);','')
    sites = next(row for row in hud.splitlines() if '[] mapSites =' in row)
    for item in [RT/'Adventure/JournalHud.cs', MARKET/'JournalBoard.cs', MARKET/'StreetRouteHud.cs']:
        code = once((folder/item).read_text('utf8'),'public sealed partial class M4Game','internal sealed partial class RecordedJournal')
        if item.name == 'JournalHud.cs':
            key = '        static readonly string[] journalGroups'
            code = once(code,key,sites+'\n'+update+hooks+'\n'+key)
        if item.name == 'StreetRouteHud.cs':
            code = once(code,'using UnityEngine;','')
            code = once(code,'Event.current.type == EventType.Repaint','paint')
        (folder/'Assets'/('Capture'+item.name)).write_bytes(code.encode())
    capture = (P73/'Capture.cs').read_text('utf8')
    capture = once(capture,'Draw("已完成")','Draw("已完成  "+journal.Tasks.Count(t=>t.Done))')
    capture = once(capture,'recorded J26','recorded J34')
    (folder/'Assets/Capture.cs').write_bytes(capture.encode())
    for src in [HERE/'RouteReplay.cs',UI/'Journal/JournalReplay.cs']:
        shutil.copyfile(src,folder/'Assets'/src.name)
    chk = (P73/'Check.cs').read_text('utf8')
    chk = once(chk,'new[] { "swordsman", "summoner" }','new[] { "swordsman" }')
    chk = once(chk,'        Swap();','        RecordedJournal.TestMasks(Need);')
    chk = once(chk,'if (lane=="clock" && game.Summoner)','if (lane=="clock")')
    for anchor,case in [('Audit("spawn");','Spawn(Need)'),('Audit("first board");','Travel(Need)'),
         ('Need(game.OpenSite(lane) &&','Travel(Need)'),('Win("C1-04",lane);','Travel(Need)'),
         ('Need(game.OpenSite("gate"),"open choice");','Fork(Need,step.NodeId)'),
         ('Need(game.TrackJournal(ChapterGraph.Trial),"mark summit");','Endgame(Need)'),
         ('Need(Lead==null && !game.HasJournalPin','Archive(Need)'),
         ('Need(game.OpenSite(site),"on site");','Travel(Need)')]:
        chk = once(chk,anchor,'new RecordedJournal(game).'+case+';\n        '+anchor)
    chk = once(chk,'var book = game.ReadJournal();','new RecordedJournal(game).Browse(Need);\n        var book = game.ReadJournal();')
    chk = once(chk,'game.PickSiteRow(next.IndexOf(step));','Need(game.SiteIndex==next.IndexOf(step),"wrong fork cursor"); game.PickSiteRow(game.SiteIndex);')
    chk = once(chk,'game.PickSiteRow(game.PatrolOffer);','Need(game.SiteIndex==game.PatrolOffer,"wrong gap cursor"); game.PickSiteRow(game.SiteIndex);')
    chk = once(chk,'both J26 town masks','both J34 town masks')
    (folder/'Check.cs').write_bytes(chk.encode())


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    WORK.mkdir(exist_ok=True)
    assert WORK.resolve() == WORK
    folder = Path(tempfile.mkdtemp(prefix='replay-',dir=WORK))
    print(folder,flush=True)
    if sys.argv[1:] in (['--compile'],['--styles']):
        stage(folder,production=True,styles=sys.argv[1]=='--styles')
    elif not sys.argv[1:]:
        stage(folder)
        record(folder)
        runpy.run_path(str(P4/'next/G08/check.py'))['compile_and_run'](folder)
    else: raise SystemExit('verify.py [--compile | --styles]')
