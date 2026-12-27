"""Audit both frozen J26 trees and reconstruct both J51 input trees in new directories."""
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile
from compose import WORK, START, PINS, RT, files, digest, read, store, require

LOCKS = {'development':'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e',
         'release':'951819aa3da2fcd8b80f8c0e5279ad5de135cb62fddb27dca48c2ba01bfdb4b6'}
LAB = 'Assets/Resources/P4/j56/lab'


def audit(home, mode, proof):
    project = home/'Project'
    index = home/'candidate.sha256'
    require(digest(index) == LOCKS[mode], index)
    candidate = read(index)
    require(files(project) == candidate, 'candidate drift')
    start = home/'source.sha256'
    require(digest(start) == PINS[mode], 'J51 lock drift')
    baseline = read(start)
    require(baseline.keys() <= candidate.keys(), 'unexpected removal')
    delta = {k:v for k,v in candidate.items() if v != baseline.get(k)}
    store(proof/f'{mode}.sha256', delta)
    atlas = (project/RT/'Adventure/TownAtlas.cs').read_text('utf8')
    require('game.Summoner &&\n            (page == AtlasPage.Lobby || page == AtlasPage.Sword)' in atlas
            and 'if (TestSeatLocked(next)' in atlas and '!TestSeatLocked(AtlasPage.Lobby)' in atlas, 'seat lock')
    require('召唤师 · 单人测试' in (project/RT/'Features/roster/RosterHud.cs').read_text('utf8'), 'seat name')
    dll = (home/'DnfPixel.Campaign.dll').read_bytes()
    for symbol in [b'ToggleLab', b'DrawWardrobeLab', b'TurnLab', '动作检查'.encode('utf-16le')]:
        require((symbol in dll) == (mode == 'development'), symbol)
    rsp = (home/'compile.rsp').read_text('utf-8-sig').splitlines()
    require(('-define:DEVELOPMENT_BUILD' in rsp) == (mode == 'development'), 'compiler variant')
    require({line.strip('"') for line in rsp if line.startswith('"')} ==
            {(project/k).as_posix() for k in candidate if k.startswith(RT.as_posix()+'/') and k.endswith('.cs')},
            'mismatched compile list')
    return candidate


def isolation(root, dev, rel, proof):
    require(len(dev) == 2165 and len(rel) == 2154 and rel.keys() <= dev.keys(), 'variant files')
    extra = {k:v for k,v in dev.items() if k not in rel}
    require(all(k == LAB+'.meta' or k.startswith(LAB+'/') for k in extra), 'non-lab additions')
    require(not any(k.startswith(LAB) for k in rel), 'lab resources in release')
    changes = {k for k in rel if dev[k] != rel[k]}
    require(changes == {f'Assets/Resources/P4/j56/{role}/index.json' for role in ['summoner','swordsman']}, changes)
    for k in sorted(changes):
        book = json.loads((root/'Project'/k).read_bytes())
        require(len(book['clips']) == 5, k)
        count = 0
        for clip in book['clips']:
            for frame in clip['frames']:
                for field in ('key','grip','off'):
                    del frame[field]
                count += 1
        require(book == json.loads((root/'release/Project'/k).read_bytes()), 'unexplained frame data')
        print('Identical player layers without key/grip/off:',book['actor'],count,flush=True)
    print('Identical files',len(rel)-len(changes),'lab-only files',len(extra),flush=True)
    store(proof/'lab-only.sha256', extra)


def rollback(mode, proof):
    source = START/mode
    original = source/'j51-output.sha256'
    require(digest(original) == PINS[mode], original)
    baseline = read(original)
    require(files(source/'Project') == baseline, 'J51 source drift')
    archive = proof/f'rollback-{mode}.zip'
    restored = proof/mode/'Project'
    with zipfile.ZipFile(archive, 'x') as z:
        for name in sorted(baseline):
            data = (source/'Project'/name).read_bytes()
            require(hashlib.sha256(data).hexdigest() == baseline[name], name)
            z.writestr(zipfile.ZipInfo(name), data)
    with zipfile.ZipFile(archive) as z:
        require(z.namelist() == sorted(baseline), 'rollback names')
        z.extractall(restored)
    restored_files = files(restored)
    require(restored_files == baseline, 'rollback mismatch')
    store(restored.parent/'restored.sha256', restored_files)
    print('Rollback',archive.name,digest(archive),flush=True)


def prove(root):
    require(root.resolve() == root and root.is_relative_to(WORK),root)
    proof = Path(tempfile.mkdtemp(prefix='proof-',dir=root))
    print(proof, flush=True)
    dev = audit(root, 'development', proof)
    rel = audit(root/'release', 'release', proof)
    isolation(root,dev,rel,proof)
    for mode in LOCKS:
        rollback(mode,proof)
    print('PASS J26: read-only sealed inputs, mode isolation and J51 rollback',flush=True)


if __name__ == '__main__':
    prove(WORK)
