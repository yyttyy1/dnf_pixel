"""Replay P98 in a disposable, pinned J30+P80 copy with real input, book and battle code."""
from pathlib import Path
from hashlib import sha256
from runpy import run_path
from tempfile import mkdtemp
import argparse, shutil, os, subprocess

HERE = Path(__file__).resolve().parent
PREP = HERE.parent
TMP = HERE.parents[3]/'tmp'
WORK = TMP/'p4-prep-p98'
J30 = TMP/'p4-j30'
P80 = TMP/'p4-prep-p80/build-ad63cws_'
P80_PIN = 'db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0'
RT = Path('Assets/Campaign/Runtime')
BUILD = PREP.parent/'next/G08/check.py'
PIN = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def stage(p, base):
    if digest(J30/'candidate.sha256') != PIN:
        raise ValueError('J30 input drift')
    if digest(P80/'candidate.sha256') != P80_PIN:
        raise ValueError('P80 input drift')
    manifest={name:h for h,name in (row.split('  ',1) for row in (P80/'candidate.sha256').read_text('utf8').splitlines())}
    if not base: base=P80/'Project'
    if not (base.is_relative_to(WORK) or base==P80/'Project') or base.resolve(strict=True) != base:
        raise ValueError('Use a private P80 copy')
    print('P80 base:', base, flush=True)
    for src in [*(base/RT).rglob('*.cs'), *(base/'Assets/Scripts/Characters').rglob('*.cs'),
                base/'Assets/Data/Campaign.json',base/'Assets/Resources/P4/j52/summoner/page0.png.meta']:
        name = src.relative_to(base).as_posix()
        if digest(src)!=manifest[name]: raise ValueError('P80 source drift: '+name)
        target = p/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,target)
    data = PREP/'P96/skills.json'
    shutil.copyfile(data,p/'skills.json')
    deps = [BUILD,J30/'candidate.sha256',P80/'candidate.sha256',PREP/'P40/RecordedBook.cs',data]
    for package in ['P94','P99','P95','P97']:
        wire=PREP/package/'wire.py'
        deps.append(wire)
        run_path(str(wire))['apply'](p,**({'with_hud':'book'} if package=='P94' else {}))
    for name in ('hart','chorus'):
        png=PREP/f'P97/art/{name}.png'
        deps.append(png)
    inputs = ''.join(f'{digest(f)}  {f.relative_to(HERE.parents[3]).as_posix()}\n' for f in deps)
    inputs += ''.join(f'{digest(f)}  Project/{f.relative_to(p).as_posix()}\n' for f in sorted((p/'Assets').rglob('*')) if f.is_file())
    (p/'inputs.sha256').write_bytes(inputs.encode())
    # Compile the previous input reader in its own namespace to test downgrade compatibility.
    for name in ['InputActionCatalog','InputSettingsCodec','InputProfile','InputKey']:
        src = (p/RT/f'Input/{name}.cs').read_text('utf8')
        (p/f'Assets/Old{name}.cs').write_bytes(src.replace('namespace DnfPixel.Input','namespace Old').encode())
    wire = run_path(str(HERE/'wire.py'))['apply']
    changed = wire(p)
    snapshot = lambda: ''.join(f'{digest(f)}  {f.relative_to(p).as_posix()}\n' for f in sorted(changed))
    after = snapshot()
    try: wire(p)
    except ValueError: pass
    else: raise AssertionError('duplicate install succeeded')
    if after != snapshot(): raise AssertionError('failed preflight changed files')
    (p/'changes.sha256').write_bytes(after.encode())
    # Recompile the same panel code on a headless canvas. Only the keyboard boundary is
    # replaced for running the real InputRouter, CampaignControls.Frame and combat clock.
    for name in ['SkillBookHud','SummonBar','ChorusHud']:
        src=(p/RT/f'Adventure/{name}.cs').read_text('utf8')
        (p/f'Assets/Recorded{name}.cs').write_bytes(src.replace('public sealed partial class M4Game',
                                                               'internal sealed partial class RecordedBook').encode())
    probe=(PREP/'P40/RecordedBook.cs').read_text('utf8')
    (p/'Assets/RecordedBook.cs').write_bytes(probe.encode())
    # Reuse the overlay's exact capture, conflict and cancellation handlers. The probe
    # substitutes the enclosing MonoBehaviour only; no Unity player or raw OS input.
    overlay=(p/RT/'Input/KeyBindingOverlay.cs').read_text('utf8')
    menu=(p/RT/'Input/MenuKeys.cs').read_text('utf8')
    def part(src,a,b):
        start=src.index(a)
        return src[start:src.index(b,start)]
    methods=part(overlay,'private InputActionId captureAction','public void Initialize(')
    methods+=part(overlay,'public void OpenSettings()', 'private void OnGUI()')
    methods+=part(overlay,'private void BeginCapture(', 'private void DrawConflict()')
    methods+=part(overlay,'private void ResolveConflict(', 'private GUIStyle Style(')
    methods+=part(menu,'readonly InputActionDefinition[] rows=', 'internal void Navigate()')
    (p/'Assets/RecordedBindings.cs').write_bytes(('''using System;
using System.Linq;
namespace DnfPixel.Input {
    internal sealed partial class RecordedBindings {
''' + methods + '\n}}').encode())
    adapter=p/RT/'Input/UnityKeyboardAdapter.cs'
    src=adapter.read_text('utf8')
    for edge,method in [('Down','GetKeyDown'),('Held','GetKey')]:
        before=f'UnityEngine.Input.{method}(ToKeyCode(key))'
        if src.count(before)!=1: raise ValueError('Keyboard source changed')
        src=src.replace(before,f'Check.{edge}.Contains(key)')
    adapter.write_bytes(src.encode())
    shutil.copyfile(HERE/'Check.cs',p/'Check.cs')


