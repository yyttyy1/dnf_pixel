"""Run existing P85/P90 probes and P89 synthetic fixtures on the locked cumulative output."""
import argparse
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

sys.dont_write_bytecode = True
from build import HERE, PREP, RT, WORK, digest, merge, module, need


def copy_inputs(source, dest, rows, mirror=False):
    for key, expected in rows.items():
        code = key.endswith('.cs') and key.startswith((RT.as_posix() + '/', 'Assets/Scripts/Characters/'))
        art = mirror and key.startswith(('Assets/Resources/P4/mirror/', 'Assets/Resources/TownV02/'))
        if not (code or art and key.endswith(('.png','.bytes')) or key == 'Assets/Data/Campaign.json'):
            continue
        path = dest/key
        need(path.resolve() == path and path.is_relative_to(dest), key)
        data = (source/key).read_bytes()
        need(digest(data) == expected, key)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as writer:
            writer.write(data)


def driver(package):
    # Each original check.py imports its own sibling join.py or wire.py by basename.
    sys.path.insert(0, str(PREP/package))
    saved = {key: sys.modules.pop(key, None) for key in ('join','wire')}
    try:
        return module(package+'/check.py')
    finally:
        sys.path.pop(0)
        for key, obj in saved.items():
            sys.modules.pop(key,None)
            if obj is not None:
                sys.modules[key] = obj


def saves(source, dest, rows):
    copy_inputs(source, dest, rows)
    fixture = PREP/'P89/fixtures.zip'
    need(digest(fixture.read_bytes()) == 'a1be996b296b7f3e8f842b5f64e984de6d797d6edb5fdc3fc187cf91ca88d9d7',fixture)
    with ZipFile(fixture) as archive:
        for key in archive.namelist():
            path = dest/key
            need(path.resolve() == path and path.is_relative_to(dest) and path.relative_to(dest).parts[1]=='CampaignProfile', key)
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as writer:
                writer.write(archive.read(key))
    (dest/'Check.cs').write_bytes((HERE/'Archive.cs').read_bytes())
    module('../next/G08/check.py').compile_and_run(dest)


def check(source, tests):
    source = source.absolute()
    need(source.resolve(strict=True) == source and source.name == 'Project' and source.is_relative_to(WORK), source)
    manifest = (source.parent/'candidate.sha256').read_bytes()
    rows = merge.index(manifest)
    stages = merge.index((HERE/'stages.sha256').read_bytes())
    pin = stages['V15-Archives.sha256']
    need(digest(manifest) == pin and merge.fingerprint(source) == manifest, 'expected locked V15-Archives')
    out = Path(tempfile.mkdtemp(prefix='linked-',dir=WORK))
    print('P88',out,pin,flush=True)
    if 'mirror' in tests:
        dest = out/'Mirror/Project'
        copy_inputs(source,dest,rows,True)
        driver('P85').playback(dest)
        evidence = (dest/'play.tsv').read_text('utf-8-sig').splitlines()[1:]
        need(len(evidence)==252 and all('\tPASS\t' in line for line in evidence),'mirror playback incomplete')
    if 'journal' in tests:
        dest = out/'Journal/Project'
        driver('P90').linked(dest,source,pin)
        need((dest.parent/'results.txt').read_bytes()==(PREP/'P90/results.txt').read_bytes(),'journal results differ')
    if 'saves' in tests:
        saves(source,out/'Archives/Project',rows)
    need(merge.fingerprint(source)==manifest, 'changed candidate')
    print('PASS', *tests, flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    cli.add_argument('--only', choices=('mirror','journal','saves'))
    args = cli.parse_args()
    check(args.project, [args.only] if args.only else ['mirror','journal','saves'])
