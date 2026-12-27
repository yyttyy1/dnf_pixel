"""Read-only J16 rejection, positive fixture inventory and no-overwrite/rejection tests."""
import sys
sys.dont_write_bytecode = True
from isolated import J16, ROOTS, TMP, references
from ship import (ALLOW, BURST, DATA, DOCS, HERE, MANAGED, MONO, SCRIPTS, check_layout, command,
                  copy_selected, evidence, fresh, json_bytes, manifest, need, scan, sha, tree, win64)


def rejected(fn, why):
    try:
        fn()
    except (OSError, ValueError) as error:
        need(why in str(error), error)
    else:
        raise ValueError('Unexpected pass: ' + why)


def fixtures(run):
    raw, docs = run/'模拟原件', run/'说明'
    docs.mkdir()
    for doc in DOCS:
        (docs/doc).write_bytes('P31 路径与清单模拟，无法运行，无实机结论。'.encode())
    records = {DATA+'ScriptingAssemblies.json': json_bytes(dict(names=sorted(SCRIPTS), types=[2]*len(SCRIPTS))),
               DATA+'RuntimeInitializeOnLoads.json':json_bytes(dict(root=[dict(assemblyName='DnfPixel.Campaign')])),
               DATA+'boot.config':b'wait-for-native-debugger=0\nbuild-guid=00000000000000000000000000000000\n'}
    for path in sorted(ALLOW | {BURST}):
        dest = raw/path
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not path.startswith(MANAGED):
            dest.write_bytes(records.get(path, b'P31 MOCK NOT EXECUTABLE\n'))
    mono, lib = MONO/'bin/mono.exe', MONO/'lib/mono'
    command(run, mono, lib/'4.5/csc.exe','-nologo',
            '-r:'+str(lib/'gac/Mono.Cecil/0.11.1.0__0738eb9f132ed756/Mono.Cecil.dll'), HERE/'Fixture.cs')
    command(run, mono, 'Fixture.exe', *[raw/p for p in sorted(ALLOW) if p.startswith(MANAGED)])
    return raw, docs


def main():
    run = fresh('fixture-')
    print(run, flush=True)
    historical = J16/'Builds/Campaign'
    out = run/'j16'
    out.mkdir()
    old = scan(historical, tree(historical), out)
    need(old['raw'] == '43c0b2bbe9f0093a336309781a1b03716d695e2bb93667b0ab6895959225ad3b', 'Historical input')
    need('Unapproved registration: MCPForUnity.Runtime.dll' in old['issues'] and
         'Unapproved reference: MCPForUnity.Runtime -> Newtonsoft.Json' in old['issues'], old)
    for path in ALLOW:
        if not path.startswith(MANAGED) and path.endswith(('.exe', '.dll')):
            win64(historical/path)
    graph = {k:set(filter(None,v)) for k,*v in (s.split('\t') for s in (out/'references.tsv').read_text('utf8').splitlines())}
    roots = {s[:-4] for s in SCRIPTS}
    while new := {x for k in roots for x in graph[k]} - roots:
        roots.update(new)
    need(graph.keys() - roots == {'MCPForUnity.Runtime','Newtonsoft.Json'}, 'Runtime dependency closure changed')
    dev = TMP/'p4-j50/run-6xsufltr/development/Project'
    files = tree(dev, ROOTS)
    need(sha(manifest(files)) == 'e3e3d1a78821e2b269ef831a669a713fed700968574f10dce5e8874bb3979edf','J50 input')
    rejected(lambda:references(dev,files), 'Development asset: Assets/Resources/P4/j56/lab')
    raw, docs = fixtures(run)
    files = tree(raw)
    result = scan(raw, files, run)
    need(not result['issues'], result)
    need(not (run/'editor.json').exists(), 'Fixture must not have Editor evidence')
    rejected(lambda:evidence(run,'',''), 'Expected a fresh P31 copy')
    rejected(lambda:win64(raw/'Campaign.exe'), 'Invalid Windows binary')
    for key in ['UnityPlayer.dll',MANAGED+'DnfPixel.Characters.dll', 'MonoBleedingEdge/etc/mono/4.5/settings.map',
                DATA+'Plugins/x86_64/lib_burst_generated.dll',DATA+'resources.resource']:
        need('Missing: '+key in check_layout(raw,{k:v for k,v in files.items() if k!=key}),key)
    for extra in ['Save.json',DATA+'Test.pdb',MANAGED+'Unknown.dll',BURST+'/other']:
        need('Unexpected: '+extra in check_layout(raw,{**files, extra:''}),extra)
    missing = run/'missing'
    missing.mkdir()
    rejected(lambda:copy_selected(run,raw,files,missing), DOCS[0])
    staged = copy_selected(run,raw,files,docs)
    rejected(lambda:copy_selected(run,raw,files,docs), 'Existing staging directory')
    player = tree(run/'staged/Player')
    need(player.keys() == ALLOW.union(DOCS) and tree(raw) == files, 'Incorrect selection / modified raw')
    # Separate, partial copies for broken reference and boot flag. Preserve the original fixture and staging.
    broken = run/'broken'
    for path in files:
        if path == MANAGED+'DnfPixel.Characters.dll':
            continue
        target = broken/path
        target.parent.mkdir(parents=True,exist_ok=True)
        data = (raw/path).read_bytes()
        if path == DATA+'boot.config':
            data += b'script-debugging=1\n'
        target.write_bytes(data)
    b = run/'failed'
    b.mkdir()
    failure = scan(broken,tree(broken),b)
    need('Unresolved: DnfPixel.Campaign -> DnfPixel.Characters' in failure['issues'] and
         'Development boot options' in failure['issues'],failure)
    report = dict(J16=old, J50Dev='rejected lab', mock=result, copied=staged,
                  broken=failure['issues'], unity='NOT_RUN', player='NOT_RUN')
    (run/'check.json').write_bytes(json_bytes(report))
    print(json_bytes(report).decode())


if __name__ == '__main__':
    main()
