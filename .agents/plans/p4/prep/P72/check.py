"""Offline J26 + P30 + P57 + P72 check. All writes isolated by default."""
import argparse
from hashlib import sha256
from pathlib import Path
import importlib.util
import sys
import tempfile

sys.dont_write_bytecode = True
from wire import HERE, TMP, RT, RESOURCE, wire
from Art.review import review

BASE = TMP/'p4-j26'
WORK = TMP/'p4-prep-p72'
PREP = HERE.parent
J26 = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
PINS = {
    'P19/run.py': 'f7887fb3b6d2ba942aa6c425453c6b180e44e4fe23924acdf543556eea922015',
    'P15/Verify/ExpeditionFixture.cs': 'e6f79b613f3746b7e81f7140128ffcd8e07c2c009c21cba74f69bfd06013c062',
    'P15/Runtime/ExpeditionOwner.cs': '86531571e60e95ca88d4de136170bd83b58a35aea245dc19ad179c1d88bf1c62',
    'P30/Runtime/CampaignDataFolder.cs': '31f9a4ce8c06455371f075655ec4d56f091ede59373bb842c6e869548f236daf',
    'P30/M4Game.patch': '97e926280855074eb2f39eafc1dcff02ebb849488c2ee8b67dba777b849c1b46',
    'P57/wire.py': 'd14925afa2ce113e0e8c39fa1a73fb75d2ca02bd747325301738faa3a374ac81',
    'P57/Integration/AdventureUpgrade.cs': '1c4ab3424ac1ea0a3b21dd0180f49dc47965119ba4bd897f9ee1ba624862410f',
    'P57/Runtime/SideKeepsakes.cs': '3f51e6d2bd863499b15ecadafc3c6ed31aa7cac359a60097e63422cd0117f743',
    'P57/Runtime/SideRequest.cs': 'd02d8785cf1be5b4cb3e031fb6e80e9f94b14682740976446897ddfd1966c545',
    'P57/Runtime/SideStore.cs': '49fc75470c10e0d3d5b69b5f0a517ba13d69ad7bf405e720a19044c7797bd416',
}


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def record_ui(root):
    # The production classes compile unchanged. A second copy sends the same controls,
    # landmarks and atlas UVs to capture doubles instead of loading a Unity runtime.
    f = root/RT/'Features'
    parts = [(f/'story/StoryHud.cs').read_text('utf8'), (f/'keepsake_display/KeepsakeArt.cs').read_text('utf8')]
    lm = (f/'j09/LandmarkHud.cs').read_text('utf8')
    parts.append('using UnityEngine; namespace DnfPixel.Adventure { internal sealed partial class TownCanvas {\n'+
                 lm[lm.index('        internal static string LandmarkLayer'):lm.index('    public sealed partial class M4Game')]+'}')
    for i, text in enumerate(parts):
        s = text.replace('UnityEngine','Capture').replace('TownCanvas','RecordedCanvas').replace('M4Game','RecordedHud')
        (root/f'Ui{i}.cs').write_bytes(s.encode())


def main(record):
    if WORK.resolve()!=WORK: raise ValueError('Redirected scratch path')
    WORK.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='run-',dir=WORK))/'Project'
    root.mkdir()
    print(root,flush=True)
    inputs = []
    def pin(file,sha):
        if sha256(file.read_bytes()).hexdigest()!=sha: raise ValueError('Input drift: '+str(file))
        inputs.append(file)
    for n,h in PINS.items(): pin(PREP/n,h)
    p = module('p19',PREP/'P19/run.py')
    p.WORK, p.folder = WORK,root
    pin(BASE/'candidate.sha256',J26)
    pin(BASE/'compile.rsp','165a746700c33dafc340152aa37941c80c7605ec8430e55ee465b40a193fbafc')
    p.put(root/'base.rsp',BASE/'compile.rsp')
    town = Path('Assets/Resources/TownV02')
    images = [town/(name+'.bytes') for name in ('town_base','broken','repaired','chapter_decor',
                'Rumors/ferry','Rumors/ferry_rope','Rumors/ferry_lit')]
    for name,h in p.manifest(BASE/'candidate.sha256',J26).items():
        rel = Path(name)
        if rel in images or rel == p.DATA or rel.suffix=='.cs' and (rel.is_relative_to(RT) or rel.is_relative_to(p.CHAR)):
            path = BASE/'Project'/rel
            p.put(root/rel,path,h)
            inputs.append(path)
    inputs.extend([HERE/x for x in ('wire.py','check.py','Art/paint.py','Art/review.py','Art/atlas.json','Art/keepsakes.png')])
    inputs.extend(sorted((HERE/'Verify').glob('*.cs'))+sorted((HERE/'Runtime').glob('*.cs')))
    (root/'sources.sha256').write_bytes(''.join(f'{p.digest(x)}  {x.relative_to(TMP.parent).as_posix()}\n' for x in sorted(inputs)).encode())
    p.put(root/'run.py',HERE/'check.py')
    for n in PINS:
        if n.startswith('P15/'): p.put(root/n,PREP/n,PINS[n])
    p.put(root/RT/'Adventure/CampaignDataFolder.cs',PREP/'P30/Runtime/CampaignDataFolder.cs')
    patch = root/'M4Game.patch'
    patch.write_bytes((PREP/'P30/M4Game.patch').read_bytes().replace(b'game.ShowHomecoming = OpenHomecoming;',
        b'game.ShowHomecoming = first => world.OnHomecoming(first);'))
    p.patch(patch)
    module('p57',PREP/'P57/wire.py').wire(root,15)
    changed = wire(root)
    digests = ''.join(f'{p.digest(x)}  {x.relative_to(root).as_posix()}\n' for x in sorted(changed))
    (root/'changes.sha256').write_bytes(digests.encode())
    try: wire(root)
    except ValueError: pass
    else: raise ValueError('Duplicate overlay accepted')
    if any(file.read_bytes()!=data for file,data in changed.items()): raise ValueError('Duplicate altered staged files')
    for check in (HERE/'Verify').glob('*.cs'): p.put(root/check.name,check)
    record_ui(root)
    review(root,root/town,root/RESOURCE)
    p.build(True)
    p.invoke('play',['dotnet','Pairs.dll'])
    # Parallel compiler diagnostics can arrive in either order. Keep the actual
    # text, sorted by build and message, for a deterministic review report.
    evidence_text = []
    for tag in ('runtime','build','play'):
        data = (root/(tag+'.log')).read_text('utf8').splitlines()
        evidence_text += [tag+': PASS']+sorted(data)
    (root/'compile.txt').write_bytes(('\n'.join(evidence_text)+'\n').encode())
    reports = ['sources.sha256','changes.sha256','checks.tsv','images.txt','preview.png','compile.txt']
    evidence = HERE/'evidence'
    if record: evidence.mkdir(exist_ok=True)
    for name in reports:
        if record: p.put(evidence/name, root/name)
        elif p.digest(root/name)!=p.digest(evidence/name): raise ValueError('Report drift: '+name)
    print('PASS P72',p.digest(root/'sources.sha256'))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--record',action='store_true',help='write checked results to P72/evidence')
    main(cli.parse_args().record)
