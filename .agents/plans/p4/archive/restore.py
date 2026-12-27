"""Restore a frozen P4 source tree from Git objects, independently of checkout EOLs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ARCHIVE = HERE.relative_to(ROOT).as_posix()
SNAPSHOTS = {
    'j34': (1488, 'a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78'),
    'sword': (1557, 'c86bbd6531145c14d6910fa43315ce944907832151519cd07de1a3731de943a6'),
}


def read_blob(git, ref, path):
    git.stdin.write(f'{ref}:{path}\n'.encode('utf-8'))
    git.stdin.flush()
    header = git.stdout.readline().split()
    if len(header) != 3 or header[1] != b'blob':
        raise ValueError(f'Git 中找不到文件：{path}')
    data = git.stdout.read(int(header[2]))
    if git.stdout.read(1) != b'\n':
        raise ValueError(f'Git 读取失败：{path}')
    return data


def load(name, ref):
    count, expected = SNAPSHOTS[name]
    files = {}
    with subprocess.Popen(['git', 'cat-file', '--batch'], cwd=ROOT,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as git:
        manifest = read_blob(git, ref, f'{ARCHIVE}/{name}.sha256')
        if sha256(manifest).hexdigest() != expected:
            raise ValueError(f'{name} 清单 SHA-256 不符')
        sources = json.loads(read_blob(git, ref, f'{ARCHIVE}/sources.json'))
        for line in manifest.decode('utf-8').splitlines():
            digest, path = line.split('  ', 1)
            source = sources.get(digest, path)
            data = read_blob(git, ref, source)
            if sha256(data).hexdigest() != digest:
                # Git normalizes some original CRLF files to LF on add.
                data = data.replace(b'\n', b'\r\n')
                if sha256(data).hexdigest() != digest:
                    raise ValueError(f'SHA-256 不符：{source} -> {path}')
            files[path] = data
    if len(files) != count:
        raise ValueError('文件数与冻结清单不符')
    return files


def export(files, dest):
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        raise ValueError(f'只允许导出到空目录：{dest}')
    for path, data in files.items():
        target = dest / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as out:
            out.write(data)
    actual = {p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()}
    if actual != files.keys():
        raise ValueError('导出文件集合与清单不符')
    for path, data in files.items():
        if (dest / path).read_bytes() != data:
            raise ValueError(f'导出回读失败：{path}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', choices=SNAPSHOTS)
    parser.add_argument('dest', nargs='?', type=Path, help='目标空目录；省略时仅校验')
    parser.add_argument('--index', action='store_true', help='提交前从 Git 暂存区校验或导出')
    args = parser.parse_args()
    try:
        files = load(args.name, '' if args.index else 'HEAD')
        if args.dest:
            export(files, args.dest)
    except (ValueError, OSError) as error:
        parser.exit(1, f'{error}\n')
    print(f'{args.name}: {len(files)} files OK, manifest SHA-256 {SNAPSHOTS[args.name][1]}')


if __name__ == '__main__':
    main()
