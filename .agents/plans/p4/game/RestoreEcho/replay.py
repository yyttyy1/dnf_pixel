"""Restore both EchoJoin trees and physically reverse their one-line edit, using local Git only."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import sys
from types import ModuleType
from zipfile import BadZipFile


ROOT = Path(__file__).resolve().parents[5]
WORK = ROOT / '.agents/tmp/p4-game-restoreecho'
COMMIT = '9a42861f15455acffc51c848e74e02fadced4fb0'
TWINS = 'game/RestoreTwins/replay.py'
ADMISSION = 'solo/TwinSummon/admission.py'
LAYERS = {
    'Walk': ('WalkJoin', 'game/WalkJoin', 'd0f3c5619f6aa0e39d10aa84796bf20956319de7adc4d67c8d5f3041d95dd501'),
    'Solo': ('Win15Walk', 'solo/Win15Walk', '986ced499d90ae36a9f04369e3b904988d4051d0c9f243b342fc519e554cdbc4'),
}


def blob(path, pin=None):
    data = subprocess.check_output(['git', 'cat-file', 'blob', f'{COMMIT}:.agents/plans/p4/{path}'], cwd=ROOT)
    if pin and sha256(data).hexdigest() != pin:
        raise ValueError(f'归档不符：{path}')
    return data


def parents(dest):
    # Execute only the pinned Git blob. Redirect RestoreTwins before it creates any output.
    source = blob(TWINS, '4610e777959adb24ff4ece357a08f6e1cddcef2424e7b76435e9cc7e34b85d78')
    twins = ModuleType('restore_twins')
    twins.__file__ = str(ROOT / '.agents/plans/p4' / TWINS)
    exec(compile(source, TWINS, 'exec'), vars(twins))
    twins.WORK = dest
    twins.run('parents', COMMIT, False)
    twins.HELPERS['admission'] = (ADMISSION, 'b63943bf235baba15ddde318bb70733530288f2ec043e089924c0d9d6ba1d5c1')
    return twins.helper('admission', COMMIT), sys.modules['next_layer']


def readback(layer, expected, manifest):
    project = layer / 'Project'
    files = {p.relative_to(project).as_posix(): p.read_bytes() for p in project.rglob('*') if p.is_file()}
    if len(files) != 2065 or manifest(files) != expected or (layer / 'candidate.sha256').read_bytes() != expected:
        raise ValueError(f'导出工程与冻结清单不符：{layer}')
    return files


def run(name):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,32}', name) or WORK.resolve() != WORK:
        raise ValueError('仅接受专用区内的新目录名：1–32 位英数字、短横线或下划线')
    dest = WORK / name
    dest.mkdir(parents=True, exist_ok=False)
    admission, replay = parents(dest)
    manifest = replay.rebuild.manifest
    key = admission.KEY
    patch = blob('solo/TwinSummon/admission.patch', '86024db9dcbe4a34cde3515988137e119a0aa4593806bc557d2061af90e22f76')
    prior = blob('game/EchoJoin/before.sha256')
    delta = blob('game/EchoJoin/delta.sha256')
    if delta != blob('solo/TwinSummon/delta.sha256'):
        raise ValueError('EchoJoin 与 TwinSummon 的增量不一致')
    entry = blob('solo/Win15Walk/delta.sha256', '7536171a6be48207fcfcab3d775891b036d9559aa5a03e708bc437b3090bc743')
    proof = [f'commit {COMMIT}', f'patch {sha256(patch).hexdigest()}',
             'before ' + prior.decode().strip(), 'after ' + delta.decode().strip(),
             'tree files bytes candidate.sha256']
    candidates = {}
    for label, (parent, folder, pin) in LAYERS.items():
        before = blob(f'{folder}/candidate.sha256')
        after = blob(f'game/EchoJoin/{label}/candidate.sha256', pin)
        layer = dest / label
        files = readback(dest / 'parents' / parent, before, manifest)
        original = files[key]
        fixed = admission.adapt(original)
        if (admission.patch(original) != patch or manifest({key: original}) != prior or
                manifest({key: fixed}) != delta or fixed.count(admission.LINE) != 1):
            raise ValueError(f'{label}：回响补丁不符')
        files[key] = fixed
        if manifest(files) != after:
            raise ValueError(f'{label}：单项替换未得到预期工程')
        replay.write(layer, files, after)
        files = readback(layer, after, manifest)
        candidates[label] = files
        proof.append(f'{label} {len(files)} {sum(map(len, files.values()))} {pin}')

        # Reverse the actual on-disk candidate. Do not simply copy the original parents.
        reverted = files | {key: files[key].replace(admission.LINE, b'', 1)}
        if reverted[key] != original or manifest(reverted) != before:
            raise ValueError(f'{label}：回退与父本有差异')
        replay.write(layer / 'rollback', reverted, before)
        proof.append(f'{label}/rollback {len(reverted)} {sum(map(len, reverted.values()))} {sha256(before).hexdigest()}')

    walk, solo = candidates['Walk'], candidates['Solo']
    changed = {k: v for k, v in solo.items() if walk.get(k) != v}
    if walk.keys() != solo.keys() or key in changed or len(changed) != 25 or manifest(changed) != entry:
        raise ValueError('两棵修正树之间的差异偏离 Win15Walk 的 25 项入口适配')
    proof.append(f'Walk -> Solo identical {len(walk)-len(changed)} changed {len(changed)} delta.sha256 {sha256(entry).hexdigest()}')
    with (dest / 'verified.txt').open('xb') as out:
        out.write(('\n'.join(proof) + '\n').encode())
    print('PASS', dest / 'verified.txt', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', help='在 .agents/tmp/p4-game-restoreecho/ 下新建的目录名')
    args = parser.parse_args()
    os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1')
    try:
        run(args.name)
    except (OSError, ValueError, BadZipFile, subprocess.CalledProcessError) as error:
        parser.exit(1, f'{error}\n')
