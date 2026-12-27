"""Rebuild the optional layers from P88's four read-only snapshots; no engine or real profile."""
import argparse
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from PIL import Image, ImageChops

sys.dont_write_bytecode = True
from join import ADV, BASE, HERE, PREP, RT, STYLE, TMP, WORK, apply, digest, need, sources

FULL = TMP/'p4-prep-p88/close'
STAGES = '176fcf620e315dc7d2ed72309df9a69fb52405ed94c967dfe8102b81de212b7a'
SDK = Path(os.environ['ProgramFiles'])/'dotnet'
CSC = max((SDK/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))


def listing(data):
    return {line[66:]:line[:64] for line in data.decode('utf8').splitlines()}


def encode(rows):
    return ''.join(f'{rows[name]}  {name}\n' for name in sorted(rows)).encode()


def stamp(root):
    return {p.relative_to(root).as_posix():digest(p.read_bytes()) for p in root.rglob('*') if p.is_file()}


def inputs():
    paths = [FULL/'stages.sha256',TMP/'p4-j30/compile.rsp',TMP/'p4-j30/candidate.sha256',TMP/'p4-j26/candidate.sha256',
             HERE/'atlas.sha256',HERE/'join.py',HERE/'verify.py',HERE/'Draw.cs',HERE/'Probe.cs']
    for pattern in ('P33/Runtime/**/*.cs*','P34/Runtime/**/*.cs','P34/runtime.patch','P34/cloth.py','P34/Probe.cs',
                    'P51/verify_packs.py','P51/Runtime/**/*.cs','P52/Runtime/**/*.cs','P52/apply_town.py','P52/slots.json',
                    'P35/Mods/**/*','P65/Mods/**/*','P66/Mods/**/*','P91/Runtime/**/*.cs'):
        paths.extend(p for p in PREP.glob(pattern) if p.is_file())
    return encode({p.relative_to(TMP.parent).as_posix():digest(p.read_bytes()) for p in paths})


def restore(case, version):
    project = case/'Project'
    stages = (FULL/'stages.sha256').read_bytes()
    need(digest(stages) == STAGES,'P88 stage sequence drift')
    name = {12:'P80',13:'V13',14:'V14',15:'V15-Archives'}[version]+'.sha256'
    rows = (FULL/name).read_bytes()
    need(digest(rows) == listing(stages)[name],name)
    keys = {str(f.as_posix()) for f,_ in sources(version)}
    for file in listing(rows):
        if file.startswith(RT.as_posix()+'/') and file.endswith('.cs') or version == 15 and (
                file.startswith('Assets/Resources/TownV02/') and file.endswith('.bytes') or
                file.startswith('Assets/Resources/P4/portraits/') and file.endswith('_face.png')):
            keys.add(file)
    table = listing(rows)
    with zipfile.ZipFile(FULL/'objects.zip') as archive:
        for key in sorted(keys):
            dest = project/key
            need(dest.resolve().is_relative_to(project), key)
            data = archive.read(table[key])
            need(digest(data) == table[key],key)
            dest.parent.mkdir(exist_ok=True,parents=True)
            with dest.open('xb') as stream:
                stream.write(data)
    print('P88',name,digest(rows),'verified subset',len(keys),flush=True)
    return project,table


def compile_cs(case, flags, files, label):
    rsp = case/(label+'.rsp')
    rsp.write_bytes(('\n'.join(flags+[f'"{f.as_posix()}"' for f in sorted(files)])+'\n').encode('utf-8-sig'))
    subprocess.run(['dotnet',CSC,'-noconfig','@'+rsp.name],check=True,cwd=case)


def reject(p, version, why):
    expected = stamp(p)
    try:
        apply(p,version)
    except ValueError as ex:
        need(why in str(ex) and expected == stamp(p),ex)
        return
    raise RuntimeError('unexpected acceptance: '+why)


def layer(case, version):
    p,table = restore(case,version)
    before = stamp(p)
    if version == 15:
        page = p/'Assets/Resources/P4/j52/summoner/page6.png'
        data = page.read_bytes()
        page.write_bytes(data[:-1])
        reject(p,version,'atlas drift')
        page.write_bytes(data)
        conflict = p/STYLE/'OptionalMotion.cs.meta'
        conflict.write_bytes(b'owned')
        reject(p,version,'collision')
        conflict.unlink()
        need(stamp(p)==before,'conflict recovery')
    delta = {f.relative_to(p).as_posix():digest(f.read_bytes()) for f in apply(p,version)}
    need(stamp(p) == {**before, **delta},'undeclared changes')
    need(all(key in before or key not in table for key in delta),'snapshot collision')
    reject(p,version,'already applied')
    (case/'delta.sha256').write_bytes(encode(delta))
    # Restore overwritten sources into a fresh filtered copy; no destructive in-place rewind.
    with zipfile.ZipFile(FULL/'objects.zip') as archive:
        for key,pin in before.items():
            out=case/'rollback'/key
            out.parent.mkdir(exist_ok=True,parents=True)
            out.write_bytes(archive.read(pin) if key in delta else (p/key).read_bytes())
    need(stamp(case/'rollback')==before,'rollback mismatch')
    flags = [s for s in (TMP/'p4-j30/compile.rsp').read_text('utf-8-sig').splitlines() if s.startswith('-')]
    need([s for s in flags if s.startswith('-out:')]==['-out:DnfPixel.Campaign.dll'] and '-langversion:9.0' in flags, 'compiler flags')
    files = list((p/RT).rglob('*.cs'))
    compile_cs(case,flags,files,'compile')
    print('PASS C# 9',version,len(files),'sources',len(delta),'changes',digest(encode(delta)),flush=True)
    return p


