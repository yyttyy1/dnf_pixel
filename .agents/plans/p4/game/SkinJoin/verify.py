"""Offline V13 integration: compile the shipped sources, then exercise the UI in a synthetic profile."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
from PIL import Image
import join as v13
from join import HERE, PREP, SKIN, RT, RES, STYLE, ADV, WORK, digest, edit, need

# The J34 verifier owns a module called join too. Its only reused entry points
# are the C# driver, source collector and image comparison, never its installer.
sys.path.insert(0, str(SKIN))
del sys.modules['join']
try:
    import verify as prior
finally:
    sys.modules['join'] = v13
    sys.path.pop(0)


def sources(p, folder, npc):
    files = prior.replay_sources(p,folder)
    files.remove(SKIN/'Probe.cs')
    files = [f for f in files if f.stem not in ('SoloAbilityHud','ChorusHud','SkillBookHud')]
    for sub in ('MistCrew','MistPilot','SideHunts','Features/side_adventures','Features/sword','Features/summon'):
        files.extend(f for f in (p/RT/sub).rglob('*.cs') if 'UnityEngine' not in f.read_text('utf8'))
    trial=folder/'Trial.cs'
    trial.write_text(prior.part(p/RT/'Features/finale/FinalePose.cs','namespace M4.SoloTrial','namespace DnfPixel.Adventure'),'utf8')
    files.append(trial)
    probe = folder/'Actions.cs'
    shutil.copyfile(SKIN/'Probe.cs',probe)
    files.append(probe)
    shell=folder/'Renderer.cs'
    edit(shell,'internal static bool fail;', 'internal static bool fail; internal static string missing;')
    edit(shell,'string file = Path.Combine(dir,name);','if (missing==name) return null; string file = Path.Combine(dir,name);')
    cases=prior.part(PREP/'P91/Probe.cs','            var cases=new List<','        void Recovery()')
    cases=cases.replace('GUI.Clear();','Clear();').replace('Where(Dress)','Where(Overlay)')
    edit(probe,'        void CheckPose(bool blade, HandProjection.Look equipped)', '''        static bool Overlay(Texture2D tex) => tex.pixels != null;
        void ExtensionCases(string actor, bool sword)
        {
''' +cases+'        void CheckPose(bool blade, HandProjection.Look equipped)')
    edit(probe,'            CheckPose(blade, equipped);','            CheckPose(blade, equipped);\n            ExtensionCases(actor,blade);')
    if npc:
        files += [f for f in (p/RES).glob('*.cs') if f not in files]
        files.append(HERE/'Neighbours.cs')
        edit(probe,'void DrawResidents(Rect r) => throw new Exception();','bool ResidentLandmark(int i) => false;')
        edit(probe,'void Panel(int x,int y,int width,int height)', 'void Panel(float x,float y,float width,float height)')
        edit(probe,'InitWardrobe(); canvas.Appearance', 'InitWardrobe(); ResidentModView.Bind(LocalClothesRoot); canvas.Appearance')
        edit(probe,'            Faults();','            Neighbours();\n            ResidentModView.Release();\n            Faults();')
        edit(shell,'struct Rect {','partial struct Rect {')
        edit(shell,'struct Vector2 {','partial struct Vector2 {')
        edit(shell,'internal EventType type;', 'internal EventType type; internal Vector2 mousePosition;')
        edit(shell,'static class Time {','static class Time { internal static double unscaledTimeAsDouble;')
        edit(shell,'bool alpha) => Record','bool alpha=true) => Record')
        api=prior.part(PREP/'P91/Draw.cs','    partial struct Vector2','    static partial class GUI')
        edit(shell,'    partial struct Vector2 { internal static Vector2 zero=>default; }',api+'''    partial struct Vector2 { internal static Vector2 zero=>default; }
    static partial class GUI
    {
        internal static void DrawTexture(Rect r,Texture2D t,ScaleMode mode)=>Record(r,t,default);
        internal static bool Button(Rect r,object caption,object style)=>r.Contains(Event.current.mousePosition);
    }''')
    return files


def compile_probe(folder,files):
    refs = max((prior.SDK/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    flags = ['-nologo','-nostdlib+','-langversion:latest','-target:exe','-out:Probe.dll','-nowarn:0649,0414,0169']
    flags += ['-r:"'+dll.as_posix()+'"' for dll in sorted(refs.glob('*.dll'))]
    prior.compile_cs(folder,'Probe',flags,files)
    (folder/'Probe.runtimeconfig.json').write_text(json.dumps({'runtimeOptions':{'tfm':'net8.0',
        'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}),'utf8')


def replay(p, npc):
    folder = Path(tempfile.mkdtemp(prefix='probe-',dir=p.parent))
    print(folder,flush=True)
    compile_probe(folder,sources(p,folder,npc))
    mods=folder/'local-appearance/Mods'
    shutil.copytree(PREP/'P35/Mods',mods)
    if npc:
        shutil.copytree(PREP/'P65/Mods',mods,dirs_exist_ok=True)
        for resident,key in [('smith','01A'),('bard','02B'),('mage','04A'),('mayor','05B'),('guard','06B')]:
            example(p/'Assets/Resources/P4/idle'/(key+'.png'),mods,resident)
    before = v13.snapshot(mods)
    log = subprocess.run(['dotnet','Probe.dll',p/'Assets'],cwd=folder,stdout=subprocess.PIPE)
    print(log.stdout.decode('utf8'),flush=True)
    log.check_returncode()
    need(v13.snapshot(mods)==before,'example pack changed')
    (p.parent/'replay.txt').write_bytes(log.stdout.replace(b'\r\n',b'\n'))
    prior.compare_images(p,folder)


def example(file,mods,resident):
    key='probe-'+file.stem.lower()
    folder=mods/'Residents'/key
    folder.mkdir(parents=True)
    frames=[f'f{i:02d}.png' for i in range(24)]
    (folder/'resident.json').write_bytes(json.dumps(dict(schema=1,id=key,name='试装',resident=resident,
        skin=file.stem,action='idle',basis=digest(file.read_bytes()),frames=frames)).encode())
    with Image.open(file) as image:
        r,g,b,a=image.split()
        mod=Image.merge('RGBA',(b,g,r,a))
        for i,frame in enumerate(frames):
            mod.crop((i*64,0,i*64+64,64)).save(folder/frame)


def festival(home):
    """Only exercise the actual festival street class; never install V14 on V13."""
    p=home/'npc/Project'
    folder=Path(tempfile.mkdtemp(prefix='guard-',dir=home/'npc'))
    stage=folder/'Project'
    layout=v13.P91['FEST']
    idle=Path('Assets/Resources/P4/idle')
    # The only borrowed V14 inputs are pinned per file so unrelated updates don't matter.
    required={layout:'1b9f581bfaa525a4d4204b1a73cc422281977cd9ca0f4c53d4d12bdb79c99ebe',
              RES/'ResidentStreet.cs':'b0f1935d9be2db47aeffbc9601dcd1ca9456d032afe9d6a8c844d0daa80dd633',
              idle/'06A.png':v13.P91['GUARD']}
    with zipfile.ZipFile(HERE.parent/'V14/overlay.zip') as archive:
        for key,pin in required.items():
            data=archive.read(key.as_posix())
            need(digest(data)==pin,key)
            (stage/key.parent).mkdir(exist_ok=True,parents=True)
            (stage/key).write_bytes(data)
    core=home/'skin/Project'
    for key in [ADV/'TownAtlas.cs', ADV/'M4Game.cs', STYLE/'SkinModManifest.cs',
                *[idle/file.name for file in (core/idle).glob('*.png')]]:
        (stage/key.parent).mkdir(exist_ok=True,parents=True)
        shutil.copyfile(core/key,stage/key)
    v13.residents(stage,True)
    files=sources(p,folder,True)
    for key in ('ResidentStreet.cs','ResidentModAtlas.cs'):
        files.remove(p/RES/key)
        files.append(stage/RES/key)
    files.remove(HERE/'Neighbours.cs')
    files.append(HERE/'Festival.cs')
    edit(folder/'Actions.cs','            Neighbours();','')
    edit(folder/'Actions.cs','            m.Run();','            m.CheckFestival();')
    lamp=folder/'Guard.cs'
    lamp.write_text('using UnityEngine; namespace DnfPixel.Adventure {\n'+prior.part(stage/layout,
        '    internal static partial class ResidentStreet','    public sealed partial class M4Game')+'}\n','utf8')
    files.append(lamp)
    edit(folder/'Renderer.cs','string file = Path.Combine(dir,name);',
        'string file = Path.Combine(name=="P4/idle/06A" ? "Project/Assets/Resources" : dir,name);')
    mods=folder/'local-appearance/Mods'
    for key in ('06A','06B'):
        example(stage/idle/(key+'.png'),mods,'guard')
    compile_probe(folder,files)
    result=subprocess.run(['dotnet','Probe.dll',p/'Assets'],cwd=folder,stdout=subprocess.PIPE,check=True)
    print(result.stdout.decode('utf8'),flush=True)
    (home/'npc/festival.txt').write_bytes(result.stdout.replace(b'\r\n',b'\n'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind',choices=['skin','npc','festival'])
    parser.add_argument('--home',type=Path,default=WORK)
    parser.add_argument('--replay-only',action='store_true')
    args=parser.parse_args()
    home=args.home.resolve(strict=True)
    p=home/('npc' if args.kind=='festival' else args.kind)/'Project'
    need(home.is_relative_to(WORK) and p.resolve(strict=True)==p,p)
    if args.kind=='festival':
        festival(home)
        sys.exit(0)
    if not args.replay_only:
        prior.compile_game(p)
    replay(p,args.kind=='npc')
    if not args.replay_only:
        v13.rollback(home,args.kind)
