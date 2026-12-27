"""Replay the independent Git overlays above V13; optional external overlays require a pinned manifest."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
from zipfile import BadZipFile, ZipFile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'Restore'))
import rebuild
from rebuild import restore


# Folder in game/: (parent, candidate.sha256 digest). Each parent is immutable.
LAYERS = {
    'V14': ('V13', 'b13a654ca6f2510ec50e3779f266faf47f5c3f551d0cf54dee2481ffc8ffa421'),
    'HubJoin': ('V13', 'e4a99db3aba304200fa79d1448aa8147196d4dc7c3dd68c18851d707f508f3d9'),
    'Party': ('V13', '32071e6de68dbda4d1e0a368cca98afc69379005d91590c3208eafe87663291c'),
    'SkinJoin/skin': ('V13', '6e5b75bc83e8880291f4964647487315acae108b8ac3bee5f9dbe92b0a9df555'),
    'SkinJoin/npc': ('SkinJoin/skin', '276efe6572ad0c2e198d9026c840e845afc7ea500088acadf6a8a628be8f63e6'),
}


def apply_v11(files, git, ref):
    # Restore/rebuild.py reads the V11 supplements from its own checkout. Here
    # the caller's --ref must also select the mapping and those 61 files.
    def blob(path):
        return restore.read_blob(git, ref, f'{rebuild.GAME}/{path}')

    count, pin, total, final = rebuild.STAGES['V11']
    delta = blob('V11/evidence/delta.sha256')
    if sha256(delta).hexdigest() != pin or len(delta.splitlines()) != count:
        raise ValueError('V11 增量清单不符')
    sources = json.loads(blob('Restore/sources.json'))
    paths = [line.split('  ', 1)[1] for line in delta.decode().splitlines()]
    changed = {path: (restore.read_blob(git, ref, sources[path]) if path in sources
                      else blob(f'Restore/V11/{path}')) for path in paths}
    if rebuild.manifest(changed) != delta or any(files.get(p) == b for p, b in changed.items()):
        raise ValueError('V11 增量内容不符')
    files.update(changed)
    if len(files) != total or sha256(rebuild.manifest(files)).hexdigest() != final:
        raise ValueError('V11 全量清单不符')


def overlay(parent, read, pin):
    candidate = read('candidate.sha256')
    if sha256(candidate).hexdigest() != pin:
        raise ValueError('完整清单 SHA-256 与指定指纹不符')
    delta = read('delta.sha256')
    with ZipFile(BytesIO(read('overlay.zip'))) as z:
        # Never extract ZIP paths. The complete pinned manifest is checked before writing.
        changed = {path: z.read(path) for path in z.namelist()}
        if not changed or len(changed) != len(z.namelist()) or rebuild.manifest(changed) != delta:
            raise ValueError('增量清单、路径或内容与 overlay.zip 不符')
    for path, data in changed.items():
        parts = path.split('/')
        if (parts[0] not in ('Assets', 'Config', 'Packages', 'ProjectSettings', 'Tools')
                or any(not re.fullmatch(r'[\w. -]+', s) or s.endswith((' ', '.')) for s in parts)):
            raise ValueError(f'无效的工程路径：{path}')
        if parent.get(path) == data:
            raise ValueError(f'非净增量或重复应用：{path}')
    files = {**parent, **changed}
    if len(set(p.casefold() for p in files)) != len(files) or rebuild.manifest(files) != candidate:
        raise ValueError('父本或合成结果与全量清单不符')
    return files, candidate


def write(dest, files, candidate):
    restore.export(files, dest / 'Project')
    target = dest / 'candidate.sha256'
    with target.open('xb') as stream:
        stream.write(candidate)
    if target.read_bytes() != candidate:
        raise ValueError(f'导出清单回读失败：{target}')
    print(f'export OK: {dest} ({len(files)} files)', flush=True)


def run(ref, dest, extras):
    if dest:
        dest.mkdir(parents=True, exist_ok=True)
        if any(dest.iterdir()):
            raise ValueError(f'只允许导出到空目录：{dest}')
    ref = subprocess.check_output(['git', 'rev-parse', '--verify', '--end-of-options', ref + '^{tree}'],
                                  cwd=restore.ROOT, text=True).strip()
    print(f'Git tree: {ref}', flush=True)
    files = restore.load('j34', ref)
    with subprocess.Popen(['git', 'cat-file', '--batch'], cwd=restore.ROOT,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as git:
        apply_v11(files, git, ref)
        for stage in ('V12', 'V13'):
            manifest = rebuild.apply(files, stage, git, ref)
        print(f'[Git] V13: {len(files)} {sha256(manifest).hexdigest()} OK', flush=True)
        trees = {'V13': files}
        manifests = {}
        layers = [(name, parent, None, pin) for name, (parent, pin) in LAYERS.items()]
        for name, parent, folder, pin in layers + extras:
            if parent not in trees:
                raise ValueError(f'{name}: 缺少父层 {parent}')
            if folder is None:
                def read(path):
                    return restore.read_blob(git, ref, f'{rebuild.GAME}/{name}/{path}')
            else:
                if (not re.fullmatch(r'[A-Za-z0-9_-]+', name)
                        or name.lower() in {p.split('/')[0].lower() for p in trees}):
                    raise ValueError(f'附加层名称无效或重复：{name}')
                def read(path):
                    return (Path(folder) / path).read_bytes()
            try:
                trees[name], manifests[name] = overlay(trees[parent], read, pin)
            except (ValueError, OSError, BadZipFile) as error:
                raise ValueError(f'{parent} -> {name}: {error}') from error
            source = 'Git' if folder is None else f'workspace: {folder}'
            print(f'[{source}] {parent} -> {name}: {len(trees[name])} {pin} OK', flush=True)
    if dest:
        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs = [pool.submit(write, dest / name, trees[name], data) for name, data in manifests.items()]
            for job in jobs:
                job.result()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dest', type=Path, nargs='?', help='目标空目录；不传则只校验')
    parser.add_argument('--ref', default='HEAD', help='归档所用 Git 提交或树')
    parser.add_argument('--extra', nargs=4, action='append', default=[],
                        metavar=('NAME', 'PARENT', 'DIR', 'SHA256'), help='显式追加已签出层，可重复')
    args = parser.parse_args()
    try:
        run(args.ref, args.dest, args.extra)
    except (ValueError, OSError, BadZipFile, subprocess.CalledProcessError) as error:
        parser.exit(1, f'{error}\n')
