"""Rebuild P80, P79 and P81, then replay in the private tree, using localhost only."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from join import HERE, TMP, RT, apply, need

PREP = HERE.parent
WORK = TMP/'p4-prep-p81'
BASE = TMP/'p4-j30'
CONTROLS = PREP.parent/'next/J28/Validation/Controls.cs'
PROFILES = PREP/'P16/Checks/RaidProfiles.cs'
PILOT = PREP/'P13/Checks/RaidPilot.cs'
PINS = {BASE/'candidate.sha256': 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c',
        CONTROLS: 'cfdad182a0d8fabc9a783252ff2548b4a4d7491cda7e056ea8380b3147271e08',
        PROFILES: 'f41fe8c75b1fc256e9fda9c4e3887cb0db00e2a80dadbcdacc75e60fc2bfdc57',
        PILOT: 'c6c33d4e65600a5f77dfd3493cce7cd7155c39b1a9d330343e9470ba0ad543c8'}


def digest(path): return sha256(path.read_bytes()).hexdigest()
def listing(rows): return ''.join(f'{value}  {name}\n' for name, value in sorted(rows.items())).encode()
def manifest(path): return {k: h for h, k in (line.split('  ', 1) for line in path.read_text('utf8').splitlines())}


def files(project):
    return {path.relative_to(project).as_posix(): digest(path) for path in project.rglob('*') if path.is_file()}


def build(case):
    project = case/'Project'
    shutil.copytree(BASE/'Project', project)
    need(files(project) == manifest(BASE/'candidate.sha256'), 'J30 copy mismatch')
    for pkg in ('P80', 'P79'):
        run_path(str(PREP/pkg/'join.py'))['apply'](project)
    before = files(project)
    (case/'upstream.sha256').write_bytes(listing(before))
    changes = apply(project)
    try:
        apply(project)
    except ValueError:
        pass
    else:
        raise ValueError('duplicate P81 install')
    after = files(project)
    delta = {k: v for k, v in after.items() if before.get(k) != v}
    need(len(delta) == 7 and set(delta) == {p.relative_to(project).as_posix() for p in changes} and
         after == {**before, **delta}, 'unexpected delta')
    (case/'changes.sha256').write_bytes(listing(delta))
    (case/'candidate.sha256').write_bytes(listing(after))
    return project


def keyboard_fixture(case, src):
    keyboard = src.read_text('utf8')
    for fn, key in [('GetKeyDown', 'Down'), ('GetKey', 'Held')]:
        old = f'UnityEngine.Input.{fn}(ToKeyCode(key))'
        need(keyboard.count(old) == 1, 'J28 keyboard seam')
        keyboard = keyboard.replace(old, 'Keyboard.'+key+'.Contains(key)')
    (case/'Keyboard.cs').write_bytes(keyboard.encode())
    # Keep J28's real controls, file-backed characters, ready/open votes and both socket pumps.
    s = CONTROLS.read_text('utf8').split('    void Run()')[0]
    for old, new in [('sealed class Controls', 'sealed partial class Controls'),
                     ('string issue = "ok"', 'string issue, string[] jobs, string[][] slots'),
                     ('i == 0 ? "swordsman" : "summoner"', 'jobs[i]'),
                     ('var roster = new CharacterRoster(root);', '''if (slots != null) Equip(p, slots[i]);
            else Legacy(p);
            var roster = new CharacterRoster(root);'''),
                     ('router[i] = new InputRouter(store);', '''Check(map.Assign(InputActionId.SkillSlotH, InputKey.U).Changed, "slot rebind");
            router[i] = new InputRouter(store);'''),
                     ('bad("version") ? "0.8" : "0.9"', 'bad("version") ? "1.1-C2" : ExpeditionForms.Version')]:
        need(s.count(old) == 1, old)
        s = s.replace(old, new)
    (case/'Controls.cs').write_bytes((s+'    public void Dispose() { H.Dispose(); G.Dispose(); }\n}\n').encode())


def replay(case, project):
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    modules = Path('D:/Unity/2022.3.62f3/Editor/Data/Managed/UnityEngine')
    keyboard = project/RT/'Input/UnityKeyboardAdapter.cs'
    keyboard_fixture(case, keyboard)
    code = sorted((project/RT).rglob('*.cs')) + sorted((project/'Assets/Scripts/Characters').rglob('*.cs'))
    code.remove(keyboard)
    code.extend([case/'Keyboard.cs', case/'Controls.cs', PROFILES, PILOT, HERE/'Check.cs'])
    opts = ['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe','/out:Check.dll']
    opts += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted(modules.glob('*.dll'))]
    (case/'check.rsp').write_text('\n'.join(opts+[f'"{p}"' for p in code]), encoding='utf-8-sig')
    (case/'Check.runtimeconfig.json').write_bytes(b'{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}')
    env = dict(os.environ, DOTNET_CLI_HOME=str(case), LOCALAPPDATA=str(case), APPDATA=str(case),
               DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_NOLOGO='1', TMP=str(case), TEMP=str(case))
    print('C# 9', len(code), 'sources', flush=True)
    subprocess.run(['dotnet', csc, '/noconfig', '@check.rsp'], cwd=case, env=env, check=True, timeout=60)
    result = subprocess.run(['dotnet', 'Check.dll'], cwd=case, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=100)
    text = result.stdout.decode('utf8', 'replace').replace('\r\n','\n')
    print(text, end='', flush=True)
    result.check_returncode()
    (case/'results.txt').write_bytes(text.encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true')
    parser.add_argument('--project', type=Path, help='replay only: already installed private Project')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve() == WORK, 'redirected workspace')
    for path, value in PINS.items():
        need(digest(path) == value, path)
    case = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(case, flush=True)
    if args.project:
        project = args.project.resolve(strict=True)
        need(not args.record and project.name == 'Project' and project.is_relative_to(TMP), project)
        (case/'Project/Assets/Data').mkdir(parents=True)
        shutil.copyfile(project/'Assets/Data/Campaign.json', case/'Project/Assets/Data/Campaign.json')
        replay(case, project)
        return
    project = build(case)
    replay(case, project)
    need(files(project) == manifest(case/'candidate.sha256'), 'test changed candidate')
    inputs = {p.relative_to(TMP.parent).as_posix(): digest(p) for p in
              [*PINS, *(PREP/n/'join.py' for n in ('P78','P79','P80'))]}
    inputs['upstream.sha256'] = digest(case/'upstream.sha256')
    inputs['candidate.sha256'] = digest(case/'candidate.sha256')
    (case/'inputs.sha256').write_bytes(listing(inputs))
    reports = ('inputs.sha256', 'changes.sha256', 'results.txt')
    evidence = {p.relative_to(HERE).as_posix(): digest(p) for p in
                [HERE/'join.py', HERE/'check.py', HERE/'Check.cs', *(HERE/'Runtime').glob('*.cs*')]}
    evidence.update({name: digest(case/name) for name in reports})
    (case/'evidence.sha256').write_bytes(listing(evidence))
    for name in (*reports, 'evidence.sha256'):
        if args.record:
            shutil.copyfile(case/name, HERE/name)
        else:
            need(digest(case/name) == digest(HERE/name), 'evidence drift: '+name)
    print('P81 PASS', digest(case/'evidence.sha256'))


if __name__ == '__main__':
    main()
