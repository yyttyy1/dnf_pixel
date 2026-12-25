"""Replay delivered fixtures using the merged runtime and private test files only."""
from run import *
import tempfile
from concurrent.futures import ThreadPoolExecutor

def read(p): return p.read_text('utf-8-sig')
def fragment(path,start,stop):
    txt=read(path)
    return txt[txt.index(start):txt.index(stop,txt.index(start)+len(start))]

def program(name,run):
    src=PROJECT/'Assets/Scripts'
    res=PROJECT/'Assets/Resources/TownV02'
    assets=PROJECT/'Assets'
    config=assets/'Data/CombatConfig.json'
    view=src/'Adventure/CombatSliceView.cs'
    package=M4/('play-town-actions' if name=='town' else f'play-{name}-cues')
    def output(n,data): write(run/n,data.encode() if isinstance(data,str) else data)
    if name=='town':
        nav=M4/'play-town-nav'
        toolkit={'__name__':'nav_fixtures'}
        code=read(nav/'verify.py').replace('from apply import AGENTS, HERE, NAV, OWN, TMP, TOWN, install, read_v02, red_masks','')
        exec(code,toolkit)
        navdir=ROOT/'.agents/art/maps/dusk-town-rework-v1/production-a/nav-v02'
        paths=[]
        for state in ['broken','repaired']:
            buf=(res/f'{state}.bytes').read_bytes()
            output(state+'.bytes',buf)
            paths.extend(toolkit['routes'](buf,state,json.loads((navdir/'nav.json').read_bytes()),json.loads((navdir/'validation.json').read_bytes())))
        output('routes.txt',''.join(' '.join(map(str,r))+'\n' for r in paths))
        code=read(package/'TownProbe.cs').replace('    void Regional()',read(HERE/'Visit.part')+'\n    void Regional()').replace('probe.ChapterOne();','probe.ChapterOne(); probe.VisitTown();')
        output('TownProbe.cs',code)
        script=read(HERE/'verify.ps1')
        return "$ErrorActionPreference='Stop'\n"+f"$probe=Get-Item '{run}'\n$assets='{assets}'\n$m4='{M4}'\n"+script[script.index('$paths = @('):script.index("    if ($Suite -eq 'campaign')")]+'''    Get-Item "$probe/TownProbe.cs"
)
Add-Type -Path $paths.FullName -CompilerOptions '/nowarn:0649'
$route=(Get-Content -Raw -Encoding UTF8 "$m4/journey/report.json" | ConvertFrom-Json).runs[0]
[TownProbe]::Run($probe.FullName,"$assets/Data/CombatConfig.json",$route.operations)'''
    if name=='trial':
        hud=read(src/'Adventure/CampaignHud.cs')
        methods=hud[hud.index('        void ResultMenu()'):hud.index('\n    }\n}',hud.index('        void FightHud()'))]
        output('Headless.cs',read(package/'Headless.cs.in').replace('// ACTIONS',methods))
        probe=read(M4/'unity-join/Probe.cs').split('        Prepare("ENDGAME_TRIAL");')[0]
        output('Journey.cs',probe+'        Prepare("ENDGAME_TRIAL");\n        TrialCueProbe.Run(folder, config, game, router, controls);\n    }\n}\n')
        body=fragment(M4/'solo-trial/TrialChecks.cs','        static CombatCommand X()', '        static string Replay(')
        output('TrialInputs.cs',read(M4/'trial-gate/TrialInputs.cs.in').replace('// INPUTS',body))
        script=read(package/'verify.ps1')
        return "$ErrorActionPreference='Stop'\n"+f"$run=Get-Item '{run}'\n$scripts='{src}'\n$m4='{M4}'\n"+script[script.index('$paths = @('):].replace("'CampaignTables'","'CampaignTables','CampaignTown','TownWalkV02','TownMotion','WorldDriver'").replace('$PSScriptRoot',package.as_posix()).replace('$run/config.json',config.as_posix())
    output('CombatConfig.json',config.read_bytes())
    if name=='mine':
        for n in ['tapes.txt','MineTests.cs']: output(n,(M4/'combat-c2'/n).read_bytes())
        text=read(package/'verify.py')
        env={}
        exec(fragment(package/'verify.py','def once(','def digest(')+text[text.index('def replay('):text.index('if __name__')],env)
        env['replay'](run,view)
        return read(package/'tests/Replay.ps1').replace('Project/Assets/Scripts',src.as_posix()).replace('$PSScriptRoot',(package/'tests').as_posix()).replace('Project/Assets/Data/','')
    if name=='court':
        env={'HERE':package}
        exec(fragment(package/'verify.py','def fixtures(', 'if __name__'),env)
        env['fixtures'](run,src)
        script=read(package/'verify.ps1')
        return "$ErrorActionPreference='Stop'\n"+f"$Run='{run}'\n$scripts='{src}'\n"+script[script.index('$inputs = @('):].replace('$PSScriptRoot',f"'{package}'")
    if name=='rift':
        pos=fragment(view,'public static Vector3 Position(', 'public void Draw(')
        output('Position.cs','using UnityEngine; using DnfPixel.Combat; namespace DnfPixel.Adventure { class CombatSliceView { const int PixelsPerUnit = 32; '+pos+'}}')
        for f in ['Sink','Replay']: output(f+'.cs',read(package/(f+'.cs.in')))
        return "$ErrorActionPreference='Stop'\n"+f'''$files=Get-ChildItem -File -Path Position.cs, Sink.cs, Replay.cs, '{src}/World/WorldDefinition.cs', '{src}/Combat/*.cs', '{src}/Adventure/RiftCues.cs'
Add-Type -Path $files.FullName
$opts=[System.Text.Json.JsonSerializerOptions]::new()
$opts.IncludeFields=$true
$config=[System.Text.Json.JsonSerializer]::Deserialize((Get-Content -Raw CombatConfig.json), [DnfPixel.Combat.CombatConfig], $opts)
[Replay]::Run($config)'''
    raise ValueError(name)

def probe(name):
    path=checked(Path(tempfile.mkdtemp(dir=WORK,prefix='probe-'+name+'-')))
    ps=path/'tests.ps1'
    write(ps,program(name,path).encode())
    log=checked(WORK/(name+'.log'))
    with log.open('wb') as out:
        print(path,file=out if False else sys.stdout,flush=True)
        r=subprocess.run(['pwsh','-NoProfile','-File',ps],env=dict(local_env(),TEMP=str(path),TMP=str(path)),cwd=path,stdout=out,stderr=subprocess.STDOUT,timeout=160)
    print(name,r.returncode,read(log)[-1200:],flush=True)
    return r.returncode

if __name__=='__main__':
    expected=json.loads(checked(WORK/'inputs.json').read_bytes())['files']
    for name,value in expected.items():
        if name.startswith('Assets/'): assert digest(checked(PROJECT/name).read_bytes())==value
    with ThreadPoolExecutor(2) as pool:
        sys.exit(int(any(list(pool.map(probe,sys.argv[1:] or ['town','trial','mine','rift','court'])))))
