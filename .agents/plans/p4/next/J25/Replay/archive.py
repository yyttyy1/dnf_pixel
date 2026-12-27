"""Archive only a J25 lock with the full scripted route and matching replay."""
import csv
import itertools
import sys
from run import HERE, OUT, digest, manifest, expand


def compact(raw):
    header, *records = raw.decode().splitlines()
    groups = itertools.groupby((line.split(',') for line in records), key=lambda r: r[:3]+r[4:])
    rows = [header.replace('tick', 'start,end')]
    for key, group in groups:
        part = list(group)
        rows.append(','.join(key[:3] + [part[0][3], part[-1][3]] + key[3:]))
    reduced = ('\n'.join(rows)+'\n').encode()
    if expand(reduced) != raw:
        raise ValueError('lossy RLE')
    print(len(records), 'frames,', len(rows)-1, 'runs')
    return reduced


def export(run):
    folder = (OUT / run).resolve()
    if folder.parent != OUT or not folder.name.startswith('run-'):
        raise ValueError('use a frozen J25 run')
    if (folder/'stage').read_text()!='j25':
        raise ValueError('only frozen J25; do not replace J25 evidence with diagnostics or J26')
    for name in ['Replay.cs','Pilot.cs']:
        if (folder/name).read_bytes() != (HERE/name).read_bytes():
            raise ValueError('fixture changed: '+name)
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
    routes = list(csv.DictReader(data['results.csv'].decode().splitlines()))
    if len(routes)!=6 or any(r['result']!='PASS' or r['level']!='50' for r in routes):
        raise ValueError('incomplete results')
    dest = HERE / 'evidence'
    dest.mkdir(exist_ok=True)
    for name, raw in data.items():
        (dest / name).write_bytes(raw)
    proof = manifest(HERE, [dest / name for name in data] + [HERE / n for n in ('Replay.cs','Pilot.cs','run.py','archive.py')])
    (HERE / 'evidence.sha256').write_bytes(proof)
    print('exported', len(proof.splitlines()), digest(proof))


if __name__ == '__main__':
    export(sys.argv[1])
