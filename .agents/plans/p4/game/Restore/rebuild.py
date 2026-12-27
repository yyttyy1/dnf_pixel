"""Reconstruct V11 through V13 from the archived J34 tree and the tested deltas."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import BadZipFile, ZipFile

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1] / 'archive'))
import restore

GAME = HERE.parent.relative_to(restore.ROOT).as_posix()
# Delta count, delta hash, full file count and original candidate.sha256 hash.
STAGES = {
    'V11': (90, '39e378fcfdf5169660f21db1ca6d0ac56fa7bede0d660299cf573cd1b7cc8a6a',
            1541, '1fa153fe78d33879b6a81067c9112a236ccc5f1786de32dea39738764b2c11bf'),
    'V12': (137, '566431895a7e674ae066b5ecc0a67f1f0d96d9beb5b055c1ee74430d5b73ec34',
            1651, 'a49965a75a2540892a3239ca768f4965cf2431c32fe67566bf1b17065574f236'),
    'V13': (143, 'c700dd690796010d42edd74738a04eb6ed28e739ff5e98794af16011d3d9a365',
            1769, 'c937cfffee83ac3d694a6104d7f28cc4eeb0de6ad4839e4f3f6bad08a22517c4'),
}


def manifest(files):
    return ''.join(f'{sha256(data).hexdigest()}  {path}\n'
                   for path, data in sorted(files.items())).encode('utf-8')


def apply(files, stage, git, ref):
    delta_count, pin, count, final = STAGES[stage]
    base = f'{GAME}/{stage}'
    delta_path = 'evidence/delta.sha256' if stage == 'V11' else 'delta.sha256'
    delta = restore.read_blob(git, ref, f'{base}/{delta_path}')
    if sha256(delta).hexdigest() != pin or len(delta.splitlines()) != delta_count:
        raise ValueError(f'{stage} 增量清单不符')
    paths = [line.split('  ', 1)[1] for line in delta.decode().splitlines()]
    if stage == 'V11':
        sources = json.loads((HERE / 'sources.json').read_bytes())
        changed = {path: (restore.read_blob(git, ref, sources[path]) if path in sources
                          else (HERE / 'V11' / path).read_bytes()) for path in paths}
    else:
        with ZipFile(BytesIO(restore.read_blob(git, ref, f'{base}/overlay.zip'))) as overlay:
            if sorted(overlay.namelist()) != sorted(paths):
                raise ValueError(f'{stage} 增量包路径不符')
            changed = {path: overlay.read(path) for path in paths}
    if manifest(changed) != delta or any(files.get(p) == b for p, b in changed.items()):
        raise ValueError(f'{stage} 增量内容不符')
    files.update(changed)
    candidate = manifest(files)
    if len(files) != count or sha256(candidate).hexdigest() != final:
        raise ValueError(f'{stage} 全量清单不符')
    if stage != 'V11' and restore.read_blob(git, ref, f'{base}/candidate.sha256') != candidate:
        raise ValueError(f'{stage} 与已存清单不符')
    return candidate


def rebuild(ref, dest=None):
    if dest:
        dest.mkdir(parents=True, exist_ok=True)
        if any(dest.iterdir()):
            raise ValueError(f'只允许导出到空目录：{dest}')
    files = restore.load('j34', ref)
    with subprocess.Popen(['git', 'cat-file', '--batch'], cwd=restore.ROOT,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as git:
        for stage in STAGES:
            candidate = apply(files, stage, git, ref)
            if dest:
                target = dest / stage
                restore.export(files, target / 'Project')
                with (target / 'candidate.sha256').open('xb') as out:
                    out.write(candidate)
            print(stage, len(files), sha256(candidate).hexdigest(), 'OK', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dest', nargs='?', type=Path, help='空目录；省略则只校验')
    parser.add_argument('--ref', default='HEAD', help='J34 及三版增量所在 Git 提交或树')
    args = parser.parse_args()
    try:
        rebuild(args.ref, args.dest)
    except (ValueError, OSError, BadZipFile) as error:
        parser.exit(1, f'{error}\n')
