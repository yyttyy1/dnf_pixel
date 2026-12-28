"""Exercise only a pinned PolishBuild in an instrumented, disposable Win64 copy."""
from pathlib import Path
import argparse
import inspect
import json
import re
import sys
import tempfile

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / 'BattleQA'))
import preflight as old
from preflight import qa, check, digest, fingerprint, replace, snapshot

OUT = qa.TMP / 'polish-qa'
BUILD = qa.TMP / 'polish-build'
FROZEN = qa.TMP / 'p4-battlebuild/run-battle01'


def compiler(project, run):
    # Use the previous first-fight driver with the new project's own player response file.
    # Source and response must match exactly: no extra overlay or stale scripts.
    check(digest(Path(qa.__file__))=='be0cd156df10d23e1364e1825ba7e52427a79f657f18b7475910d7a2698c2190',qa.__file__)
    check(digest(Path(old.graphics.__file__))=='630c6764041c6e5a8d29dfc01bb6982892542a584cedfb717e3bed38558028e8',old.graphics.__file__)
    bridge = inspect.getsource(qa.compile_driver)
    bridge = replace(bridge, '    if full:\n        from pages import patch_pages', '''    full = False
    check(set(sources)=={p.relative_to(project).as_posix() for p in (project/'Assets/Campaign/Runtime').rglob('*.cs')},'source list mismatch')
    if full:
        from pages import patch_pages''')
    bridge = replace(bridge, '    hashes = {}', r'''    changes['M4Game.cs'] += [
        ('world.Frame(Time.unscaledDeltaTime * 1000f,false);','world.Frame(Time.deltaTime * 1000f,false);'),
        ('TickReport(Time.unscaledDeltaTime);','TickReport(Time.deltaTime);')]
    changes['LayeredHeroSprites.cs']=[('group.sortingLayerID = fallback.sortingLayerID;', 'M4Game.QaPose(clip,slot);\n            group.sortingLayerID = fallback.sortingLayerID;')]
    changes['FightHudSkin.cs']=[
        ('GUIStyle.none)) fightTheme = i;', 'GUIStyle.none) || QaPickTheme(i)) fightTheme = i;'),
        ('hoverSlot = -1;', 'hoverSlot = -1; QaBeginHud();'),
        ('DrawFightSwitch();','DrawFightSwitch(); QaObserveHud(frame);'),
        ('fightLabel.Draw(new Rect', 'QaText(x,y,w,h,text,fightCaption.text);\n            fightLabel.Draw(new Rect'),
        ('if (!new Rect(x, y, w, h).Contains(Event.current.mousePosition)) return;',
         'if (!QaHover(index,x,y,w,h) && !new Rect(x, y, w, h).Contains(Event.current.mousePosition)) return;')]
    changes['TownStreetHud.cs']=[
        ('TownGlyphs.Get(walk ? "walk" : streetTools[i])))',
         'TownGlyphs.Get(walk ? "walk" : streetTools[i])) || QaBookClick(i,b))')]
    hashes = {}''')
    bridge = replace(bridge, "    (run/'SoloDriver.cs').write_text(driver,encoding='utf8')",
                    "    (run/'SoloDriver.cs').write_text(add_town(driver),encoding='utf8')")
    bridge = replace(bridge, "    shutil.copyfile(HERE/'Probe.cs',run/'Probe.cs')", '''    probe = (HERE/'Probe.cs').read_text(encoding='utf-8-sig')
    probe = replace(probe, 'layers.Any(x => x.name == "Body")', 'QaBody(layers)')
    (run/'Probe.cs').write_text(probe,encoding='utf8')
    args.append('"BattleProbe.cs"')''')
    probe = (old.HERE/'BattleProbe.cs').read_text(encoding='utf-8-sig')
    probe = replace(probe,'            ++qaRepaints;', '''            Require(Time.captureFramerate==60 && Mathf.Abs(Time.deltaTime-1f/60f)<.00001f,"invalid capture clock");
            if (qaRepaints==0) Trace($"QA_CLOCK world=report dt={Time.deltaTime:F7} capture={Time.captureFramerate}");
            ++qaRepaints;''')
    probe = replace(probe, '        void QaBeginHud()', '''        int hitFrame = -1;
        bool bookClicked;
        bool QaBookClick(int index, Rect rect)
        {
            if (phase != "BOOK" || bookClicked || index != 4 || Event.current.type != EventType.Repaint) return false;
            Require(rect.Contains(new Vector2(1165,45)), "book hit target moved");
            Trace("QA_BOOK injected at "+rect);
            return bookClicked = true;
        }

        void QaBeginHud()''')
    probe = replace(probe, '            if (b.Hp<b.MaxHp*.20f)', '''            if (b.Hp<b.MaxHp)
            {
                if (hitFrame<0) hitFrame=Time.frameCount;
                switch (Time.frameCount-hitFrame)
                {
                    case 0: QaPhoto("hit"); break;
                    case 3: QaPhoto("hit-3"); break;
                    case 9: QaPhoto("hit-9"); break;
                }
            }
            if (b.Enemies.Any(e=>e.IsAlive && e.IsWarning && e.WarningProgress>.88f)) QaPhoto("warn-late");
            if (b.Hp<b.MaxHp*.20f)''')
    (run/'BattleProbe.cs').write_text(probe,encoding='utf8')
    env = dict(vars(qa), add_town=add_town)
    exec(bridge,env)
    return env['compile_driver'](project,run,False)


