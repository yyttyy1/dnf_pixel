"""Check the pinned inputs, compile offline, replay and optionally open the disposable desk."""
import argparse
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p71'
J26 = TMP / 'p4-j26'
PINS = {
    'P29/FirstStone.json': '9f18f7f274c98818e094b6a54721cbca3158e30a601381ca86a4ac6b708361f8',
    'P29/segments.csv': '3406f93cf1d5fd7850a6ba582519f447a930a4b1c62d41f4aa1fbd064c0454bd',
    'P29/conflicts.csv': '7a931c69672a915e7065efe96d7537d6e99d3ff53b04494b00a4166829624fab',
    'P54/Runtime/Conversion.cs': 'e6773448dc570f61bd54dc11a4aded99526950d633c0ec67ece09fd14f8f055c',
}


def stage(out):
    hashes = {}

    def take(src, name, pin=None):
        data = src.read_bytes()
        digest = sha256(data).hexdigest()
        if pin and digest != pin:
            raise ValueError('Input drift: ' + name)
        hashes[name] = digest
        dst = out / name
        dst.parent.mkdir(exist_ok=True, parents=True)
        dst.write_bytes(data)
        return data.decode('utf-8-sig')

    manifest = take(J26 / 'candidate.sha256', 'J26/candidate.sha256',
                    'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e')
    pins = {line[66:]: line[:64] for line in manifest.splitlines()}
    for name, pin in PINS.items():
        take(HERE.parent / name, name, pin)
    for name in ('Skills', 'SkillSegments', 'Animations', 'SkillEvents', 'Progression'):
        path = f'Config/Campaign/{name}.csv'
        take(J26 / 'Project' / path, 'J26/' + path, pins[path])
    for file in (HERE / 'run.py', HERE / 'Check.cs', HERE / 'Panel.cs', HERE / 'Runtime/StoneDesk.cs'):
        take(file, file.relative_to(HERE).as_posix())
    return ''.join(f'{hashes[k]}  {k}\n' for k in sorted(hashes)).encode()


def crosscheck(out):
    def table(name):
        source = (out / name).read_text(encoding='utf-8-sig')
        return list(csv.DictReader(io.StringIO(source)))

    def campaign(name):
        return table(f'J26/Config/Campaign/{name}.csv')

    skills = {s['id']: s for s in campaign('Skills')}
    levels = {u[6:]: r['level'] for r in campaign('Progression') for u in r['unlocks'].split('|') if u.startswith('skill.')}
    segments = {(s['skillId'], s['id']): s for s in campaign('SkillSegments')}
    ms = {a['id']: int(a['frameMs']) * len(a['frames'].split('|')) for a in campaign('Animations')}
    events = campaign('SkillEvents')
    rows = table('P29/segments.csv')
    first = json.loads((out / 'P29/FirstStone.json').read_bytes())
    if len(rows) != 37 or len(segments) != 24 or len(skills) != 8:
        raise ValueError('Unexpected scope')
    for row in rows:
        key = row['技能ID'], row['段ID']
        if row['职业'] == 'summoner':
            if row['段ID'] or row['字段白名单'] or row['技能ID'] in skills:
                raise ValueError(key)
            continue
        skill = skills[key[0]]
        seg = segments.pop(key)
        count = sum((e['skillId'], e['segmentId']) == key for e in events)
        expected = [skill['class'], skill['name'], levels[key[0]], skill['mp'], str(round(float(skill['cooldown']) * 120)),
                    seg['carrier'], str(ms[seg['anim']]), str(count), skill['overrideSlots']]
        if [row[k] for k in '职业 名称 等级 表列MP 基础CD拍 载体 毫秒 事件数 字段白名单'.split()] != expected:
            raise ValueError(key)
        if (row['首件判定'] == '仅载体提案') != (key == (first['skill'], first['segment'])):
            raise ValueError(key)
    if segments:
        raise ValueError('Incomplete audit')
    print('P29/J26: 24 sword segments matched; 13 P29 commands without segments. Authorized: 0.', flush=True)


def launch(out, show):
    dotnet = Path(os.environ['ProgramFiles']) / 'dotnet'
    compiler = max((dotnet / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = [max((dotnet / 'packs' / pack).glob('8.*/ref/net8.0')) for pack in
            ('Microsoft.NETCore.App.Ref', 'Microsoft.WindowsDesktop.App.Ref')]
    options = ['/nologo', '/nostdlib+', '/langversion:9', '/warnaserror+', '/out:P71.dll']
    options += [f'/r:"{file}"' for ref in refs for file in sorted(ref.glob('*.dll'))]
    options += [f'"{file}"' for file in sorted(out.rglob('*.cs'))]
    (out / 'build.rsp').write_text('\n'.join(options), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.WindowsDesktop.App', 'version': '8.0.0'}}}
    (out / 'P71.runtimeconfig.json').write_text(json.dumps(cfg), encoding='utf8')
    env = dict(os.environ, TMP=str(out), TEMP=str(out), LOCALAPPDATA=str(out), APPDATA=str(out),
               DOTNET_CLI_HOME=str(out), DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1')
    for args in ([compiler, '/noconfig', '@build.rsp'], ['P71.dll']):
        subprocess.run([dotnet / 'dotnet.exe', *args], cwd=out, env=env, check=True, timeout=45)
    if show:
        subprocess.run([dotnet / 'dotnet.exe', 'P71.dll', '--show'], cwd=out, env=env, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--show', action='store_true', help='open the interactive sample after verification')
    parser.add_argument('--write', action='store_true', help='refresh reviewed evidence in P71 only')
    args = parser.parse_args()
    if WORK.resolve() != WORK:
        raise ValueError('Private folder required')
    WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(run, flush=True)
    inputs = stage(run)
    crosscheck(run)
    launch(run, args.show)
    for name, data in [('inputs.sha256', inputs), ('trace.tsv', (run / 'trace.tsv').read_bytes())]:
        if args.write:
            (HERE / name).write_bytes(data)
        if (HERE / name).read_bytes() != data:
            raise ValueError('Evidence drift: ' + name)
        print(name, sha256(data).hexdigest())
    if args.write:
        for name in ['closed.png', 'practice.png', 'locked.png']:
            (HERE / name).write_bytes((run / name).read_bytes())
