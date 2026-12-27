"""Export compact, lossless input runs and the other four reports after a pinned replay."""
import itertools
from pathlib import Path
import sys
from run import HERE, OUT, digest, manifest


def compact(raw):
    header, *records = raw.decode().splitlines()
    groups = itertools.groupby((line.split(',') for line in records), key=lambda r: r[:3]+r[4:])
    rows = [header.replace('tick', 'start,end')]
    for key, group in groups:
        part = list(group)
        rows.append(','.join(key[:3] + [part[0][3], part[-1][3]] + key[3:]))
    rebuilt = [header]
    for row in rows[1:]:
        fields = row.split(',')
        for tick in range(int(fields[3]), int(fields[4])+1):
            rebuilt.append(','.join(fields[:3]+[str(tick)]+fields[5:]))
    if ('\r\n'.join(rebuilt)+'\r\n').encode() != raw:
        raise ValueError('lossy RLE')
    print(len(records), 'frames,', len(rows)-1, 'runs')
    return ('\n'.join(rows)+'\n').encode()


def export(run):
    folder = (OUT / run).resolve()
    if folder.parent != OUT or not folder.name.startswith('run-'):
        raise ValueError('use a frozen J23 run')
    data = {p: (folder / p).read_bytes() for p in ('source.sha256', 'inputs.sha256', 'outputs.sha256')}
    if data['source.sha256'] != (folder / 'after.sha256').read_bytes():
        raise ValueError('input changed')
    for line in data['outputs.sha256'].decode().splitlines():
        expected, name = line.split('  ')
        value = (folder / 'record' / name).read_bytes()
        if value != (folder / 'play' / name).read_bytes() or digest(value) != expected:
            raise ValueError('output changed: ' + name)
        if name == 'frames.csv':
            data['frames.rle.csv'] = compact(value)
        else:
            data[name] = value
    dest = HERE / 'evidence'
    dest.mkdir(exist_ok=True)
    for name, raw in data.items():
        (dest / name).write_bytes(raw)
    proof = manifest(HERE, [dest / name for name in data] + [HERE / n for n in ('Replay.cs','run.py','archive.py')])
    (HERE / 'evidence.sha256').write_bytes(proof)
    print('exported', len(proof.splitlines()), digest(proof))


if __name__ == '__main__':
    export(sys.argv[1])
