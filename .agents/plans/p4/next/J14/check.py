"""Apply the two local diffs in a private copy, validate assets, then compile and probe."""
import argparse, hashlib, json, os, re, shutil, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageOps

HERE=Path(__file__).resolve().parent
TMP=HERE.parents[3]/'tmp'
BASE=TMP/'p4-j07/Project'
TEMP=TMP/'p4-j14'
RUNTIME=Path('Assets/Campaign/Runtime')
UNITY=Path('D:/Unity/2022.3.62f3/Editor/Data')
PIN='61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f'
def data(path): return path.read_text(encoding='utf-8-sig')
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def prepare(candidate):
    TEMP.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(dir=TEMP,prefix='checks-'))
    src=candidate or BASE
    if not candidate:
        manifest=BASE.parent/'built-input.sha256'
        assert digest(manifest)==PIN
        sums={r[66:]:r[:64] for r in data(manifest).splitlines()}
    for p in (src/'Assets').rglob('*'):
        if not p.is_file(): continue
        rel=p.relative_to(src);key=rel.as_posix()
        if not (p.suffix=='.cs' or key.startswith(('Assets/Data/Campaign.json','Assets/Resources/P4/forge/',
            'Assets/Resources/CampaignSounds/','Assets/Art/Characters/', 'Assets/Resources/P4/j14/'))):continue
        if not candidate: assert digest(p)==sums[key],key
        dest=work/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
    (work/'Config').mkdir()
    shutil.copyfile(src/'Config/Animation.csv',work/'Config/Animation.csv')
    if not candidate:
        shutil.copytree(HERE/'Assets',work/'Assets',dirs_exist_ok=True)
        for patch in ('J14.patch','LegacyLabels.patch'):
            # git apply outside a repo must not infer a prefix from the enclosing workspace.
            subprocess.run(['git','apply','--no-index','--whitespace=error',str(HERE/patch)],cwd=work,check=True)
    return work

def validate(root):
    a=root/'Assets';config=json.loads(data(a/'Data/Campaign.json'))
    keys=[f for row in config['animations'] for f in row['frames']]
    assert len(keys)==32 and len(set(keys))==32
    all_png=list((a/'Art/Characters').rglob('*.png'))
    for key in keys:
        p,=[p for p in all_png if p.stem==key]
        im=Image.open(p); assert im.mode=='RGBA' and im.getbbox(),key
    assert len({digest(p) for p in all_png if p.stem in keys and 'idle' not in p.stem})==28
    print('Named frames 32/32 (28 indexed gameplay poses); legacy placeholder labels:',data(root/'Config/Animation.csv').count('占位'))
    icons=Image.open(a/'Resources/P4/forge/items.png'); assert icons.size==(192,96)
    ids=re.findall('"([a-z_]+)"',data(root/RUNTIME/'Features/j14/ItemIcons.cs'))
    assert len(ids)==31 and set(ids)=={row['id'] for row in config['items']}
    tiles=set()
    for i,item in enumerate(ids):
        x=i%8*24;y=i//8*24
        tile=icons.crop((x,y,x+24,y+24));assert tile.getbbox(),item
        tiles.add(tile.tobytes())
    assert len(tiles)==31
    print('Distinct mapped item icons:',len(tiles),'equipment:',sum(row['kind']=='equipment' for row in config['items']))
    atlas=a/'Resources/P4/j14'; clips=json.loads(data(atlas/'motions.json'))['clips']
    assert len(clips)==12 and sum(len(m['ms']) for m in clips)==63
    for look in ('base','sleeve','sword','both'):
        sheet=Image.open(atlas/(look+'.png'));assert sheet.size==(2016,2046) and sheet.mode=='RGBA'
        for i in range(63):
            x=i%6*336;y=i//6*186;img=sheet.crop((x,y,x+336,y+186))
            l,t,r,b=img.getbbox();assert 0<l<100<r<336 and 0<t<150<b<186
            mirror=ImageOps.mirror(img);assert mirror.getbbox()==(336-r,t,336-l,b)
            assert (l-100)==-(mirror.getbbox()[2]-236)
    print('4 outfits x 63 cells x 2 facings, whole-pixel foot pivot and clear atlas borders')
    hero=data(root/RUNTIME/'Features/hero/BattleHeroArt.cs')
    view=data(root/RUNTIME/'Adventure/CombatSliceView.cs')
    simulation=data(root/RUNTIME/'Combat/BattleSimulation.cs')
    hud=data(root/RUNTIME/'Adventure/CampaignHud.cs')
    front=int(re.search(r'Front = (\d+)',simulation)[1]);height=int(re.search(r'Height = (\d+)',simulation)[1])
    assert 'hero.flipX = battle.Facing < 0;' in hero and 'UnlockedFrame(battle)' in hero
    assert 'Mathf.RoundToInt(battle.Y) * 3 + 2' in hero
    order=int(re.search(r'Edge = Layer\("Locked attack outline", null, (\d+)\)',view)[1])
    assert order>front*3+2 and 'view.Edge.enabled = view.Warning.enabled;' in view
    assert 'view.Edge.transform.position = view.Warning.transform.position' in view
    assert 'Panel(22,634,1236,36)' in hud and front*720/height < 634
    print(f'Layer check: lock outline {order} above hero max {front*3+2}, front row {front*720/height:.1f} above skill bar 634')
    bank=data(root/RUNTIME/'Adventure/SoundBank.cs')
    alarms=dict(re.findall(r'\("Warning", "(\w+)"\) => "(\w+)"',bank))
    assert {r['id'] for r in config['enemyAttacks']}|{'court_echo','mine_vent'}<=set(alarms)
    for name in set(alarms.values()): assert (a/f'Resources/CampaignSounds/{name}.wav').is_file(), name
    print('Warning mappings:',len(alarms),'audio resources:',len(set(alarms.values())))

def compile_probe(work):
    api=UNITY/'UnityReferenceAssemblies/unity-4.8-api';engine=UNITY/'Managed/UnityEngine'
    sources=[*sorted((work/RUNTIME).rglob('*.cs')),*sorted((work/'Assets/Scripts/Characters').rglob('*.cs'))]
    refs=[api/(name+'.dll') for name in ['mscorlib','System','System.Core','System.Web.Extensions','System.Runtime.Serialization','System.Xml','System.Data','Facades/netstandard']]
    refs.extend(engine.glob('*.dll'))
    args=['/noconfig','/nostdlib+','/nologo','/langversion:9','/warn:4','/nowarn:0649,0414','/target:exe','/out:Probe.exe']
    args.extend('/reference:'+str(r) for r in refs)
    args.extend(map(str,sources));args.append(str(HERE/'Probe.cs'))
    run=[str(UNITY/'NetCoreRuntime/dotnet.exe'),str(UNITY/'DotNetSdkRoslyn/csc.dll')]
    subprocess.run(run+args,cwd=work,check=True)
    print('Roslyn C# 9: Runtime and Characters compiled,',len(sources),'files')
    env=dict(os.environ,MONO_PATH=str(engine))
    subprocess.run([str(UNITY/'MonoBleedingEdge/bin/mono.exe'),'Probe.exe'],cwd=work,env=env,check=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--candidate',type=Path)
    work=prepare(parser.parse_args().candidate)
    print('Private work:',work)
    validate(work);compile_probe(work)
