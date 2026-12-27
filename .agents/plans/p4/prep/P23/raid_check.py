"""Optional P23 core rehearsal against the archived P19 fixed-host run (loopback only)."""
import argparse
import os
import runpy
import shutil
import subprocess
import tempfile
from pathlib import Path

from check import HERE, RUNTIME, TEMP, WORK, apply_patch, configure, digest, stage

P19 = TEMP / 'p4-prep-p19/run-bq8wfms9'
PIN = 'd5d668cbfa89bd2c78fa024047b5d911e4be772e6927d5b12875fade867d02c9'


def rehearsal(case):
    source = (P19 / 'inputs.sha256').read_bytes()
    if digest(source) != PIN:
        raise ValueError('Expected fixed-host P19 run-bq8wfms9')
    stage(case)
    configure(case)
    for line in source.decode().splitlines():
        expected, name = line.split('  ', 1)
        if not (name.startswith('P1') and name.endswith('.cs') or name in (
                'base.rsp', 'run.py', 'patches/TrialHooks.patch', RUNTIME+'Features/lan/LanPeer.cs')):
            continue
        target = case / name
        data = (P19 / name).read_bytes()
        if not target.resolve().is_relative_to(case) or digest(data) != expected:
            raise ValueError('P19 drift: ' + name)
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(data)
    apply_patch(case, case / 'patches/TrialHooks.patch')
    for name in ('SoloCore.patch', 'RaidCore.patch', 'RaidDriver.patch'):
        apply_patch(case, HERE / name)
    shutil.copyfile(HERE / 'RaidCheck.cs', case / 'RaidCheck.cs')
    # P19's existing C#9/Windows64 compiler options and .NET 8 driver, rooted at this run only.
    join = runpy.run_path(str(case / 'run.py'), init_globals={'folder': case})
    join['build'](True)
    join['invoke']('play', ['dotnet', 'Pairs.dll'])
    rollback(case, source)


def rollback(case, source):
    # Rebuild only the original file set; extra P23 runtime and rehearsal files never enter this copy.
    dest = case / 'rollback'
    pins = {}
    for line in source.decode().splitlines():
        expected, name = line.split('  ', 1)
        if name.endswith('.cs') or name == 'Assets/Data/Campaign.json':
            pins[name] = expected
    for name in ['Tools/export-campaign.mjs', *(p.relative_to(case).as_posix() for p in (case/'Config/Campaign').glob('*.csv'))]:
        pins[name] = digest((TEMP/'p4-j25/Project'/name).read_bytes())
    for name in pins:
        (dest/name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(case/name, dest/name)
    for patch in ('RaidDriver.patch', 'RaidCore.patch', 'SoloCore.patch', 'SwordForms.patch'):
        subprocess.run(['git', 'apply', '--no-index', '-R', HERE/patch], cwd=dest, check=True,
                       env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(case)))
    subprocess.run(['node', 'Tools/export-campaign.mjs'], cwd=dest, check=True)
    for name, expected in pins.items():
        # The archived J25 hero pose has CRLF. git apply normalizes its patched text to LF.
        if name == RUNTIME+'Features/hero/BattleHeroPose.cs':
            data = (dest/name).read_bytes()
            original_lines = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
            if digest(original_lines) == expected:
                (dest/name).write_bytes(original_lines)
        if digest((dest/name).read_bytes()) != expected:
            raise ValueError('Rollback drift: '+name)
    (case/'rollback.txt').write_bytes(f'PASS rollback: {len(pins)} files match original\n'.encode())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve() != WORK:
        raise ValueError('Redirected workspace')
    case = Path(tempfile.mkdtemp(prefix='raid-', dir=WORK))
    print(case, flush=True)
    rehearsal(case)
    # Use invariant event checks instead of hashing generated run IDs or TCP sequence numbers.
    record = 'P19 '+PIN+'\ncompiled '+digest((case/'inputs.sha256').read_bytes())+'\n'
    for item in ('evidence.sha256', 'RaidCore.patch', 'RaidDriver.patch', 'RaidCheck.cs', 'raid_check.py'):
        record += f'{digest((HERE/item).read_bytes())}  {item}\n'
    record += (case/'play.log').read_text('utf8')
    record += (case/'rollback.txt').read_text('utf8')
    (case/'raid.txt').write_bytes(record.encode())
    if args.record:
        shutil.copyfile(case/'raid.txt', HERE/'raid.txt')
    if (HERE/'raid.txt').read_bytes() != record.encode():
        raise ValueError('Raid evidence drift')
    print('PASS', digest(record.encode()))
