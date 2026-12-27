"""Run the J07 first-chapter checks on one read-only candidate. No Unity process."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
PACKS = HERE.parents[1]
REPO = HERE.parents[5]
TMP = REPO / '.agents/tmp/p4-j07-checks'
BASE = REPO / '.agents/tmp/p4-baseline-1226'
PIN = '462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8'
PILOT = '.agents/plans/m4/battle-join/BattlePilot.cs'
RUNTIME = 'Assets/Campaign/Runtime/'
HELPERS = {'J03': ('verify.py', 'Check.cs'), 'J04': ('verify.py', 'Generate.cs', 'Checks.cs'),
           'J06': ('check.py', 'methods.ps1')}


def read(path):
    return path.read_text(encoding='utf-8-sig')


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError('Review fixture anchor: ' + old)
    return text.replace(old, new)


def project(source, target=None):
    """J06's five-directory digest. Copy bytes once so every suite gets the same inputs."""
    files = {}
    for name in ('Assets', 'Config', 'Packages', 'ProjectSettings', 'Tools'):
        folder = source / name
        if not folder.is_dir():
            raise FileNotFoundError(folder)
        for path in folder.rglob('*'):
            if not path.is_file():
                continue
            if not path.resolve().is_relative_to(source):
                raise ValueError('outside candidate: ' + str(path))
            key = path.relative_to(source).as_posix()
            raw = path.read_bytes()
            files[key] = sha256(raw).hexdigest()
            if target:
                dest = target / key
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(raw)
    lines = ''.join(f'{files[key]}  {key}\n' for key in sorted(files))
    return sha256(lines.encode()).hexdigest(), lines


def callbacks(runtime):
    # Match J01's actual button bodies and pause logic. Missing anchors must fail loudly.
    hud = read(runtime / 'Adventure/CampaignHud.cs')
    settings = read(runtime / 'Adventure/SettingsHud.cs')
    trail = read(runtime / 'Features/j01/WhiteStoneHud.cs')
    blocks = [hud[hud.index('        void TouchSite()'):hud.index('        void TownHud()')],
              settings[settings.index('        void PausePick(int i)'):settings.index('        string NavHelp')]]
    for source, marker, method in [(hud, 'game.PickSiteRow(i);', 'void Pick(int i)'),
                                   (trail, 'world.TouchTrail();', 'void Touch()')]:
        if source.count(marker) != 1:
            raise ValueError(marker)
        pos = source.index(marker)
        blocks.append(method + ' ' + source[source.rindex('{',0,pos):source.index('}',pos)+1])
    return 'namespace DnfPixel.Adventure { internal sealed partial class ProbeHud {\n' + '\n'.join(blocks) + '\n} }\n'


def prepare_probe(work, candidate):
    src = PACKS / 'J01/Checks'
    # Q now belongs to Updraft. Use a genuinely free key for assignment and both assertions.
    probe = replace(read(src / 'TrailProbe.cs'), 'InputKey.Q', 'InputKey.V', 2)
    probe = replace(probe, 'StartsWith("Q")', 'StartsWith("V")')
    probe = replace(probe, 'sealed class TrailProbe', 'sealed partial class TrailProbe')
    probe = replace(probe, 'File.ReadAllText(save)', 'Convert.ToBase64String(File.ReadAllBytes(save))')
    probe = replace(probe, 'File.ReadAllText(save + ".bak")', 'Convert.ToBase64String(File.ReadAllBytes(save + ".bak"))')
    (work / 'TrailProbe.cs').write_text(probe, encoding='utf8')
    shutil.copyfile(HERE / 'Chapter.cs', work / 'Chapter.cs')
    (work / 'Callbacks.cs').write_text(callbacks(candidate / RUNTIME), encoding='utf8')
    runner = replace(read(src / 'probe.ps1'), "Join-Path $CasePath 'Assets'", "Join-Path $CasePath 'Project/Assets'")
    runner = replace(runner, '"$PSScriptRoot/TrailProbe.cs"',
                     '"$PSScriptRoot/TrailProbe.cs","$PSScriptRoot/Chapter.cs","$scripts/Features/report/BattleReport.cs"')
    runner = replace(runner, '[TrailProbe]::Run(', '[TrailProbe]::Chapter(')
    (work / 'probe.ps1').write_text(runner, encoding='utf8')
    for rel, size in [('P4/j01/markers.png', (144,48)), ('P4/monsters/field.png', (1194,672)),
                      ('P4/beast1/watcher_guard.png', (1024,768))]:
        head = (candidate / 'Assets/Resources' / rel).read_bytes()[:26]
        if head[:8] != b'\x89PNG\r\n\x1a\n' or struct.unpack('>II', head[16:24]) != size or (
                'markers.png' in rel and head[25] != 6):
            raise ValueError('trail asset: ' + rel)


