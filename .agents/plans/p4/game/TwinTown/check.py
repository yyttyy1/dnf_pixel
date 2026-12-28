"""Read the merged solo entry with the existing Win64 source and resource gates, without staging a build."""
import json, sys
from pathlib import Path
from port import HERE, P4, PINS
from ready import TMP, need, read, sha, manifest, listing

sys.path.insert(0,str(P4/'solo/TwinBuild'))
import twin


def verify(run):
    need(run.parent==TMP/'p4-game-twintown' and run.resolve(strict=True)==run and run.name.startswith('merge-'),run)
    solo = run/'Solo'
    project = solo/'Project'
    data = manifest(solo/'candidate.sha256')
    pin = sha(listing(data))
    need(twin.check_delta(data,pin)==manifest(solo/'delta.sha256'),'source scope')
    twin.entry_gate(project,True)
    art = twin.verify_solo.resources(project,run/'qa/Solo')
    expected = json.loads(read(P4/'solo/Win15Walk/resources.json','83e9d1094a7e2bf59784816a6f6f01496814dc078d2041b5d96053d328a7e148'))
    expected['guids'] += 6
    need(art==expected,'resource or GUID drift')
    print('PASS solo Win64 source gates',pin,'GUIDs',art['guids'],'textures',art['textures'],'sounds',art['audio'])
    for name in PINS:
        table = manifest(run/name/'candidate.sha256')
        if (HERE/name/'candidate.sha256').exists():
            need(manifest(HERE/name/'candidate.sha256')==table, name)
        need(read(run/'qa'/name/'groups.json')==read(run/'qa/Solo/groups.json'),name)
        print(name,sha(listing(table)),len(table))


if __name__=='__main__': verify(Path(sys.argv[1]).absolute())
