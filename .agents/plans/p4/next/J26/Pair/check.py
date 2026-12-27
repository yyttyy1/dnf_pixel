"""J26 practice replay. Use only the frozen local development candidate and loopback."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[4] / 'tmp'
WORK = TEMP / 'p4-j26-pair'
J26 = TEMP / 'p4-j26'
J24 = HERE.parents[1] / 'J24'
J22 = HERE.parents[1] / 'J22'
M5 = HERE.parents[3] / 'm5'
RT = Path('Assets/Campaign/Runtime')
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
PRACTICE = ('lan/LanPeer.cs', 'lobby/LobbySession.cs', 'duel/BellRaid.cs',
            'duel/BellLink.cs', 'duel/CoopDuel.cs', 'lobby/LobbyPage.cs')
INPUT = 'ActionInputBuffer InputActionCatalog InputKey InputProfile InputRouter InputSettingsCodec InputSettingsStore'.split()


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(path, pin):
    require(sha(path) == pin, path)
    lines = path.read_text(encoding='utf8').splitlines()
    rows = {p: h for h, p in (line.split('  ', 1) for line in lines)}
    require(len(lines) == len(rows), 'duplicate path')
    return rows


def select(folder):
    source = J26 / 'Project'
    locked = manifest(J26 / 'candidate.sha256', PIN)
    require(len(locked) == 2165, 'unexpected candidate size')
    print('J26 development:', len(locked), PIN, flush=True)
    tools = manifest(J24 / 'validation.sha256', '8a6ed1d5d2d9ca73b846f159889f0a198309ff7a9611bd6ce41feefa570b0935')
    for name, digest in tools.items():
        target = folder / 'J24' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(J24 / name, target)
        require(sha(target) == digest, name)
    original = manifest(folder / 'J24/Validation/inputs.sha256', tools['Validation/inputs.sha256'])
    original.update(manifest(J22 / 'changes.sha256', 'ee9518bc580344ee346d06dc7f5abf1ad2f3f7f571787484a9bb756f3f547c49'))
    for name in PRACTICE:
        path = (RT / 'Features' / name).as_posix()
        require(locked[path] == original[path], f'practice source changed since J24: {path}')
    used = [RT / 'Features' / src for src in PRACTICE] + [RT / 'Input' / (n+'.cs') for n in INPUT]
    used.append(RT / 'Adventure/TownAtlas.cs')
    for rel in used:
        target = folder / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / rel, target)
        require(sha(target) == locked[rel.as_posix()], rel)
    for suite, names in [('offline-cases', 'check.mjs vectors.json pass.jsonl negative.json menu-wrong.jsonl'),
                         ('reward-cases', 'verify.py cases.json trace.json negative.json')]:
        (folder / suite).mkdir()
        for name in names.split():
            shutil.copyfile(M5 / suite / name, folder / suite / name)
    # The GUI gate is outside the build; verify wiring but do not simulate the entire atlas.
    def text(name):
        return (folder / RT / name).read_text(encoding='utf8')
    require('TickLobby(!PreferencesFrame())' in text('Adventure/TownAtlas.cs'), 'preferences gate')
    lobby = text('Features/lobby/LobbyPage.cs')
    require('lobbyDuel.Tick(Time.unscaledDeltaTime, allowInput)' in lobby and
            '双剑士练习，不消耗材料、不结算奖励' in lobby, 'lobby contract')
    print(f'PASS {len(used)} candidate files copied and verified; J24 practice 6/6 match; atlas + lobby gate (static)')
    checks = ''.join(f'{sha(p)}  {p.relative_to(folder).as_posix()}\n' for p in sorted(folder.rglob('*')) if p.is_file())
    (folder / 'inputs.sha256').write_bytes(checks.encode())
    if (HERE / 'inputs.sha256').exists():
        require(sha(HERE / 'inputs.sha256') == sha(folder / 'inputs.sha256'), 'fixture or source drift')


def run(folder, *args, bad=None):
    env = dict(os.environ, TMP=str(folder), TEMP=str(folder), APPDATA=str(folder), LOCALAPPDATA=str(folder), PYTHONUTF8='1')
    proc = subprocess.run(args, env=env, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding='utf8', errors='replace', timeout=90)
    print(proc.stdout, end='', flush=True)
    if bad is not None:
        require(proc.returncode == 1 and bad in proc.stdout, f'negative fixture: {bad}')
    else:
        proc.check_returncode()


def offline(folder):
    print('M5 offline fixtures only (no practice observations substituted):')
    suite = folder / 'offline-cases'
    run(suite, 'node', 'check.mjs', '--self-test')
    run(suite, 'node', 'check.mjs', 'pass.jsonl')
    print('EXPECTED REJECTION (exit 1):')
    run(suite, 'node', 'check.mjs', '--case', 'guest-menu', 'menu-wrong.jsonl', bad='guest-menu/local.paused')
    run(folder / 'reward-cases', sys.executable, '-B', 'verify.py')


def pair(folder):
    # Import the pinned J24 driver from our private copy. Replace only J16+J22 staging.
    sys.path.insert(0, str(folder / 'J24/Validation'))
    import check as replay
    replay.snapshot = lambda: folder
    replay.main()


def contract(folder):
    import prepare
    src = folder / RT
    build = [src / 'Features' / name for name in PRACTICE[2:5]]
    build += [src / 'Input' / (name+'.cs') for name in INPUT]
    run(folder, prepare.MONO, prepare.CSC, '/nologo', '/langversion:7.3', '/out:Contract.exe',
        HERE / 'Contract.cs', HERE / 'Headless.cs', *build)
    cases = json.loads((folder / 'offline-cases/vectors.json').read_text(encoding='utf8'))['cases']
    ids = sorted(set(re.findall(r'(?:combat|move)\.[a-z]+', json.dumps([s['drive'] for c in cases for s in c['steps']]))))
    require(len(ids) == 6, ids)
    scratch = folder / 'settings'
    scratch.mkdir()
    run(scratch, prepare.MONO, folder / 'Contract.exe', *ids)
    require({p.name for p in scratch.iterdir()} == {'host.json', 'guest.json'}, 'unexpected practice write')


def main():
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, WORK)
    folder = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(folder, flush=True)
    select(folder)
    offline(folder)
    pair(folder)
    contract(folder)
    require(sha(J26 / 'candidate.sha256') == PIN, 'candidate drift')
    print('PASS J26 loopback practice + input contract; candidate lock stable')


if __name__ == '__main__':
    main()
