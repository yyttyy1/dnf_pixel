"""Replay the tested P78 release delta on a new, private J34 working tree."""
from hashlib import sha256
from pathlib import Path
import argparse
import tempfile

HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
TMP = P4.parents[1] / 'tmp'
WORK = TMP / 'p4-game-v11'
BASE = TMP / 'p4-j34'
OLD = TMP / 'p4-prep-p74/joined'
NEW = TMP / 'p4-prep-p78/p74'
J34 = 'a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78'
V11 = '1fa153fe78d33879b6a81067c9112a236ccc5f1786de32dea39738764b2c11bf'
P74 = 'ddf3432df8ca203170e1130e0f4172016fffe9a5107c16f3b379397d27805101'
P78 = 'ae14c2e61dc6dde71c6c79b5197a50c434d1e702d060b54ecff5689acb23a953'
RT = 'Assets/Campaign/Runtime/'
VIEW = RT + 'Adventure/CombatSliceView.cs'
GUIDE = RT + 'Features/guide/GuideHud.cs'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def encode(files):
    return ''.join(f'{v}  {k}\n' for k, v in sorted(files.items())).encode()


def checked(path, pin):
    data = path.read_bytes()
    need(digest(data) == pin, path)
    return data


def manifest(home, pin):
    lines = checked(home / 'candidate.sha256', pin).decode().splitlines()
    return {k: h for h, k in (line.split('  ', 1) for line in lines)}


def tree(project):
    return {f.relative_to(project).as_posix(): digest(f.read_bytes())
            for f in project.rglob('*') if f.is_file()}


def replace_once(text, old, new):
    need(text.count(old) == 1, old)
    return text.replace(old, new)


def merge(key, current, original, incoming):
    # Keep J34's lifetime guard above ReleaseHuntArt and its repaired-route hint.
    # Reversing the additions must give byte-identical P74 and P78 inputs.
    if key == GUIDE:
        hint = 'if (id == "bridge" || id == "clock") return '
        before = next(line for line in original.splitlines() if hint in line)
        after = next(line for line in current.splitlines() if hint in line)
        need(replace_once(original, before, after) == current, key)
        return replace_once(incoming, before, after)
    need(key == VIEW, key)
    # Preserve J34's generated warning sprite ownership in the entire view tail.
    boundary = '            if (view.Warning'
    begin = '        internal string AppearanceIssue'
    head = '            public Rect WarningBounds;'
    text = incoming
    for marker, extra in [(begin, '        private bool disposed;'),
                          (head, '            // These generated sprites outlive their renderers during scene teardown.')]:
        addition = current[current.index(extra):current.index(marker)]
        original = replace_once(original, marker, addition + marker)
        text = replace_once(text, marker, addition + marker)
    release = '            ReleaseHuntArt();'
    need(original[:original.index(boundary)] == current[:current.index(boundary)], key)
    need(incoming[incoming.index(boundary):].replace(release + '\n', '') == original[original.index(boundary):], key)
    tail = current[current.index(boundary):]
    last = '            mine.Dispose(); rift.Dispose(); court.Dispose();'
    return text[:text.index(boundary)] + replace_once(tail, last, release + '\n' + last)


def changes(base):
    prior, added = manifest(OLD, P74), manifest(NEW, P78)
    keys = {k for k, v in added.items() if prior.get(k) != v}
    need(len(keys) == 90 and prior.keys() <= added.keys(), 'P78 delta')
    need({k for k in keys if base.get(k) != prior.get(k)} == {VIEW, GUIDE}, 'J34 changes')
    delta = {}
    for k in sorted(keys):
        data = checked(NEW/'Project'/k, added[k])
        if k in (VIEW, GUIDE):
            current = checked(BASE/'Project'/k, base[k])
            original = checked(OLD/'Project'/k, prior[k])
            newline = '\r\n' if b'\r\n' in data else '\n'
            delta[k] = merge(k, *(src.decode().replace('\r\n', '\n') for src in
                                   (current, original, data))).replace('\n', newline).encode()
        else:
            delta[k] = data
    return delta


def build(out, rollback=None):
    need(out.is_relative_to(WORK) and out.resolve() == out and not (out/'candidate.sha256').exists(), out)
    base = manifest(BASE, J34)
    delta = changes(base)
    hashes = {k: digest(v) for k, v in delta.items()}
    files = {**base, **hashes}
    need(len(files) == 1541 and digest(encode(files)) == V11, 'unexpected V11 delta')
    need(tree(BASE/'Project') == base, 'J34 drift')
    if rollback:
        need(rollback.is_relative_to(WORK) and rollback.resolve() == rollback, rollback)
        need(manifest(rollback, digest(encode(files))) == tree(rollback/'Project'), 'source drift')
        files = base
    proj = out/'Project'
    proj.mkdir(parents=True, exist_ok=False)
    for k, h in files.items():
        if rollback:
            data = checked((BASE if k in delta else rollback)/'Project'/k, h)
        else:
            data = delta[k] if k in delta else checked(BASE/'Project'/k, h)
        dst = proj/k
        dst.parent.mkdir(exist_ok=True, parents=True)
        with dst.open('xb') as f:
            f.write(data)
    need(tree(proj) == files, 'copy mismatch')
    if not rollback:
        (out/'delta.sha256').write_bytes(encode(hashes))
    (out/'candidate.sha256').write_bytes(encode(files))
    print('PASS', 'J34 restored' if rollback else 'V11', out, len(files), digest(encode(files)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--initial', action='store_true')
    mode.add_argument('--rollback', type=Path, help='signed V11 parent directory')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=not args.initial)
    build(WORK if args.initial else Path(tempfile.mkdtemp(dir=WORK, prefix='run-')),
          args.rollback.absolute() if args.rollback else None)
