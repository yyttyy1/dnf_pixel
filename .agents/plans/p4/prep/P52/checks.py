"""Use the P45 copy recipe and the existing J43 recorder. Only synthetic profiles."""
import json
import os
import runpy
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from PIL import Image, ImageChops
from apply_town import HERE, RT, TMP, apply, replace

PREP = HERE.parent
P45 = PREP/'P45'
P66 = PREP/'P66/Mods/Towns/jade-koi'
SRC = TMP/'p4-j26/Project'
WORK = TMP/'p4-prep-p52'
sys.path.insert(0, str(P45))
v = runpy.run_path(str(P45/'verify.py'))
merge = v['merge']
merge.WORK = WORK
read = merge.text


def inputs():
    base = TMP.parent
    next_dir = PREP.parent/'next'
    patterns = [
        'P30/Runtime/CampaignDataFolder.cs', 'P30/M4Game.patch', 'P33/Runtime/Features/wardrobe/SkinMod*.cs*',
        'P34/Runtime/**/*.cs', 'P34/apply.py', 'P34/cloth.py', 'P34/j26.json', 'P34/runtime.patch',
        'P45/Runtime/**/*.cs', 'P45/Cases.cs.in', 'P45/verify.py', 'P45/apply.py',
        'P46/Runtime/*.cs', 'P46/Join/*.cs', 'P46/apply.py', 'P46/Art/street.png', 'P46/Art/signs.png',
        'P47/Runtime/*.cs', 'P47/Art/masks.png', 'P51/Runtime/**/*.cs', 'P51/verify_packs.py', 'P51/apply.py',
        'P56/Runtime/Ferry*.cs', 'P56/apply.py', 'P57/wire.py', 'P57/Runtime/*.cs', 'P57/Integration/AdventureUpgrade.cs',
        'P62/atlas/06A.png', 'P63/Resources/TownV02/Festival/*.bytes', 'P66/Mods/Towns/jade-koi/*']
    files = [p for pattern in patterns for p in PREP.glob(pattern)]
    files += [next_dir/f for f in ('J43/run.py','J43/merge.py','J43/Recorder.cs.in','J43/Cases.cs.in',
              'J42/Checks/Check.cs.in','J40/Checks/Probe.cs','G05/Check.cs','J16/Checks/Check.cs','J16/Checks/run.py')]
    files += [SRC.parent/'candidate.sha256', SRC.parent/'compile.rsp', merge.base['REPLAY']/'inputs.sha256']
    return merge.manifest({f.relative_to(base).as_posix():merge.sha(f) for f in files})


def stage(case):
    project = v['stage'](case)
    v['upstream'](project)
    shutil.copytree(PREP/'P33/Runtime', project/RT, dirs_exist_ok=True)
    for package in ['P34', 'P51']:
        sys.path.insert(0, str(PREP/package))
        install = runpy.run_path(str(PREP/package/'apply.py'))['apply']
        if package == 'P51':
            shutil.copyfile(v['P62'], project/'Assets/Resources/P4/idle/06A.png')
            install(project, merge.sha(v['P62']))
        else: install(project)
        sys.path.pop(0)
    overlay = v['overlay']
    overlay.apply(project)
    out = apply(project)
    try: apply(project)
    except ValueError: pass
    else: raise AssertionError('reapplied')
    (case/'delta.sha256').write_bytes(merge.manifest({f.relative_to(project).as_posix():merge.sha(f) for f in out}))
    merge.compile_campaign(project)
    print('PASS P30 + P57 + P56 + P46/P47 + P33/P34 + P51 + P45 + P52', flush=True)
    return project


