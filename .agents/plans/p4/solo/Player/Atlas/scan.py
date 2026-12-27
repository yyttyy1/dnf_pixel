"""Read-only check of the J30 Windows build (Unity 2022.3, stripped v22 files)."""
import argparse
import collections
import hashlib
import re
import struct
from pathlib import Path


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def u32(b, i):
    return struct.unpack_from('<I', b, i)[0]


def text(b, i):
    end = i + 4 + u32(b, i)
    return b[i+4:end].decode('utf8'), (end+3) & ~3


def objects(path):
    b = path.read_bytes()
    require(b[8:12] == b'\0\0\0\x16' and b[16] == 0 and b[48:].startswith(b'2022.3.'), path)
    size, base = struct.unpack_from('>QQ', b, 24)
    pos = b.index(b'\0', 48) + 5
    require(size == len(b) and b[pos] == 0, path)
    types = []
    count = u32(b, pos+1)
    pos += 5
    for _ in range(count):
        t = u32(b, pos)
        types.append(t)
        pos += 39 if t == 114 else 23
    count = u32(b, pos)
    pos = (pos+7) & ~3
    result = {}
    for n in range(count):
        oid, start, length, idx = struct.unpack_from('<qQII', b, pos+24*n)
        require(oid not in result and base+start+length <= size, (path, oid))
        result[oid] = (types[idx], b[base+start:base+start+length])
    return result


def resource_map(managers):
    # BuildCampaign's fourth external file is resources.assets. Resolve by path ID,
    # not Texture.name: several different P4 folders have a 'dawn' or 'page0'.
    b, = [body for tid, body in managers.values() if tid == 147]
    pos, names = 4, {}
    for _ in range(u32(b, 0)):
        key, pos = text(b, pos)
        file_id, oid = struct.unpack_from('<iq', b, pos)
        pos += 12
        require(file_id == 4 and key not in names, key)
        names[key] = oid
    require(b[pos:] == bytes(4) and len(names) == len(set(names.values())), 'resource index')
    return names


def source(assets):
    pngs, shapes = {}, collections.Counter()
    for png in sorted(assets.rglob('*.png')):
        meta = png.with_suffix('.png.meta').read_bytes()
        shape = int(re.search(rb'\btextureShape: (\d+)', meta)[1])
        rel = png.relative_to(assets).as_posix()
        shapes[(rel.split('/')[0], shape)] += 1
        if not rel.startswith('Resources/P4/'):
            continue
        key = rel[len('Resources/'):-4].lower()
        require(key not in pngs, key)
        with png.open('rb') as f:
            head = f.read(24)
        require(head[:8] == b'\x89PNG\r\n\x1a\n' and head[12:16] == b'IHDR', png)
        pngs[key] = struct.unpack_from('>II', head, 16)
    print('source .png.meta', dict(shapes), 'P4', len(pngs))
    require(len(pngs) >= 176 and pngs['p4/finale/silencer'] == (2048, 1920), 'J30 source')
    return pngs


def scan(data, pngs, verbose):
    print('data', data.as_posix())
    assets = {}
    for src in sorted(data.iterdir()) + sorted((data/'Resources').iterdir()):
        if not (src.suffix == '.assets' or re.fullmatch(r'level\d+', src.name) or
                src.name in {'globalgamemanagers', 'unity default resources', 'unity_builtin_extra'}):
            continue
        objs = objects(src)
        counts = collections.Counter(t for t, _ in objs.values())
        print(src.name, 'objects', len(objs), 'Texture2D', counts[28], 'Cubemap', counts[89],
              'sha256', hashlib.sha256(src.read_bytes()).hexdigest())
        assets[src.name] = objs
    res = assets['resources.assets']
    keys = resource_map(assets['globalgamemanagers'])
    require(set(keys.values()) == set(res), 'incomplete resources.assets index')
    textures = {key for key, oid in keys.items() if res[oid][0] in (28, 89)}
    require(textures == pngs.keys(), ('P4 source vs package', textures ^ pngs.keys()))
    stream_size = (data/'resources.assets.resS').stat().st_size
    spans, failed, wrong_size = [], [], 0
    for key, dims in pngs.items():
        oid = keys[key]
        tid, b = res[oid]
        name, p = text(b, 0)
        require(key.endswith('/'+name.lower()), key)
        w, h, face_bytes, stripped, fmt, mips = struct.unpack_from('<6I', b, p+8)
        faces, dim, filt, _, _, u, v, z = struct.unpack_from('<8I', b, p+48)
        offset, length = struct.unpack_from('<QI', b, p+96)
        stream, _ = text(b, p+108)
        require(stream == 'resources.assets.resS' and 0 < length == face_bytes*faces and
                offset+length <= stream_size, (key, 'stream', stream, offset, length))
        spans.append((offset, offset+length))
        if (w,h) != dims:
            wrong_size += 1
        if ((w,h) != dims or (tid, faces, dim, stripped, mips, filt, u, v, z) !=
                (28, 1, 2, 0, 1, 0, 1, 1, 1) or fmt not in (3,4) or face_bytes != w*h*fmt):
            failed.append(key)
        if verbose or key.startswith('p4/finale/'):
            print(f'{key} id={oid} class={tid} src={dims[0]}x{dims[1]} '
                  f'packed={w}x{h}x{faces} fmt={fmt} bytes={length} offset={offset}')
    spans.sort()
    require(all(a[1] <= b[0] for a,b in zip(spans, spans[1:])), 'overlapping texture streams')
    print('P4', len(textures), 'resS', stream_size, 'dimension mismatches', wrong_size,
          'failed', len(failed), 'first failures', failed[:4])
    print('FAIL' if failed else 'PASS')
    return bool(failed)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project', type=Path, help='Unity project containing Assets/Resources/P4')
    cli.add_argument('data', type=Path, nargs='+', help='Campaign_Data folder(s)')
    cli.add_argument('--all', action='store_true', help='print every source and packaged P4 texture')
    args = cli.parse_args()
    pngs = source(args.project/'Assets')
    results = [scan(path, pngs, args.all) for path in args.data]
    raise SystemExit(int(any(results)))