def stage_helpers(work):
    # Mirror the expected relative layout: the original scripts write .tmp/ beside themselves.
    # Keep those writes in our own workspace without editing their verification logic.
    baseline = work / '.agents/tmp/p4-baseline-1226'
    baseline.mkdir(parents=True)
    for name in ('sources.sha256', 'source.zip'):
        shutil.copyfile(BASE / name, baseline / name)
    manifest = (baseline / 'sources.sha256').read_bytes()
    if sha256(manifest).hexdigest() != PIN:
        raise ValueError('unexpected M3/pilot baseline')
    expected, = [line[:64] for line in manifest.decode().splitlines() if line[66:] == PILOT]
    with ZipFile(baseline / 'source.zip') as z:
        raw = z.read(PILOT)
    if sha256(raw).hexdigest() != expected:
        raise ValueError(PILOT)
    (work / PILOT).parent.mkdir(parents=True)
    (work / PILOT).write_bytes(raw)
    dest = work / '.agents/plans/p4/next'
    for name, files in HELPERS.items():
        (dest / name).mkdir(parents=True)
        for file in files:
            shutil.copyfile(PACKS / name / file, dest / name / file)
    return dest


def run(args):
    source = args.candidate.resolve(strict=True)
    if source == REPO or not source.is_relative_to(REPO / '.agents/tmp/p4-j07'):
        raise ValueError('J07 private project required')
    TMP.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='case-', dir=TMP))
    print('Evidence:', work, flush=True)
    candidate = work / 'Project'
    digest, manifest = project(source, candidate)
    print('project sha256=' + digest, flush=True)
    (work / 'project.sha256').write_bytes(manifest.encode())
    if digest != args.sha256.lower():
        raise ValueError('candidate does not match supplied J07 fingerprint')
    helpers = stage_helpers(work)
    prepare_probe(work, candidate)
    env = dict(os.environ, TEMP=str(work), TMP=str(work), PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    commands = {'chapter': ['pwsh', '-NoProfile', '-NonInteractive', '-File', work/'probe.ps1', '-CasePath', work]}
    for name, files in HELPERS.items():
        commands[name] = [sys.executable, '-B', helpers/name/files[0], '--candidate', candidate]
    commands['J06'].append('--strict')
    failed = []
    with (work / 'result.txt').open('w', encoding='utf8') as report:
        report.write(f'project sha256={digest}\n')
        for name, cmd in commands.items():
            log = work / (name + '.log')
            with log.open('wb') as out:
                run = subprocess.run(cmd, cwd=work, env=env, stdout=out, stderr=subprocess.STDOUT)
            text = log.read_text(encoding='utf-8-sig', errors='replace')
            ok = run.returncode == 0
            if name == 'chapter':
                ok &= text.count('PASS chapter ') == 6
            if name == 'J06':
                ok &= 'sha256=' + digest in text and 'review findings=0' in text
            line = f'{name} {"PASS" if ok else "FAIL"} exit={run.returncode} {log.name}'
            print(line, flush=True)
            report.write(line + '\n')
            if not ok:
                failed.append(name)
                print(text[-1800:], flush=True)
        for label, path in [('candidate', source), ('mirror', candidate)]:
            end = project(path)[0]
            report.write(label + ' final sha256=' + end + '\n')
            if end != digest:
                failed.append(label + ' changed')
    if failed:
        raise SystemExit('FAILED: ' + ', '.join(failed))
    print('PASS identical project before/after · six chapter runs + J03 + J04 + J06 strict')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, default=REPO / '.agents/tmp/p4-j07/Project')
    parser.add_argument('--sha256', required=True, help='J07 five-directory project fingerprint, as reported by J06')
    run(parser.parse_args())