def add_town(driver):
    # The optional pointer pass has no injected menu actions or time overrides.
    driver = replace(driver,'        void LateUpdate()\n        {', '''        string lastMenu;
        void LateUpdate()
        {
            if (task=="mouse")
            {
                string menu=$"{atlas} site={game.ActiveSite} tab={tab} trail={game.Trail.Active} guide={guideSite}";
                if (lastMenu!=menu) { lastMenu=menu; Trace("QA_MENU "+menu); }
                return;
            }''')
    driver = replace(driver, 'Application.targetFrameRate=60; if (regional) Time.captureFramerate=30;', 'QualitySettings.vSyncCount=0; Application.targetFrameRate=-1; Time.captureFramerate=60;')
    driver = replace(driver, 'FightTest(); return;', 'if (!QaFightInput()) FightTest(); return;')
    driver = replace(driver, 'if (game.Cleared) { ++wins;', 'if (game.Cleared) { QaPhoto(task=="fresh" ? "clear" : game.Battle.EncounterId+"-clear"); ++wins;')
    driver = replace(driver, 'Trace("PASS "+result', 'QaFinish(); Trace("PASS "+result')
    driver = replace(driver, 'CheckSaved(); Go("GATE"); return;', '''CheckSaved(); QaPhoto("town"); Go("BOOK"); return;
                case "BOOK":
                    Require(bookClicked && atlas==AtlasPage.Guide,"book not open");
                    QaPhoto("book"); Go("BOOK_BACK"); Press(Escape); return;
                case "BOOK_BACK":
                    Require(atlas==AtlasPage.Closed && !controls.Paused,"book did not close");
                    Go("GATE"); return;''')
    driver = replace(driver, 'Trace("row="+game.SiteRow(game.SiteIndex).title);', '''if (task=="fresh") { Require(game.SiteCount==1,"first route should be unique"); QaPhoto("gate"); }
                    Trace("row="+game.SiteRow(game.SiteIndex).title);''')
    driver = replace(driver, 'Trace("wins="+wins+" "+Snapshot());',
                     'QaPhoto("returned"); Trace("wins="+wins+" "+Snapshot());')
    return replace(driver, 'Finish("reopened"); return;',
                   'QaPhoto("reloaded"); Go("LOADED"); return;\n                case "LOADED": Finish("reopened"); return;')


