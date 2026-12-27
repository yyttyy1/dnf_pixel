"""Rebuild the isolated C1-U recorder and replay its physical input tapes."""
import argparse
import csv
import difflib
from hashlib import sha256
import json
from pathlib import Path
import os
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p59'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
SRC = 'Assets/Campaign/Runtime/'
TABLE = 'Assets/Data/Campaign.json'


def require(value, message):
    if not value:
        raise ValueError(str(message))


def digest(data):
    return sha256(data).hexdigest()


def manifest(folder, files):
    return ''.join(f'{digest(p.read_bytes())}  {p.relative_to(folder).as_posix()}\n'
                   for p in sorted(files, key=lambda p: p.relative_to(folder).as_posix())).encode()


def stage(source, folder, pin):
    index = source.parent / 'candidate.sha256'
    require(index.resolve(strict=True) == index and source.resolve(strict=True) == source, 'redirected input')
    data = index.read_bytes()
    require(digest(data) == pin, 'wrong candidate')
    inputs = {}
    for line in data.decode().splitlines():
        h, key = line.split('  ', 1)
        if key == TABLE or (key.endswith('.cs') and key.startswith((SRC, 'Assets/Scripts/Characters/'))):
            src = source / key
            require(src.is_relative_to(source) and src.resolve(strict=True) == src and src not in inputs, key)
            raw = src.read_bytes()
            require(digest(raw) == h, key)
            inputs[src] = h
            dest = folder / key
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
    (folder/'inputs.sha256').write_bytes(manifest(source, inputs))
    return inputs


def inject(folder):
    root = folder / SRC
    patch = []
    def add(path, pairs):
        old = text = (root / path).read_text(encoding='utf-8-sig')
        for anchor, extra in pairs:
            require(text.count(anchor) == 1, 'review probe site: ' + anchor)
            text = text.replace(anchor, anchor + '\n            ' + extra)
        (root / path).write_bytes(text.encode())
        patch.extend(difflib.unified_diff(old.splitlines(True), text.splitlines(True), 'a/'+SRC+path, 'b/'+SRC+path))
    add('Adventure/Campaign.cs', [
        ('internal void Tick(CombatCommand command)\n        {',
         'ReplayProbe.Begin(Battle, command);\n            try { ReplayTick(command); } finally { ReplayProbe.End(Battle); }\n        }\n\n        void ReplayTick(CombatCommand command)\n        {')])
    call = 'DnfPixel.Adventure.ReplayProbe.'
    add('Combat/BattleSimulation.cs', [
        ('private bool ResolveCharge(CombatEnemy enemy, EnemyAttackDefinition attack, float fromX, float toX)\n        {',
         call+'CheckZone(this, enemy, attack, fromX, toX);'),
        ('private bool ResolveArea(CombatEnemy enemy, EnemyAttackDefinition attack)\n        {',
         call+'CheckZone(this, enemy, attack, null, null);'),
        ('private void ReceiveEnemyHit(CombatEnemy enemy, EnemyAttackDefinition attack, bool? frontOverride = null)\n        {',
         call+'Contact();')])
    (folder/'probe.patch').write_bytes(''.join(patch).encode())
    # Run the actual generic ground bounds, clipping and two-layer pixel loop without Unity objects.
    view = (root/'Adventure/CombatSliceView.cs').read_text(encoding='utf-8-sig')
    strip = (root/'Features/j14/ThreatStrip.cs').read_text(encoding='utf-8-sig')
    def cut(text, start, stop):
        i = text.index(start)
        return text[i:text.index(stop, i)]
    geometry = cut(view[view.index('private static void DrawWarning('):], 'var attack =', 'if (view.Warning.sprite')
    clip = cut(view, 'int left = Mathf.FloorToInt(Mathf.Max(bounds.xMin', 'var texture =')
    loop = cut(view, 'Vector2 center = bounds.center;', 'texture.Apply(').replace('Vector2 center', 'var center')
    caption = cut(strip, 'float left = Math.Max(0,enemy.StateDurationMs', 'Label(x,99,lane-12,label')
    code = '''using System;
using DnfPixel.Combat;
namespace DnfPixel.Adventure {
    internal static partial class ReplayProbe {
        static string Caption(BattleSimulation battle, CombatEnemy enemy) {
            ''' + caption + '''return label;
        }
        static Mask Project(CombatEnemy enemy) {
            ''' + geometry + clip + '''var pixels = new Color32[width*height];
            var outline = new Color32[pixels.Length];
            ''' + loop + '''return new Mask(bounds, direction, ellipse, left, top, width, height, pixels, outline);
        }
    }
}
'''
    (folder/'Projection.cs').write_bytes(code.encode())


