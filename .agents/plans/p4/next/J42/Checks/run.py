from pathlib import Path
import sys, runpy, tempfile, os, subprocess, shutil
from PIL import Image

HERE=Path(__file__).resolve().parent
PACK=HERE.parent
NEXT=PACK.parent
J16=NEXT/'J16/Checks'
J41=NEXT/'J41/render'
base=runpy.run_path(str(J16/'run.py'))
patch=runpy.run_path(str(PACK/'apply.py'))
Temp=base['TEMP']/'p4-j42'
Temp.mkdir(exist_ok=True)
editor=Path('D:/Unity/2022.3.62f3/Editor/Data')


def prepare():
    case=Path(tempfile.mkdtemp(prefix='test-',dir=Temp))
    print('CASE',case,flush=True)
    project=case/'Project'
    mirror=base['fingerprint'](base['J16'],project)
    if base['digest'](mirror) != 'f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60':
        raise ValueError(base['digest'](mirror))
    if base['fingerprint'](project)!=mirror: raise ValueError('mirror')
    print('verified J16',len(mirror.splitlines()),base['digest'](mirror),flush=True)
    (case/'source.sha256').write_bytes(mirror)
    base['fixtures'](case)
    return case


def fixture(case):
    render=case/'fixture'
    render.mkdir()
    shutil.copyfile(J41/'bell_quay_objects.json',render/'bell_quay_objects.json')
    for name in ['base','foreground','state','state_b']:
        Image.new('RGBA',(640,360),(1,2,3,255)).save(render/('bell_quay_'+name+'.png'))
    (render/'bell_quay_walkmask.bytes').write_bytes(bytes([255])*(640*360))
    return render


def execute(case, name, *args):
    env=dict(os.environ,TEMP=str(case),TMP=str(case))
    with (case/(name+'.log')).open('wb') as output:
        result=subprocess.run(args,cwd=case,env=env,stdout=output,stderr=subprocess.STDOUT)
    raw=(case/(name+'.log')).read_bytes()
    try: text=raw.decode('utf-8-sig')
    except UnicodeDecodeError: text=raw.decode('gb18030',errors='replace')
    print(text[:2700],flush=True)
    result.check_returncode()


def compile_campaign(case):
    project=case/'Project'
    inputs=sorted((project/patch['RUNTIME']).rglob('*.cs'))
    args=['-utf8output']+[a for a in (base['J16'].parent/'compile.rsp').read_text(encoding='utf-8-sig').splitlines() if a.startswith('-')]
    args.extend(f'"{p.as_posix()}"' for p in inputs)
    (case/'compile.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    execute(case,'compile',editor/'NetCoreRuntime/dotnet.exe',editor/'DotNetSdkRoslyn/csc.dll','-noconfig','@compile.rsp')
    print('C# 9 sources:', len(inputs),flush=True)


def checks(case):
    template=(J16/'rules.ps1').read_text(encoding='utf-8-sig')
    template=template[:template.index('$route =')].replace('p4-j16-checks','p4-j42').replace("'WorldDriver',","'WorldDriver','QuayWalk','QuayTravel',")
    (case/'rules.ps1').write_text(template+'[DnfPixel.Adventure.M4Game]::Verify()\n',encoding='utf-8')
    g05=(NEXT/'G05/Check.cs').read_text(encoding='utf-8-sig')
    j16=(J16/'Check.cs').read_text(encoding='utf-8-sig')
    header=j16[:j16.index('        string[] operations;')].replace('internal static InputKey Down;', 'internal static InputKey Down,Held;').replace('=> key == InputKey.LeftArrow','=> key == Held ? key != InputKey.None : key == InputKey.LeftArrow')
    header=header.replace('using M4.SoloTrial;', 'using M4.SoloTrial;\nusing static DnfPixel.Adventure.CampaignTables;')
    body=(HERE/'Check.cs.in').read_text(encoding='utf-8-sig')
    body=body.replace('// INPUT',g05[g05.index('    static CombatCommand Input('):g05.index('    static CombatCommand Counter(')])
    body=body.replace('// QUALIFIED',g05[g05.index('        Must(game.Service.TryCommitAtomic'):g05.index('        Load();\n        Must(game.CanEcho')])
    (case/'Check.cs').write_text(header+body,encoding='utf-8')
    execute(case,'rules','pwsh','-NoProfile','-NonInteractive','-File',case/'rules.ps1')

def verify_images(project):
    root=project/patch['RESOURCE']
    for name in ['base','foreground','state','state_b']:
        with Image.open(root/('bell_quay_'+name+'.bytes')) as image:
            if image.size!=(640,360) or image.format!='PNG': raise ValueError(name)
            image.verify()
    print('Map dimensions and PNG integrity OK',flush=True)


def stack(case):
    # J23 has its own protected baseline. Exercise the J22 and J40 neighbours on J16 only.
    project=case/'Project'
    subprocess.run(['git','apply','--no-index',NEXT/'J22/J22.patch'],cwd=project,
                   env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(Temp)),check=True)
    runpy.run_path(str(NEXT/'J40/apply.py'))['apply'](project)


if __name__ == '__main__':
    case=prepare()
    if '--prepare' not in sys.argv:
        render=fixture(case) if '--fixture' in sys.argv else J41
        print('maps:',render,flush=True)
        if '--stack' in sys.argv: stack(case)
        files=patch['apply'](case/'Project',render)
        (case/'changes.sha256').write_bytes(base['manifest']({p.relative_to(case/'Project').as_posix():base['digest'](raw) for p,raw in files.items()}))
        verify_images(case/'Project')
        compile_campaign(case)
        checks(case)
        (case/'result.sha256').write_bytes(base['fingerprint'](case/'Project'))
        print('PASS',case)