def play(case, run, hashes, expected):
    project = case/'Project'
    player = project/'Builds/Campaign'
    check(digest(case/'raw.sha256')==expected, 'manifest changed')
    exe = qa.prepare_player(player,run,hashes)
    check(hashes['raw']==expected, 'wrong package')
    hashes.update(case=str(case.relative_to(qa.TMP)), script=digest(Path(__file__)),
                  clock={'world.Frame':'Time.deltaTime','TickReport':'Time.deltaTime','fps':60},
                  probes={p.name:digest(p) for p in run.glob('*.cs')})
    (run/'inputs.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
    baseline = old.baseline()
    photos = {}
    for task in qa.SUITES['first'].split():
        qa.play(run,exe,task,gui=True)
        text = (run/(task+'.log')).read_text(encoding='utf-8-sig',errors='replace')
        check('QA_DONE' in text and not re.search('QA_FAIL|Shader error|Shader.*not supported|Invalid pass|failed to create|MissingReferenceException',text,re.I),task)
        if task=='fresh': check('QA_CLOCK world=report' in text,'unverified report clock')
        data = qa.payload(run/('profile-'+task))
        changed = [key for key in old.FIELDS if data[key]!=baseline[task][key]]
        check(not changed, ('progress differs',task,changed))
        for name, details in re.findall(r'QA_FRAME ([a-zA-Z0-9_-]+) (.+)',text):
            check(name not in photos and name.startswith(task+'-'),name)
            with Image.open(run/(name+'.png')) as image:
                check(image.size==(1280,720) and image.getcolors(64) is None,name)
            photos[name]=details
    names = 'town book gate slots-7-A slots-7-B slots-7-C hover-A hover-B hover-C C1-01-warn warn-late hit hit-3 hit-9 combo-C clear returned'
    check(all('fresh-'+name in photos for name in names.split()) and 'reopen-reloaded' in photos,'missing sample')
    def hp(name):
        return float(re.search(r' hp=([0-9.]+)',photos['fresh-'+name]).group(1))
    check(hp('C1-01-warn')>hp('hit')>0, 'no loss of HP')
    for page in ('book','gate'):
        with Image.open(run/'fresh-town.png') as town, Image.open(run/('fresh-'+page+'.png')) as panel:
            check(sum(ImageChops.difference(town,panel).convert('L').histogram()[12:])>50000,page)
    check(fingerprint(snapshot(player))==hashes['package'] and fingerprint(snapshot(run/'Player'))==hashes['copy'],'changed player')
    check(digest(case/'raw.sha256')==expected and hashes['script']==digest(Path(__file__)),'input changed')
    (run/'frames.json').write_text(json.dumps(photos,ensure_ascii=False,indent=2),encoding='utf8')
    evidence = sorted(p for p in run.iterdir() if p.is_file())
    manifest = run/'evidence.sha256'
    manifest.write_text(''.join(f'{digest(p)}  {p.name}\n' for p in evidence),encoding='utf8')
    print('HP',hp('C1-01-warn'),'->',hp('hit'),'photos',len(photos),'evidence',digest(manifest),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case',type=Path)
    parser.add_argument('--play',metavar='EXPECTED_RAW_SHA256',help='Without this, only compile probes; never launch an old build.')
    args=parser.parse_args()
    case=args.case.absolute()
    project=case/'Project'
    check(OUT.resolve()==OUT and case==case.resolve(strict=True) and
          (case.parent==BUILD or not args.play and case==FROZEN), case)
    check(not (project/'Temp/UnityLockfile').exists(),'project in use')
    if args.play: check(digest(case/'raw.sha256')==args.play,'unconfirmed build')
    OUT.mkdir(exist_ok=True)
    run=Path(tempfile.mkdtemp(dir=OUT,prefix=('trial-' if args.play else 'compile-')))
    print(run,flush=True)
    hashes=compiler(project,run)
    if args.play: play(case,run,hashes,args.play)


if __name__=='__main__': main()