def comparison(case, art):
    def render(label):
        canvas=Image.new('RGBA',(1280,720))
        for row in (case/(label+'.tsv')).read_text('utf8').splitlines():
            name,w,h,*coords=row.split('\t')
            w,h=int(w),int(h)
            x,y,dx,dy,u,v,du,dv=map(float,coords)
            if name.endswith('.rgba'):
                image=Image.frombytes('RGBA',(w,h),(case/name).read_bytes()).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            else:
                path=art/(name+'.png' if name.startswith('P4/') else 'TownV02/'+name+'.bytes')
                with Image.open(path) as source:
                    image=source.convert('RGBA')
            need(image.size==(w,h),name)
            if du:
                r=(round(min(u,u+du)*w),round((1-v-dv)*h),round(max(u,u+du)*w),round((1-v)*h))
                image=image.crop(r)
                if du<0: image=image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            image=image.resize((round(x+dx)-round(x),round(y+dy)-round(y)),Image.Resampling.NEAREST)
            canvas.alpha_composite(image,(round(x),round(y)))
        return canvas.convert('RGB')
    pair=Image.new('RGB',(1236,628),'#272638')
    for i,actor in enumerate(('swordsman','summoner')):
        a,b=render(actor+'-0'),render(actor+'-7')
        diff=ImageChops.difference(a,b)
        for region in [(212,256,340,384),(420,228,548,292),(528,202,752,370)]:
            need(diff.crop(region).getbbox(),f'No visible {actor} change in {region}')
        for j,frame in enumerate((a,b)):
            pair.paste(frame.crop((170,142,770,438)),(12+j*612,12+i*308))
    pair.save(case/'comparison.png')
    print('PASS visible changes for both outfits, resident and paving on the same viewport')


