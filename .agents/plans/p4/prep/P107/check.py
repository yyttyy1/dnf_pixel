"""C# 9 P80 modes + P94 + P107: replay original and light through input, HUD and TCP."""
import argparse
import hashlib
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from wire import HERE, RT, TMP, need, apply

PREP = HERE.parent
BASE = TMP/'p4-prep-p80/build-ad63cws_'
WORK = TMP/'p4-prep-p107'
DOTNET = Path(os.environ['ProgramFiles'])/'dotnet'
CSC = DOTNET/'sdk/8.0.408/Roslyn/bincore/csc.dll'
REFS = DOTNET/'packs/Microsoft.NETCore.App.Ref/8.0.15/ref/net8.0'
MANAGED = Path('D:/Unity/2022.3.62f3/Editor/Data/Managed/UnityEngine')
CONFIG = Path('Assets/Data/Campaign.json')


def digest(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def manifest(f): return {s[66:]:s[:64] for s in f.read_text('utf8').splitlines()}
def listing(items): return ''.join(v+'  '+k+'\n' for k,v in sorted(items.items())).encode()
def files(folder): return {p.relative_to(folder).as_posix():digest(p) for p in folder.rglob('*') if p.is_file()}


def inputs():
    paths = [TMP/'p4-j30/candidate.sha256', BASE/'candidate.sha256', BASE/'compile.rsp',
             PREP.parent/'next/J28/Validation/Controls.cs', PREP/'P13/Checks/RaidPilot.cs', PREP/'P16/Checks/RaidProfiles.cs']
    for name in ['P80/modes.py','P80/modes.sha256','P80/join.py','P80/mode-results.txt','P79/join.py','P81/join.py',
                 'P81/check.py','P81/Check.cs','P82/wire.py','P82/Check.cs','P82/matrix.csv','P82/hud.txt','P94/wire.py']:
        paths.append(PREP/name)
    for pack in ('P79','P81','P82','P94'):
        paths.extend((PREP/pack/'Runtime').glob('*.cs*'))
    return {f.relative_to(TMP.parent).as_posix():digest(f) for f in paths}


def build(case):
    project=case/'Project'
    need(digest(TMP/'p4-j30/candidate.sha256')=='ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c','J30')
    need(digest(BASE/'candidate.sha256')=='db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0','P80')
    need(digest(BASE/'compile.rsp')=='48c955e09b65af7d3431bb9edfbe5cef781a7add0e4d532e03ae1937b616034b','references')
    for name,sha in manifest(BASE/'candidate.sha256').items():
        if name!=CONFIG.as_posix() and not (name.startswith((RT.as_posix()+'/', 'Assets/Scripts/Characters/')) and name.endswith('.cs')):
            continue
        dest=project/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(BASE/'Project'/name,dest)
        need(digest(dest)==sha,name)
    modes=run_path(str(PREP/'P80/modes.py'))['apply'](project)
    need({p.relative_to(project).as_posix():digest(p) for p in modes}==manifest(PREP/'P80/modes.sha256'),'modes drift')
    # Keep an unmodified peer to exercise actual backward compatibility.
    shutil.copytree(project,case/'plain')
    run_path(str(PREP/'P94/wire.py'))['apply'](project)
    before=files(project)
    (case/'upstream.sha256').write_bytes(listing(before))
    collision=project/RT/'Eraser/ExpeditionMana.cs.meta'
    collision.write_bytes(b'occupied')
    try:
        apply(project)
    except ValueError as e:
        need('conflict:' in str(e),'unexpected refusal')
    else:
        raise ValueError('accepted collision')
    collision.unlink()
    need(files(project)==before,'partial install')
    changes=apply(project)
    after=files(project)
    try:
        apply(project)
    except ValueError:
        pass
    else:
        raise ValueError('duplicate')
    need(files(project)==after,'duplicate mutated source')
    apply(project,undo=True)
    need(files(project)==before,'rollback drift')
    apply(project)
    need(files(project)==after,'reapply drift')
    (case/'changes.sha256').write_bytes(listing({p.relative_to(project).as_posix():digest(p) for p in changes}))
    print('PASS P80 modes 25, P94 full, P107',len(changes),'files, conflict, duplicate and byte rollback',flush=True)
    return project


def replace(data,old,new):
    need(data.count(old)==1,old)
    return data.replace(old,new)


def fixture(case,project):
    sys.path.insert(0,str(PREP/'P81'))
    try:
        upstream=run_path(str(PREP/'P81/check.py'))
    finally:
        sys.path.pop(0)
    upstream['keyboard_fixture'](case,project/RT/'Input/UnityKeyboardAdapter.cs')
    hud=(project/RT/'Adventure/SoloAbilityHud.cs').read_text('utf8')
    hud=replace(hud,'public sealed partial class M4Game','internal sealed partial class Recorded')
    (case/'Recorded.cs').write_bytes(hud.encode())
    # Change only the fee oracle in P82. Both code paths still use the same physical
    # key, retry, replay, collision and profile assertions as its original matrix.
    solo=(PREP/'P82/Check.cs').read_text('utf8')
    solo=replace(solo,'mp-b.Mp==c.Service.Catalog.Config.Skill(id).mp','mp-b.Mp==Expected(id,c.Service.Catalog.Config.Skill(id).mp)')
    solo=replace(solo,'t.Mp>=config.Skill(id).mp','t.Mp>=Expected(id,config.Skill(id).mp)')
    solo=replace(solo,'mp-t.Mp==config.Skill(id).mp','mp-t.Mp==Expected(id,config.Skill(id).mp)')
    solo=replace(solo,'    static CombatConfig config;', '''    static CombatConfig config;
    static float Expected(string id,float original) => !ManaRules.Light ? original : id switch {
        "swordsman_whirlwind" or "summoner_drive" or "summoner_shelter" => 12,
        "swordsman_parry" => 4, "swordsman_skyfall" or "summoner_feather" => 16,
        "swordsman_edge_storm" => 22, "summoner_recall" => 0,
        "summoner_return_arc" or "swordsman_star_lift" => 8,
        "summoner_step_wall" or "swordsman_far_arc" => 10, _ => throw new Exception(id)
    };''')
    (case/'Solo.cs').write_bytes(solo.encode())
    # Controls.Config must precede the P81 partial type's Shared constructor.
    return [upstream['PROFILES'],upstream['PILOT'],case/'Controls.cs',PREP/'P81/Check.cs',HERE/'Check.cs',HERE/'Peer.cs',
            *(case/f for f in ('Keyboard.cs','Solo.cs','Recorded.cs'))]


def execute(case,*args):
    env=dict(os.environ,LOCALAPPDATA=str(case),APPDATA=str(case),DOTNET_CLI_HOME=str(case),TEMP=str(case),TMP=str(case),
             DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_NOLOGO='1')
    result=subprocess.run(['dotnet',*args],cwd=case,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
    text=result.stdout.decode('utf8','replace').replace('\r\n','\n')
    if result.returncode:
        print(text,flush=True)
        result.check_returncode()
    return text


def compile_case(case,project,mode,extras):
    folder=case/mode
    folder.mkdir(exist_ok=True)
    light=mode in ('light','changed')
    sources=sorted(project.rglob('*.cs'))
    if mode=='changed':
        # Deliberately perturb one admitted command, keeping the same build label.
        rule=project/RT/'Combat/ManaRules.cs'
        variant=folder/'ManaRules.cs'
        variant.write_bytes(replace(rule.read_text('utf8'),'"summoner_step_wall" => 10','"summoner_step_wall" => 11').encode())
        sources[sources.index(rule)]=variant
    if mode in ('original','light'):
        flags=[s for s in (BASE/'compile.rsp').read_text('utf8').splitlines() if not s.endswith('.cs"')]
        if light: flags.append('-define:P94_LIGHT')
        flags.extend('"'+f.as_posix()+'"' for f in sources if f.is_relative_to(project/RT))
        (folder/'full.rsp').write_bytes('\n'.join(flags).encode())
        result=execute(folder,CSC,'/noconfig','@full.rsp')
        print('PASS library',mode,len([p for p in sources if p.is_relative_to(project/RT)]),'sources',result.count('CS0169'),'CS0169',flush=True)
    if mode=='old':
        out='/target:library'
        sources.append(HERE/'Peer.cs')
        sources.append(PREP/'P16/Checks/RaidProfiles.cs')
    else:
        out='/target:exe\n/main:Harness'
        sources.remove(project/RT/'Input/UnityKeyboardAdapter.cs')
        sources.extend(extras)
    opts=['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9',out,'/out:'+mode+'.dll']
    if light: opts.append('/define:P94_LIGHT')
    opts.extend(f'/r:"{p}"' for p in sorted(REFS.glob('*.dll'))+sorted(MANAGED.glob('*.dll')))
    (folder/'check.rsp').write_text('\n'.join(opts+[f'"{p}"' for p in sources]),encoding='utf-8-sig')
    (folder/(mode+'.runtimeconfig.json')).write_bytes(b'{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}')
    execute(folder,CSC,'/noconfig','@check.rsp')
    for target in (folder/'Project'/CONFIG,folder/CONFIG):
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(project/CONFIG,target)
    return folder


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,'work path')
    case=Path(tempfile.mkdtemp(prefix='verify-',dir=WORK))
    print(case,flush=True)
    pin=inputs()
    if not args.record: need(pin==manifest(HERE/'evidence/inputs.sha256'),'input drift')
    (case/'inputs.sha256').write_bytes(listing(pin))
    project=build(case)
    frozen=files(project)
    extra=fixture(case,project)
    report=''
    evidence=['inputs.sha256','upstream.sha256','changes.sha256','results.txt']
    for name in ('original','light'):
        folder=compile_case(case,project,name,extra)
        log=execute(folder,name+'.dll','solo')
        if name=='original':
            log+=execute(folder,name+'.dll','pair')
            need(log.encode()==(PREP/'P80/mode-results.txt').read_bytes(),'P80 modes replay drift')
            for f in ('matrix.csv','hud.txt'):
                need(digest(folder/f)==digest(PREP/'P82'/f),'original drift: '+f)
        else:
            need('挑星  可用 · 8 蓝' in (folder/'hud.txt').read_text('utf8') and
                 '远岫  可用 · 10 蓝' in (folder/'hud.txt').read_text('utf8'),'solo cost rendering')
        log+=execute(folder,name+'.dll','probe')
        print(name,log,flush=True)
        report+=name+'\n'+log
        for f in ('matrix.csv','hud.txt','thresholds.csv'):
            evidence.append(name+'-'+f)
            shutil.copyfile(folder/f,case/evidence[-1])
    compile_case(case,case/'plain','old',extra)
    compile_case(case,project,'changed',extra)
    for me,other,label,why in [('original','old','normal','joined'),('light','old','normal','版本'),
                               ('light','original','shared','规则表'),('light','changed','normal','规则表')]:
        log=execute(case/me,me+'.dll','compare',me+'-'+other,case/other/(other+'.dll'),label,why)
        print(log,end='',flush=True)
        report+=log
    (case/'results.txt').write_bytes(report.encode())
    need(pin==inputs() and files(project)==frozen,'inputs changed during replay')
    for name in evidence:
        target=HERE/'evidence'/name
        if args.record:
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(case/name,target)
        else:
            need(digest(case/name)==digest(target),'drift: '+name)
    print('PASS P107',digest(case/'results.txt'))


if __name__=='__main__': main()