def reprice(folder):
    sdk=Path(os.environ['ProgramFiles'])/'dotnet/sdk'
    csc=max(sdk.glob('8.*/Roslyn/bincore/csc.dll'))
    env=dict(os.environ,TEMP=str(folder),TMP=str(folder),DOTNET_CLI_HOME=str(folder),DOTNET_NOLOGO='1')
    results=[]
    for policy in ['P94_LIGHT','P94_CD_ONLY']:
        subprocess.run(['dotnet',csc,'/noconfig','@build.rsp','/define:'+policy],cwd=folder,env=env,check=True)
        report=subprocess.check_output(['dotnet','G08.dll','price'],cwd=folder,env=env)
        results.append(report)
        print(report.decode('utf8').strip())
    (folder/'pricing.txt').write_bytes(b''.join(results))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--record',action='store_true')
    cli.add_argument('--base',type=lambda name: Path(name).absolute(),help='local P80 iteration only')
    args=cli.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve()!=WORK: raise ValueError('Redirected P98 workspace')
    folder=Path(mkdtemp(dir=WORK,prefix='replay-'))/'Project'
    print('Work:',folder,flush=True)
    stage(folder,args.base)
    run_path(str(BUILD))['compile_and_run'](folder)
    reprice(folder)
    run_path(str(HERE/'preview.py'))['render'](folder)
    shutil.copyfile(folder/'run.log',folder/'results.txt')
    files=['inputs.sha256','changes.sha256','results.txt','panels.jsonl','preview.png','pricing.txt']
    refs=[HERE/n for n in ['Check.cs','check.py','wire.py','preview.py']]+sorted((HERE/'Runtime').glob('*.cs'))
    index=''.join(f'{digest(f)}  {f.relative_to(HERE).as_posix()}\n' for f in refs)
    index+=''.join(f'{digest(folder/n)}  {n}\n' for n in files)
    (folder/'evidence.sha256').write_bytes(index.encode())
    if args.base: return
    for n in files+['evidence.sha256']:
        if args.record: shutil.copyfile(folder/n,HERE/n)
        elif digest(HERE/n)!=digest(folder/n): raise ValueError('Evidence drift: '+n)
    print('P98 PASS',digest(folder/'evidence.sha256'))


if __name__=='__main__': main()
