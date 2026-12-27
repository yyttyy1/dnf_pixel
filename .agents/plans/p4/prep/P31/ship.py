"""Prepare, inspect or collect a P31 build. Never starts Unity/Player and never creates an archive."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys
sys.dont_write_bytecode = True
from isolated import (HERE, MONO, ROOTS, UNITY, WORK, command, digest, fresh, json_bytes,
                      local, manifest, need, plain, prepare, read, sha, tree)

DATA = 'Campaign_Data/'
MANAGED = DATA + 'Managed/'
BURST = 'Dusk Dojo_BurstDebugInformation_DoNotShip/Data/Plugins/x86_64/lib_burst_generated.txt'
POLICY = HERE/'win64-mono.txt'
ALLOW = frozenset(POLICY.read_text('utf8').splitlines())
SCRIPTS = {p[len(MANAGED):] for p in ALLOW if p.startswith((MANAGED+'Unity', MANAGED+'DnfPixel.')) or
           p == MANAGED+'Assembly-CSharp.dll'}
DOCS = ('玩法说明.txt', '已知限制.txt')


def metadata(managed, out):
    mono = MONO/'bin/mono.exe'
    lib = MONO/'lib/mono'
    cecil = lib/'gac/Mono.Cecil/0.11.1.0__0738eb9f132ed756/Mono.Cecil.dll'
    command(out, mono, lib/'4.5/csc.exe', '-nologo', '-r:'+str(cecil), HERE/'ReadRefs.cs')
    text = command(out, mono, 'ReadRefs.exe', managed).lstrip('\ufeff')
    (out/'references.tsv').write_bytes(text.encode())
    return {k:set(filter(None,v)) for k,*v in (s.split('\t') for s in text.splitlines())}


def check_layout(raw, files):
    errors = []
    extras = set(files) - ALLOW - {BURST}
    errors.extend('Unexpected: ' + x for x in sorted(extras))
    errors.extend('Missing: ' + x for x in sorted(ALLOW - files.keys()))
    errors.extend('Empty: ' + x for x in sorted(ALLOW.intersection(files)) if not (raw/x).stat().st_size)
    if DATA+'ScriptingAssemblies.json' in files:
        script = read(raw/DATA/'ScriptingAssemblies.json')
        names = set(script['names'])
        if len(names) != len(script['names']) or len(script['types']) != len(names):
            errors.append('Broken scripting registry')
        errors.extend('Unapproved registration: ' + p for p in sorted(names - SCRIPTS))
        errors.extend('Missing registration: ' + p for p in sorted(SCRIPTS - names))
        if DATA+'RuntimeInitializeOnLoads.json' in files:
            for item in read(raw/DATA/'RuntimeInitializeOnLoads.json')['root']:
                assembly = item['assemblyName']+'.dll'
                if assembly not in names or assembly not in SCRIPTS:
                    errors.append('Unapproved runtime initializer: ' + assembly)
    return errors


def scan(raw, files, out):
    issues = check_layout(raw, files)
    deps = metadata(raw/MANAGED, out)
    need({MANAGED+k+'.dll' for k in deps} == {p for p in files if p.startswith(MANAGED) and p.endswith('.dll')},
         'Invalid managed assembly names')
    for name, refs in deps.items():
        for dep in sorted(refs):
            if dep not in deps:
                issues.append(f'Unresolved: {name} -> {dep}')
            if MANAGED+dep+'.dll' not in ALLOW:
                issues.append(f'Unapproved reference: {name} -> {dep}')
    boot = (raw/DATA/'boot.config').read_text('utf-8-sig')
    if re.search(r'(?im)^\s*(?:player-connection-|(?:wait-for-(?:native|managed)-debugger|'
                 r'profiler-enable|script-debugging)\s*=\s*(?!0\b))', boot):
        issues.append('Development boot options')
    guids = re.findall('(?im)^build-guid=([0-9a-f]{32})$', boot)
    if len(guids) != 1:
        issues.append('Missing or duplicate build GUID')
    info = dict(raw=sha(manifest(files)), count=len(files), managed=len(deps),
                edges=sum(map(len, deps.values())), guid=guids[0] if guids else None,
                excluded=[BURST] if BURST in files else [], issues=issues, policy=digest(POLICY))
    (out/'audit.json').write_bytes(json_bytes(info))
    return info


def win64(path):
    with path.open('rb') as f:
        need(f.read(2) == b'MZ', 'Invalid Windows binary: ' + path.name)
        f.seek(60)
        f.seek(int.from_bytes(f.read(4), 'little'))
        need(f.read(6) == b'PE\0\0\x64\x86', 'Not Win64: ' + path.name)


def evidence(run, prepared, receipt):
    need(run.parent == WORK and run.name.startswith('run-'), 'Expected a fresh P31 copy')
    record = plain(run/'editor.json')
    need(digest(record) == receipt, 'Editor receipt mismatch')
    proof = read(record)
    required = dict(input=prepared, unity=UNITY, target='StandaloneWindows64', backend='Mono2x',
                    result='Succeeded', options=0, errors=0)
    for key, value in required.items():
        need(proof.get(key) == value, 'Editor receipt rejected: ' + key)
    need(re.fullmatch('[0-9a-fA-F]{32}', proof['guid']) and int(proof['guid'], 16), 'Invalid Editor build GUID')
    need(digest(plain(run/'prepared.sha256')) == prepared == sha(manifest(tree(local(run/'Project'), ROOTS))),
         'Prepared project changed')
    need(digest(plain(run/'raw.sha256')) == proof['raw'], 'Editor raw manifest mismatch')
    return proof


def copy_selected(run, raw, files, docs):
    need(not (run/'staged').exists(), 'Existing staging directory')
    expected = {k:files[k] for k in ALLOW}
    for doc in DOCS:
        need(plain(docs/doc).read_text('utf-8-sig').strip(), 'Empty player instructions: ' + doc)
        expected[doc] = digest(docs/doc)
    scratch = run/'collecting'
    scratch.mkdir()
    dst = scratch/'Player'
    for name in sorted(expected):
        target = dst/name
        target.parent.mkdir(parents=True, exist_ok=True)
        with plain((docs if name in DOCS else raw)/name).open('rb') as src, target.open('xb') as stream:
            shutil.copyfileobj(src, stream)
    need(tree(dst) == expected, 'Collected files differ')
    scratch.rename(run/'staged')
    return dict(files=len(expected), playerDigest=sha(manifest(expected)))


def stage(run, prepared, receipt, docs):
    run, docs = local(run), local(docs)
    need(not (run/'staged').exists(), 'Existing staging directory')
    proof = evidence(run, prepared, receipt)
    raw = local(run/'raw')
    files = tree(raw)
    need(sha(manifest(files)) == proof['raw'], 'Raw build changed since Editor')
    out = run/'checks'
    out.mkdir()
    report = scan(raw, files, out)
    need(not report['issues'], report['issues'])
    need(report['guid'] == proof['guid'].lower(), 'Different build GUID')
    for name in ALLOW:
        if not name.startswith(MANAGED) and name.endswith(('.exe', '.dll')):
            win64(raw/name)
    info = copy_selected(run, raw, files, docs)
    info.update(prepared=prepared, receipt=receipt, raw=proof['raw'], policy=report['policy'],
                path=str(run/'staged'), independentAudit='P20 required')
    (run/'collection.json').write_bytes(json_bytes(info))
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    prep = modes.add_parser('prepare')
    prep.add_argument('project', type=Path)
    prep.add_argument('--pin', required=True)
    inspect = modes.add_parser('inspect')
    inspect.add_argument('raw', type=Path)
    collect = modes.add_parser('stage')
    collect.add_argument('run', type=Path)
    collect.add_argument('--prepared', required=True)
    collect.add_argument('--receipt', required=True)
    collect.add_argument('--docs', type=Path, required=True)
    args = parser.parse_args()
    if args.mode == 'inspect':
        raw = local(args.raw)
        work = fresh('inspect-')
        info = scan(raw, tree(raw), work)
        info.update(workspace=str(work), scope='inventory only; no Editor proof')
    elif args.mode == 'prepare':
        run, info = prepare(args.project, args.pin)
        info.update(workspace=str(run))
    else:
        info = stage(args.run, args.prepared, args.receipt, args.docs)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return int(bool(info.get('issues')))


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit('P31 blocked: ' + str(exc))
