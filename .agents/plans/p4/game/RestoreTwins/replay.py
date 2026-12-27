"""Rebuild WalkJoin and its private Win15Walk sibling from one Git commit."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
from types import ModuleType
from zipfile import BadZipFile


ROOT = Path(__file__).resolve().parents[5]
P4 = '.agents/plans/p4'
WORK = ROOT / '.agents/tmp/p4-game-restoretwins'
# Read the four existing helpers from the same commit as the content. Only these
# exact scripts may run, even when the caller supplies a different --ref.
HELPERS = {
    'restore': ('archive/restore.py', '98f40dc76a8023ab58315d9c540852b4f1152a670d36ddcb3c052ac032f5440b'),
    'rebuild': ('game/Restore/rebuild.py', '45503c7858ba8b904e38a3152d8c9fa252ec86e573607f3fe1f905f2f6570217'),
    'next_layer': ('game/RestoreNext/next.py', '175f91dedf25acd1ca1d0e0e18392833858f9b924c4a9fb0dbde63ed27fa7da0'),
    'entry': ('solo/Win15Ready/entry.py', 'de7e93bf4aac43023842ed102919c989976d543caf19058f5057dd25ff4c3a0d'),
}
# Linear merges, not the similarly named standalone Party or SkinJoin branches.
LAYERS = {
    'V14': 'b13a654ca6f2510ec50e3779f266faf47f5c3f551d0cf54dee2481ffc8ffa421',
    'Merge14/Hub': '1c7e36b94e4a4915b5e2693d37d7ace4fa95f6669d8b2be3a9cf0679a7c0a9c4',
    'Merge14/Market': '460f6e547e82792cf73b6023fb9e958b277c7bf9127ed3d785ef049bb113d617',
    'Join15/Party': '9424259dac08108f3d5b208be222d278d8338e36fe3f5621c7baf7c7876d7c7a',
    'Join15/Town': 'b380742994aa97f8a42a99b04daed6b347b362352c7f10b340b0ef2f52c502f4',
    'Join15/Mirror': 'b85670119536c8ea129c141d0f5aedacd0d108d324ede887b718880bde8e2834',
    'Extend15/Pace': '44a257f3e45cb2b20023a9ecd4c8c48b67e015aaab3650cc76cc8019e63900c5',
    'Extend15/Summit': '89b72fa0e651c57fef5fc880bf634e92c5e385d0810826e3b7216fbdd3aa9772',
    'WalkJoin': '7a0430658ed83edd2faee68b3c67015d103378004f3298741388b78ca8acf0b7',
}
FINAL = 'e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def helper(name, commit):
    path, pin = HELPERS[name]
    source = git('cat-file', 'blob', f'{commit}:{P4}/{path}')
    if sha256(source).hexdigest() != pin:
        raise ValueError(f'归档脚本与冻结版本不符：{path}')
    module = ModuleType(name)
    module.__file__ = str(ROOT / P4 / path)
    sys.modules[name] = module  # Restore and RestoreNext import their predecessors by name.
    exec(compile(source, path, 'exec'), vars(module))
    return module


def run(name, ref, parent_only):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,32}', name) or WORK.resolve() != WORK:
        raise ValueError('仅允许独占临时区内的新目录名（1–32 位英数字、下划线、短横线）')
    dest = WORK / name
    if dest.exists() or dest.is_symlink():
        raise ValueError(f'拒绝复用已有目录：{dest}')
    commit = git('rev-parse', '--verify', '--end-of-options', ref + '^{commit}').decode().strip()
    proof = [f'commit {commit}', 'layer delta files candidate.sha256']
    print(proof[0], flush=True)
    restore = helper('restore', commit)
    rebuild = helper('rebuild', commit)
    replay = helper('next_layer', commit)
    with subprocess.Popen(['git', 'cat-file', '--batch'], cwd=ROOT,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as batch:
        def read(path):
            return restore.read_blob(batch, commit, f'{P4}/{path}')

        if not parent_only:
            entry = helper('entry', commit)
            candidate = read('solo/Win15Walk/candidate.sha256')
            delta = read('solo/Win15Walk/delta.sha256')
            if sha256(candidate).hexdigest() != FINAL or len(candidate.splitlines()) != 2065:
                raise ValueError('Win15Walk 冻结清单指纹或数量不符')

        files = restore.load('j34', commit)
        proof.append(f'J34 - {len(files)} {restore.SNAPSHOTS["j34"][1]}')
        for layer, (count, _, total, pin) in rebuild.STAGES.items():
            if layer == 'V11':
                replay.apply_v11(files, batch, commit)
            else:
                rebuild.apply(files, layer, batch, commit)
            proof.append(f'{layer} {count} {total} {pin}')
        for layer, pin in LAYERS.items():
            before = files
            try:
                files, manifest = replay.overlay(before, lambda p: read(f'game/{layer}/{p}'), pin)
            except (BadZipFile, ValueError) as error:
                raise ValueError(f'{layer}：{error}') from error
            count = sum(before.get(p) != b for p, b in files.items())
            proof.append(f'{layer} {count} {len(files)} {pin}')

    dest.mkdir(parents=True, exist_ok=False)
    replay.write(dest / 'WalkJoin', files, manifest)
    proof.append(f'WalkJoin readback {len(files)} files {sum(map(len, files.values()))} bytes')
    if not parent_only:
        changes = entry.edits(dest / 'WalkJoin/Project')
        if len(changes) != 25 or not changes.keys() <= files.keys() or rebuild.manifest(changes) != delta:
            raise ValueError('单机适配须恰好替换 Win15Walk/delta.sha256 的 25 项')
        if any(files[k] == b for k, b in changes.items()):
            raise ValueError('单机适配含重复应用项')
        solo = files | changes
        if rebuild.manifest(solo) != candidate:
            raise ValueError('单机适配结果与 Win15Walk/candidate.sha256 不符')
        replay.write(dest / 'Win15Walk', solo, candidate)
        proof.append(f'Win15Walk {len(changes)} {len(solo)} {FINAL}')
        proof.append(f'Win15Walk readback {len(solo)} files {sum(map(len, solo.values()))} bytes')
        proof.append(f'Win15Walk delta.sha256 {sha256(delta).hexdigest()}')
    with (dest / 'verified.txt').open('xb') as out:
        out.write(('\n'.join(proof) + '\n').encode())
    print(proof[-1], 'OK', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', help='新目录名，位于 .agents/tmp/p4-game-restoretwins 下')
    parser.add_argument('--ref', default='HEAD', help='包含全部输入的 Git 提交')
    parser.add_argument('--parent-only', action='store_true', help='独立还原 WalkJoin 父本')
    args = parser.parse_args()
    try:
        run(args.name, args.ref, args.parent_only)
    except (ValueError, OSError, BadZipFile, subprocess.CalledProcessError) as error:
        parser.exit(1, f'{error}\n')