def recorder(case,p):
    # Reuse P34's application shell and sprite recorder. Project code is immutable;
    # only the test assembly resolves LocalApplicationData to this run's directory.
    src = p/RT
    art = p/'Assets/Resources'
    f = src/'Features'
    files = [src/'Progression/SaveJson.cs', HERE/'Probe.cs', HERE/'Draw.cs']
    for folder in ('wardrobe','residents','townMods'):
        files += [file for file in (f/folder).glob('*.cs') if folder!='residents' or file.stem.startswith(('ResidentMod','ResidentStories','ResidentStreet'))]
    files += [src/'Adventure'/(name+'.cs') for name in ('TownCanvas','QuayCanvas','TownWalkV02','QuayWalk','TownMotion','FerryContract')]
    files += [f/(name+'.cs') for name in ('j50/WornAppearance','j50/WornBook','j50/LayeredHeroSprites','j51/WornActions','j52/SignalTable','side_adventures/SideKeepsakes')]
    def include(name,text):
        file = case/(name+'.cs')
        file.write_bytes(text.encode())
        files.append(file)
    def fragment(path,start,end=None):
        raw = path.read_text('utf8')
        return raw[raw.index(start):raw.index(end) if end else None]
    code = fragment(PREP/'P34/Probe.cs','using System;', '        static void Main(')
    for a,b in [
        ('class Texture2D : Object','partial class Texture2D : Object'),
        ('static class GUI','static partial class GUI'),
        ('struct Rect {','partial struct Rect {'),
        ('struct Vector2 {','partial struct Vector2 {'),
        ('internal EventType type;', 'internal EventType type; internal Vector2 mousePosition;'),
        ('static class Time {','static class Time { internal static double unscaledTimeAsDouble;'),
        ('internal static bool fail;', 'internal static bool fail; internal static string missing;'),
        ('string file = Path.Combine(dir,name);','if (missing==name) return null; string file = Path.Combine(dir,name);'),
        ('using var stream = File.OpenRead(file+".png");','if (!File.Exists(file+".png")) return null; using var stream = File.OpenRead(file+".png");'),
        ('cloth?".bytes"','cloth || name.StartsWith("TownV02/")?".bytes"'),
        ('header.AsSpan(20))) as T;', 'header.AsSpan(20))){name=name} as T;'),
        ('if (tex.pixels==null)', 'if (tex.image) { o.disposed=true; return; } if (tex.pixels==null)'),
        ('bool alpha) => draws.Add(texture);', 'bool alpha=true) => Record(rect,texture,uv);'),
        ('internal static void DrawTexture(Rect r,Texture2D t){}',''),
        ('internal string classId="swordsman";', 'internal string classId="swordsman", landmarkChoice="bridge"; internal GameProfile world=>this; internal List<string> claimedRewards=new();'),
        ('internal State Trail=>this;', '''internal bool Walking=true,Paused,Ended,Available; internal string name; internal List<State> Options=new();
            internal State Rumors=>this; internal State Chapter(int n)=>this; internal void Sound(string s){} internal State Trail=>this;'''),
        ('readonly State game=new(); readonly World world=new(),canvas=new();', 'readonly State game=new(),controls=new(); readonly WorldDriver world=new(); TownCanvas canvas;'),
        ('enum AtlasPage { Wardrobe }','enum AtlasPage { Wardrobe, TownMods }'),
        ('void Panel(int x,int y,int w,int h)', 'void Panel(float x,float y,float w,float h)'),
        ('string style,int h=0)', 'string style=null,int h=0)')]:
        need(code.count(a)==1,a)
        code=code.replace(a,b)
    include('Shell',code+'\n    }\n}\n')
    include('Walker','using UnityEngine; using System; namespace DnfPixel.Adventure {\n'+fragment(f/'j50/WornHud.cs','    internal sealed partial class TownCanvas'))
    include('Festival','using DnfPixel.SideAdventures; using UnityEngine;\n'+fragment(f/'lanternTown/LanternView.cs','namespace DnfPixel.Adventure','    public sealed partial class M4Game')+'}\n')
    include('Signal',fragment(f/'j52/SummonPose.cs','namespace DnfPixel.Adventure','        static Signal Order(')+'} }\n')
    include('QuayGuide',fragment(src/'Adventure/JournalRoute.cs','namespace DnfPixel.Adventure','    internal sealed partial class WorldDriver')+'}\n')
    rooms, = [s for s in (src/'Progression/EchoLedger.cs').read_text('utf8').splitlines() if 'string[] Rooms =' in s]
    blades, = [s for s in (src/'Combat/SwordForms.cs').read_text('utf8').splitlines() if 'const string Lift =' in s]
    include('Keys', 'namespace DnfPixel.Progression { class EchoLedger { '+rooms+' } }\nnamespace DnfPixel.Combat { class SwordForms { '+blades+' } }')
    lib = max((SDK/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    flags=['-nologo','-nostdlib+','-utf8output','-langversion:9','-target:exe','-out:Probe.dll','-nowarn:0649,0414,0169']
    compile_cs(case,flags+[f'-r:"{item}"' for item in sorted(lib.glob('*.dll'))],files,'probe')
    (case/'Probe.runtimeconfig.json').write_bytes(json.dumps({'runtimeOptions':{'tfm':'net8.0',
        'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}).encode())
    local = case/'DnfPixel'
    for pack in ('P35','P65','P66'):
        shutil.copytree(PREP/pack/'Mods',local/'Mods',dirs_exist_ok=True)
    for skin in ('06A','06B'):
        native = art/'P4/idle'/(skin+'.png')
        ident = 'probe-'+skin.lower()
        target = local/'Mods/Residents'/ident
        target.mkdir()
        frames = [f'f{i:02d}.png' for i in range(24)]
        (target/'resident.json').write_bytes(json.dumps(dict(schema=1,id=ident,name='试装',resident='guard',
             skin=skin,action='idle',basis=digest(native.read_bytes()),frames=frames)).encode())
        with Image.open(native) as image:
            r,g,b,a = image.split()
            sample = Image.merge('RGBA',(b,g,r,a))
            for i,frame in enumerate(frames):
                sample.crop((i*64,0,i*64+64,64)).save(target/frame)
    (local/'profiles').mkdir()
    for name in ('save.json','save.json.bak'):
        (local/'profiles'/name).write_bytes(b'{"synthetic":true}')
    original = stamp(local)
    log = subprocess.run(['dotnet','Probe.dll',art],cwd=case,check=True,stdout=subprocess.PIPE).stdout.replace(b'\r\n',b'\n')
    print(log.decode(),end='')
    (case/'replay.txt').write_bytes(log)
    need(original=={k:v for k,v in stamp(local).items() if not k.startswith('settings/')},'modified profile or pack')
    comparison(case,art)


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--probe',type=Path,help='reuse an already assembled P91 version 15 subset')
    args = ap.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,WORK)
    run = Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(run,flush=True)
    pins=inputs()
    (run/'inputs.sha256').write_bytes(pins)
    if (HERE/'inputs.sha256').exists():
        need((HERE/'inputs.sha256').read_bytes()==pins,'upstream drift')
    if args.probe:
        project = args.probe.resolve(strict=True)
        need(project.is_relative_to(WORK) and project.name=='Project',project)
    else:
        for version in (15,12,13,14):
            assembled = layer(run/str(version),version)
            if version==15:
                project = assembled
    recorder(run,project)
    need(inputs()==pins,'inputs changed while running')
    if not args.probe:
        outputs=['inputs.sha256','comparison.png','replay.txt',*(f'{v}/delta.sha256' for v in range(12,16))]
        hashes=encode({name:digest((run/name).read_bytes()) for name in outputs})
        (run/'evidence.sha256').write_bytes(hashes)
        if (HERE/'evidence.sha256').exists():
            need((HERE/'evidence.sha256').read_bytes()==hashes,'evidence changed')
        print('PASS P91',digest(hashes))