def build(folder):
    sdk = Path(os.environ['ProgramFiles']) / 'dotnet'
    compiler = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR', 'D:/Unity/2022.3.62f3/Editor')) / 'Data/Managed/UnityEngine'
    files = sorted(p for p in folder.rglob('*.cs') if p.name != 'UnityKeyboardAdapter.cs')
    flags = ['/nologo', '/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:probe.dll']
    flags += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    flags += [f'"{p}"' for p in files]
    (folder/'build.rsp').write_text('\n'.join(flags), encoding='utf-8-sig')
    config = {'runtimeOptions': {'tfm':'net8.0', 'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (folder/'probe.runtimeconfig.json').write_bytes(json.dumps(config).encode())
    (folder/'compile.sha256').write_bytes(manifest(folder, files + [folder/TABLE, folder/'cases.json']))
    subprocess.run(['dotnet',compiler,'/noconfig','@build.rsp'], cwd=folder, check=True)


def inspect(folder, focus):
    run = folder/'replay'
    tapes = json.loads((run/'tapes.json').read_bytes())
    with (run/'diff.csv').open(encoding='utf8') as f:
        comparisons = list(csv.DictReader(f))
    changed = {(row['case'],row['mode']):int(row['input']) for row in comparisons if row['input'] != '0'}
    require(len(changed) == 4, 'unexpected negative controls')
    selected = set(changed) | {(key,'normal') for key in ('road','near','inner','edge','outer','interrupt','perfect','block','tap','stone','evade','slam')}
    selected |= {('road','combo'),('perfect','remap'),('perfect','mute'),('perfect','master')}
    found = set()
    with (run/'ticks.csv').open(encoding='utf8') as f, (folder/'keyframes.csv').open('w',encoding='utf8',newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow('case mode tick frame keys command zone contact hpBeforeAfterDelta signals label render'.split())
        for row in csv.DictReader(f):
            key = row['case'],row['mode']
            tick = int(row['tick'])
            keys = tapes['-'.join(key)][int(row['frame'])-1]['Keys']
            if key in selected and (row['signals'] or tick in {changed.get(key),119,123}):
                writer.writerow([*key,tick,row['frame'],'+'.join(keys),*(row[c] for c in
                    ('command','zone','contact','hpBeforeAfterDelta','signals','label','render'))])
            if focus and key[0] == focus[0] and key[1] in ('normal',focus[1]) and tick==int(focus[2]):
                found.add(key[1])
                print(json.dumps(dict(keys=keys,**row),ensure_ascii=False))
    if focus:
        require(found=={'normal',focus[1]}, 'case, mode or tick unavailable')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', choices=['j26', 'j35'], default='j26')
    parser.add_argument('--pin', help='explicit manifest digest required for J35')
    parser.add_argument('--record', action='store_true', help='update compact J26 evidence after replay')
    parser.add_argument('--focus', nargs=3, metavar=('CASE','MODE','TICK'), help='show baseline and sample at the same fixed tick')
    args = parser.parse_args()
    pin = args.pin or PIN
    require((pin == PIN) == (args.candidate == 'j26'), 'pin must match selected candidate')
    source = TMP / ('p4-' + args.candidate) / 'Project'
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, 'redirected work tree')
    folder = Path(tempfile.mkdtemp(prefix=args.candidate+'-', dir=WORK))
    print(folder, flush=True)
    inputs = stage(source, folder, pin)
    try:
        inject(folder)
        for path in [*sorted((HERE/'Runtime').glob('*.cs')), HERE/'cases.json']:
            (folder/path.name).write_bytes(path.read_bytes())
        build(folder)
        for step in ['record', 'replay']:
            run = folder / step
            run.mkdir()
            subprocess.run(['dotnet',folder/'probe.dll',step], cwd=run, check=True)
            traces = manifest(run, [*run.glob('*.csv'), run/'tapes.json'])
            if step == 'record':
                (folder/'trace.sha256').write_bytes(traces)
            else:
                require(traces == (folder/'trace.sha256').read_bytes(), 'physical replay diverged')
    finally:
        require(digest((source.parent/'candidate.sha256').read_bytes()) == pin and
                manifest(source, inputs) == (folder/'inputs.sha256').read_bytes(), 'upstream drift')
    inspect(folder,args.focus)
    files = ['inputs.sha256','compile.sha256','probe.patch','trace.sha256','record/diff.csv','record/cases.csv','keyframes.csv']
    if args.candidate == 'j26':
        evidence = HERE / 'Evidence'
        for name in files:
            dest = evidence / Path(name).name
            if args.record:
                evidence.mkdir(exist_ok=True)
                dest.write_bytes((folder/name).read_bytes())
            require(dest.read_bytes() == (folder/name).read_bytes(), 'evidence drift: '+name)
    print('PASS',args.candidate,len(inputs),'verified inputs, same record/replay',digest(traces))


if __name__ == '__main__':
    main()
