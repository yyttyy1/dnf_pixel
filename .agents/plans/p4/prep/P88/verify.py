"""Read-only validation of a three-map cumulative copy built with --extras."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

sys.dont_write_bytecode = True
from build import ADV, HERE, PREP, RT, WORK, digest, merge, need


def replay(p, out):
    sources = [p/ADV/(name+'.cs') for name in ('FerryContract','FerryRoutes','MistContract','MistVoyage',
               'LanternContract','LanternRoute','MirrorFrame','MirrorRun','QuayWalk')]
    sources += [p/RT/'Features/side_adventures/SideKeepsakes.cs',p/RT/'Features/keepsake_display/KeepsakeReader.cs',
                HERE/'Replay.cs',out/'Link.cs',out/'Navigation.cs']
    (out/'Link.cs').write_bytes((PREP/'P56/Linked.cs.in').read_bytes())
    # Expose only the actual QuayWalk partial and EchoLedger's room IDs at the headless boundary.
    journal = (p/ADV/'JournalRoute.cs').read_text('utf8')
    prefix = journal[:journal.index('    internal sealed partial class WorldDriver')]
    ledger = (p/RT/'Progression/EchoLedger.cs').read_text('utf8')
    rooms, = [s for s in ledger.splitlines() if 'string[] Rooms =' in s]
    (out/'Navigation.cs').write_bytes((prefix + '}\nnamespace DnfPixel.Progression { internal sealed class EchoLedger {\n'
                                      + rooms + '\n} }\n').encode())
    res = p/'Assets/Resources/TownV02'
    for name in ['Mist/mist-east', 'Mist/mist-west', 'Quay/bell_quay_walkmask', 'Quay/bell_quay_objects']:
        file = res/(name+'.bytes')
        (out/file.name).write_bytes(file.read_bytes())
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    flags = ['/nologo','/nostdlib+','/utf8output','/langversion:9','/target:exe','/out:Probe.dll','/main:CumulativeProbe']
    flags += [f'/r:"{ref}"' for ref in sorted(refs.glob('*.dll'))] + [f'"{src}"' for src in sources]
    (out/'test.rsp').write_bytes('\n'.join(flags).encode('utf-8-sig'))
    (out/'Probe.runtimeconfig.json').write_bytes(json.dumps({'runtimeOptions':{'tfm':'net8.0',
        'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}).encode())
    merge.run(out,'dotnet',csc,'/noconfig','@test.rsp')
    with (out/'replay.log').open('wb') as log:
        merge.run(out,'dotnet','Probe.dll',stdout=log,timeout=25)
    print((out/'replay.log').read_text('utf8'),end='')


def resources(p, rows):
    # Check actual asset import identities; duplicate GUIDs silently break one consumer in Unity.
    guid = {}
    for name in rows:
        if name.endswith('.meta'):
            data = (p/name).read_bytes()
            match = re.search(rb'^guid: ([a-f0-9]{32})\s*$',data,re.M)
            need(match and (p/name[:-5]).exists(), name)
            key = match[1]
            need(key not in guid, f'duplicate guid {guid.get(key)} and {name}')
            guid[key] = name
    for folder in [ADV,RT/'Features/side_adventures',RT/'Features/keepsake_display']:
        for source in (p/folder).glob('*.cs'):
            need(source.with_suffix('.cs.meta').is_file(),source)
    bank = (p/ADV/'SoundBank.cs').read_text('utf8')
    for key in ('Mist','Lantern','Mirror'):
        clips = list((p/'Assets/Resources/CampaignSounds').glob('*'+key+'*.wav'))
        need(clips and all(bank.count('"'+clip.stem+'"') == 1 for clip in clips), key+' sound registration')
    print('PASS',len(guid),'unique GUIDs; three sound banks present')


def verify(p):
    p = p.absolute()
    need(p.resolve(strict=True) == p and p.is_relative_to(WORK) and p.name == 'Project', p)
    data = (p.parent/'candidate.sha256').read_bytes()
    need(merge.fingerprint(p) == data,'candidate drift')
    print('checking',digest(data),flush=True)
    out = Path(tempfile.mkdtemp(prefix='replay-',dir=WORK))
    print(out,flush=True)
    replay(p,out)
    resources(p,merge.index(data))
    need(merge.fingerprint(p) == data,'verification changed the candidate')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    verify(cli.parse_args().project)
