"""J26 private C# 9 integration and J43 keyboard/draw-call replay. Nothing writes upstream."""
from pathlib import Path
import json, re, shutil, sys, tempfile, runpy
from hashlib import sha256
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
import apply as overlay
from apply import HERE, TMP, PREP, RT, P62, FESTIVAL, read, changed

WORK = TMP/'p4-prep-p45'
SRC = TMP/'p4-j26/Project'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
J43 = PREP.parent/'next/J43'
sys.path.insert(0, str(J43))
import merge
merge.SRC = SRC
merge.WORK = WORK

def stage(case):
    project = case/'Project'
    manifest = (SRC.parent/'candidate.sha256').read_bytes()
    assert sha256(manifest).hexdigest() == PIN
    rows = {}
    for line in manifest.decode().splitlines():
        name = line[66:]
        if name.startswith(('Assets/Campaign/Runtime/', 'Assets/Resources/TownV02/', 'Assets/Resources/P4/idle/',
               'Assets/Resources/P4/portraits/', 'Assets/Resources/P4/j56/', 'Assets/Resources/P4/j52/',
               'Assets/Resources/P4/j50/', 'Assets/Resources/P4/j51/', 'Assets/Data/Campaign.json')):
            data = (SRC/name).read_bytes()
            assert sha256(data).hexdigest() == line[:64], name
            (project/name).parent.mkdir(parents=True,exist_ok=True)
            (project/name).write_bytes(data)
            rows[name] = line[:64]
    (case/'input-j26.sha256').write_bytes(merge.manifest(rows))
    print('J26',PIN,len(rows),'files copied and checked',flush=True)
    return project

def upstream(project):
    folder = PREP/'P30'
    shutil.copyfile(folder/'Runtime/CampaignDataFolder.cs',project/RT/'Adventure/CampaignDataFolder.cs')
    patch = project.parent/'p30.patch'
    patch.write_bytes((folder/'M4Game.patch').read_bytes().replace(b'game.ShowHomecoming = OpenHomecoming;',b'game.ShowHomecoming = first => world.OnHomecoming(first);'))
    merge.patch(project,patch)
    runpy.run_path(str(PREP/'P57/wire.py'))['wire'](project,14)
    runpy.run_path(str(PREP/'P56/apply.py'))['apply'](project)
    runpy.run_path(str(PREP/'P46/apply.py'))['apply'](project)

def probe(case):
    src = case/'Project'/RT
    extras = [p.relative_to(src/'Features').as_posix()[:-3] for folder in ('lanternTown','side_adventures')
        for p in sorted((src/'Features'/folder).glob('*.cs')) if p.name!='AdventureUpgrade.cs']
    runner = changed(read(J43/'run.py'),'forge/ForgeBook',
        'forge/ForgeBook j52/SummonPose j52/SignalTable hero/BattleHeroPose '+' '.join(extras))
    runner = changed(runner,'QuayHud TownAtlas','QuayHud TownAtlas '+' '.join(p.stem for p in sorted((src/'Adventure').glob('*.cs')) if p.stem.startswith(('Ferry','Lantern')) and p.stem!='LanternAppearance'))
    runner = changed(runner, "suite=suite.replace('J42 PASS','J43 PASS')", "suite=suite.replace('J42 PASS','P45 PASS').replace('run.GateTests(); run.Battles(); run.More(); DecorProbe.Verify();','run.CheckLantern();')")
    runner = changed(runner,'    put(case/\'Check.cs\', h+suite)', '''    h = 'using DnfPixel.SideAdventures;\\nusing DnfPixel.LanternWalk;\\n'+h
    h = h.replace('void SyncPanel() => throw new Exception("Unexpected panel");','void SyncPanel() => tab=world.Panel;')
    put(case/'Check.cs', h+suite)''')
    merge.put(case/'probe.py',runner)
    pilot = read(PREP/'P46/Checks/LinkedProbe.cs')
    pilot = pilot[pilot.index('    static LanternRoute R'):pilot.index('        int writes=0;')]
    pilot = pilot[:pilot.index('    static void Start(')]+pilot[pilot.index('    static void Guide()'):]
    pilot = pilot.replace('static void Guide()', 'internal static void Play(LanternRun instance, LanternEnding result)\n    { run = instance; Guide(); Battle(result); }\n    static void Guide()')
    pilot = 'static class Pilot { static LanternRun run;\n'+pilot+'    }\n}\n'
    for action in ['None','Interact','BasicAttack']:
        pilot = re.sub(r'(?<!\.)\b'+action+r'\b','InputActionId.'+action,pilot)
    cases = read(J43/'Cases.cs.in')
    borrowed = cases[cases.index('        void LateRumors()'):cases.index('        void More()')]
    borrowed = borrowed.replace('void LateRumors()', 'void LateFestival()').replace('Host();','LanternHost();')
    borrowed = changed(borrowed,'P.echo.Wins==4 && game.Ended','P.echo.Wins==0 && game.Ended && world.GuardInFestivalDress && world.StreetLamps==LanternScene.CopperLeaf')
    merge.put(case/'Cases.cs.in',cases+'\n'+pilot+borrowed+read(HERE/'Cases.cs.in'))
    recorder = changed(read(J43/'Recorder.cs.in'),'bool Button(int x,int y,int w,string s,bool on=false){captions.Add(s); return false;}',
        'string click; bool Button(int x,int y,int w,string s,bool on=false){captions.Add(s); return click!=null && s.Contains(click);}')
    merge.put(case/'Recorder.cs.in',recorder)
    suite = runpy.run_path(str(case/'probe.py'))['probe']
    suite.__globals__['HERE'] = case
    suite(case)