def probe(case):
    src = case/'Project'/RT/'Features'
    extras = [f.relative_to(src).as_posix()[:-3] for folder in ('lanternTown','side_adventures','townMods')
              for f in sorted((src/folder).glob('*.cs')) if f.name != 'AdventureUpgrade.cs']
    extras += ['wardrobe/SkinMod'+s for s in ('Manifest','Files','Png')]
    extras += ['residents/'+f.stem for f in sorted((src/'residents').glob('ResidentMod*.cs'))]
    # Probe only: use explicit, private data roots. Source compiled above has production defaults.
    for name, before, after in [('townMods/TownModView.cs','new TownModStore(Bytes("town_base"))',
                                 'new TownModStore(Bytes("town_base"), PathForMods())'),
                                ('residents/ResidentModView.cs','new ResidentModStore()', 'new ResidentModStore("synthetic")')]:
        merge.put(case/Path(name).name,replace(read(src/name),before,after))
    j43 = v['J43']
    runner = replace(read(j43/'run.py'), 'forge/ForgeBook',
                     'forge/ForgeBook j52/SummonPose j52/SignalTable hero/BattleHeroPose '+' '.join(extras))
    runner = replace(runner, 'QuayHud TownAtlas', 'QuayHud TownAtlas '+' '.join(f.stem for f in sorted((src.parent/'Adventure').glob('*.cs')) if f.stem.startswith(('Ferry','Lantern')) and f.stem!='LanternAppearance'))
    runner = replace(runner, "suite=suite.replace('J42 PASS','J43 PASS')", "suite=suite.replace('J42 PASS','P52 PASS').replace('run.GateTests(); run.Battles(); run.More(); DecorProbe.Verify();','run.CheckScenery();')")
    runner = replace(runner,"    (case/'compiled.sha256')", "    files=[case/f.name if f.name in ('TownModView.cs','ResidentModView.cs') else f for f in files]\n    (case/'compiled.sha256')")
    runner = replace(runner, "    put(case/'Check.cs', h+suite)", '''    h = 'using DnfPixel.SideAdventures;\\nusing DnfPixel.LanternWalk;\\n'+h
    h = h.replace('void SyncPanel() => throw new Exception("Unexpected panel");','void SyncPanel() => tab=world.Panel;')
    put(case/'Check.cs', h+suite)''')
    merge.put(case/'probe.py',runner)
    helpers = read(P45/'Cases.cs.in')
    helpers = helpers[helpers.index('        void LanternHost()'):helpers.index('        void Board()')]
    merge.put(case/'Cases.cs.in',read(j43/'Cases.cs.in')+'\n'+helpers+'\n'+read(HERE/'Cases.cs.in'))
    rec = replace(read(j43/'Recorder.cs.in'), 'bool Button(int x,int y,int w,string s,bool on=false){captions.Add(s); return false;}',
        'string click; bool Button(int x,int y,int w,string s,bool on=false){captions.Add(s); return click!=null && s.Contains(click);}')
    rec = replace(rec, 'public bool LoadImage(byte[] b,bool ro=true)', '''
        public static int Live, Fail;
        public void LoadRawTextureData(byte[] b) {
            if (--Fail==0) throw new IOException("upload failure");
            if(b.Length!=width*height*4) throw new Exception("invalid upload");
            name="townMod:"+Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(b)); Live++;
        }
        public void Apply(bool m,bool r){ if(m || !r) throw new Exception("texture flags"); }
        public bool LoadImage(byte[] b,bool ro=true)''')
    rec = replace(rec,'if(o!=null) o.dead=true;', 'if(o && o.name?.StartsWith("townMod:")==true) Texture2D.Live--; if(o!=null) o.dead=true;')
    rec += '\nnamespace DnfPixel.Adventure { internal sealed partial class TownCanvas { static string PathForMods()=>Path.GetFullPath("synthetic"); } }\n'
    merge.put(case/'Recorder.cs.in', rec)
    suite = runpy.run_path(str(case/'probe.py'))['probe']
    suite.__globals__['HERE'] = case
    suite(case)