def optional(project):
    mods = project.parent/'mods/Project'
    shutil.copytree(project,mods)
    shutil.copytree(PREP/'P33/Runtime',mods/RT,dirs_exist_ok=True)
    for package in ['P34','P51']:
        sys.path.insert(0,str(PREP/package))
        install = runpy.run_path(str(PREP/package/'apply.py'))['apply']
        if package == 'P51':
            shutil.copyfile(P62,mods/'Assets/Resources/P4/idle/06A.png')
            install(mods, merge.sha(P62))
        else: install(mods)
        sys.path.pop(0)
    overlay.apply(mods)
    merge.compile_campaign(mods)
    print('PASS optional P33/P34/P51 + P62 skin slots + P45 C#9')

def main():
    WORK.mkdir(exist_ok=True)
    assert WORK.resolve()==WORK and not sys.flags.optimize
    case = Path(tempfile.mkdtemp(prefix='town-',dir=WORK))
    print(case,flush=True)
    project = stage(case)
    upstream(project)
    locked = HERE/'inputs.sha256'
    if locked.exists():
        for row in read(locked).splitlines():
            assert merge.sha(TMP.parent/row[66:])==row[:64], row[66:]
    for src,size in [(P62,(1536,64)),*((FESTIVAL/n,(1536,864)) for n in ('copper_leaf.bytes','paper_kite.bytes'))]:
        with Image.open(src) as img:
            assert img.size==size and img.mode=='RGBA' and img.getchannel('A').getextrema()==(0,255)
            img.load()
            print(src.name,merge.sha(src),size,img.mode,flush=True)
    if '--mods' in sys.argv: optional(project)
    out = overlay.apply(project)
    (case/'P45.sha256').write_bytes(merge.manifest({p.relative_to(project).as_posix():merge.sha(p) for p in out}))
    try: overlay.apply(project)
    except ValueError: pass
    else: raise ValueError('duplicate installation')
    merge.compile_campaign(project)
    probe(case)
    sheet(case)
    for file,content in out.items(): assert file.read_bytes()==content
    print('PASS duplicate overlay refused; runtime and resources unchanged by replay')

def sheet(case):
    # Replay the exact source UVs of P45's notice previews; offline montage, no Player capture.
    root = case/'Project/Assets/Resources'
    result=Image.new('RGB',(1120,654),'#1C1D2C')
    draw=ImageDraw.Draw(result)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    for i,(theme,title) in enumerate([('base','原貌 · 常装'),('copper','铜叶 · 节装'),('kite','纸鸢 · 节装')]):
        calls=json.loads((case/(theme+'.json')).read_bytes())
        layers=Image.new('RGBA',(1536,864))
        for d in calls:
            key=d['name']
            actor=key.startswith('P4/idle/')
            picture=root/(key+'.png' if actor else 'TownV02/'+key+'.bytes')
            im=Image.open(picture).convert('RGBA')
            x,y,w,h=[round(n) for n in (d['u']*im.width,(1-d['v']-d['dv'])*im.height,d['du']*im.width,d['dv']*im.height)]
            tile=im.crop((x,y,x+w,y+h))
            if actor:
                assert key=='P4/idle/06'+('B' if theme=='base' else 'A') and tile.size==(64,64)
                guard=tile
            else:
                assert tile.size==(round(d['w']/.375),round(d['h']/.375))
                layers.alpha_composite(tile,(round((d['x']-626)/.375),round((d['y']-128)/.375)))
        y=15+i*213
        draw.text((25,y+8),title,font=font,fill='#FFD891')
        draw.text((25,y+48),'南门 · 青棠',font=font,fill='#97E6D3')
        result.paste(guard.resize((128,128),0),(22,y+72),guard.resize((128,128),0))
        layers.alpha_composite(guard,(756-32,676-58))
        result.paste(layers.crop((402,534,1042,734)),(165,y))
        result.paste(layers.crop((475,243,750,443)),(821,y))
    result.save(case/'preview.png')
    print('PASS offline contact sheet from 3 captured notice draw lists:',case/'preview.png')

if __name__ == '__main__': main()