def bad_packs(case, compile_loader, mono):
    sandbox = case/'loader'
    sandbox.mkdir()
    game_map = compile_loader(sandbox, [HERE/'BadPacks.cs'])
    blocked = sandbox/'mixed/Mods/Towns'
    shutil.copytree(P66, blocked/'jade-koi')
    def variant(tag, change=None, **fields):
        folder = blocked/tag
        folder.mkdir()
        root = json.loads((P66/'town.json').read_bytes())
        root['patches'] = [root['patches'][0]]
        root['id'] = tag
        if change: root['patches'][0].update(change)
        root.update(fields)
        (folder/'town.json').write_text(json.dumps(root), 'utf8')
        shutil.copyfile(P66/'roof.png',folder/'roof.png')
        return folder
    for i, fields in enumerate([dict(schema=2),dict(schema=True),dict(schema=1.0),dict(name='<b>'),dict(name='去\n路'),
                               dict(id='bad'),dict(script='a'),dict(basis='0'*64),dict(patches=[]),dict(patches=None),
                               dict(patches=[{'slot':'roof','file':'roof.png'}]*2),dict(active=True),dict(door='gate')]):
        variant('fields'+str(i), **fields)
    for i, slot in enumerate(('base','clock','bridge','south_ring','lamp_gate_on','quay','echo_road','chapter','npc','Roof')):
        variant('slot'+str(i), dict(slot=slot))
    for i, change in enumerate([dict(x=680),dict(alpha=1),dict(y=120),dict(file='../roof.png'),dict(file='C:/roof.png'),
                                dict(file='sign.png'),dict(file='roof.PNG'),dict(file='https://example.invalid/roof.png')]):
        variant('patch'+str(i),change)
    for i, data in enumerate([b'not json',b'\xff',b' '*32769,b'{"schema":1,"schema":1}']):
        (variant('json'+str(i))/'town.json').write_bytes(data)
    for i, data in enumerate([b'not png', (P66/'roof.png').read_bytes()[:-1], bytes(1048577)]):
        (variant('png'+str(i))/'roof.png').write_bytes(data)
    for i, png in enumerate([Image.new('RGBA',(64,32)),Image.new('RGBA',(32,64),'red'),Image.new('RGB',(64,32),'blue')]):
        png.save(variant('image'+str(i))/'roof.png')
    (variant('extras')/'code.js').write_bytes(b'')
    (variant('nested')/'sub').mkdir()
    os.link(variant('linked')/'roof.png', sandbox/'hardlink.png')
    folder=variant('symbolic')
    (folder/'roof.png').rename(sandbox/'outside.png')
    (folder/'roof.png').symlink_to(sandbox/'outside.png')
    for i in range(65): (sandbox/f'many/Mods/Towns/pack{i}').mkdir(parents=True)
    subprocess.run([mono, 'Check.exe',game_map,str(len(list(blocked.iterdir()))-1)],cwd=sandbox,check=True)


def run(case, compile_loader, mono):
    pins = inputs()
    (case/'inputs.sha256').write_bytes(pins)
    if (HERE/'inputs.sha256').exists() and (HERE/'inputs.sha256').read_bytes().replace(b'\r\n',b'\n')!=pins:
        raise ValueError('Upstream changed; compare the two inputs.sha256 files and review before reuse.')
    bad_packs(case, compile_loader, mono)
    project = stage(case)
    before = {p:merge.sha(p) for p in (project/RT).rglob('*.cs')}
    shutil.copytree(P66, case/'synthetic/Mods/Towns/jade-koi')
    slots = json.loads((HERE/'slots.json').read_bytes())['slots']
    rows = []
    for slot in slots:
        png = Image.open(P66/(slot['slot']+'.png')).convert('RGBA')
        digest = sha256(png.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()).hexdigest().upper()
        rows.append(f"{slot['slot']} {slot['x']} {slot['y']} townMod:{digest}")
    merge.put(case/'tiles.txt', '\n'.join(rows))
    imagery(project, slots, case)
    probe(case)
    assert all(merge.sha(p)==digest for p,digest in before.items())
    assert inputs()==pins
    print('PASS immutable staged runtime and isolated recorder roots')


def imagery(project, slots, case):
    resources = project/'Assets/Resources/TownV02'
    base = Image.open(resources/'town_base.bytes').convert('RGBA')
    assert base.size == (1536,864)
    blocked = [p for p in sorted(resources.glob('town_*.bytes')) if p.stem!='town_base']
    blocked += sorted((resources/'Festival').glob('*.bytes'))
    assert len(blocked)==9
    box = lambda s:(s['x'],s['y'],s['x']+64,s['y']+32)
    for f in blocked:
        layer = Image.open(f)
        assert layer.size==base.size and layer.mode=='RGBA' and layer.getchannel('A').getbbox()
        assert all(not layer.crop(box(s)).getchannel('A').getbbox() for s in slots), f
    preview = Image.new('RGB',(4*240+5*12,3*120+4*12),'#211f2b')
    for i,name in enumerate(('original','off','active')):
        screen=base.copy()
        for j,s in enumerate(slots):
            if i==2 or i==1 and s['slot']!='festival':
                screen.alpha_composite(Image.open(P66/(s['slot']+'.png')), (s['x'],s['y']))
            crop = screen.crop((s['x']-8,s['y']-4,s['x']+72,s['y']+36))
            preview.paste(crop.resize((240,120),Image.Resampling.NEAREST), (12+j*252,12+i*132))
        diff=ImageChops.difference(screen.convert('RGB'),base.convert('RGB'))
        for s in slots:
            assert bool(diff.crop(box(s)).getbbox())==(i==2 or i==1 and s['slot']!='festival')
            diff.paste((0,0,0),box(s))
        assert diff.getbbox() is None
    preview.save(case/'comparison.png')
    print('PASS four slots: zero intersection with seven state layers and both P63 lamps; no changed RGB outside allowed rectangles', flush=True)
