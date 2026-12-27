"""Reproduce the P82 test on a verified P78 + P80 subset, or compare an assembled project."""
from pathlib import Path
from hashlib import sha256
from runpy import run_path
import argparse, shutil, sys, tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
AGENTS = HERE.parents[3]
TMP = AGENTS/'tmp'
WORK = TMP/'p4-prep-p82'
RT = Path('Assets/Campaign/Runtime')
BUILD = PREP.parent/'next/G08/check.py'
DEV = PREP.parent/'next/J56/check.py'
P80 = TMP/'p4-prep-p80/build-ad63cws_'
PIN = {
    TMP/'p4-j30/candidate.sha256':'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c',
    TMP/'p4-prep-p78/candidate.sha256':'f02288c778998db459ef26817222d55db5c3fd0e20996dec6c132a270fea8e50',
    P80/'candidate.sha256':'db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0',
    PREP/'P13/Checks/RaidPilot.cs':'c6c33d4e65600a5f77dfd3493cce7cd7155c39b1a9d330343e9470ba0ad543c8',
    PREP/'P16/Checks/RaidProfiles.cs':'f41fe8c75b1fc256e9fda9c4e3887cb0db00e2a80dadbcdacc75e60fc2bfdc57',
}


def digest(f): return sha256(f.read_bytes()).hexdigest()


def require(ok, msg):
    if not ok: raise ValueError('P82: '+str(msg))


def manifest(mapping):
    return ''.join(f'{v}  {k}\n' for k,v in sorted(mapping.items())).encode()


def stage(folder, compare):
    rows = {}
    def verify(f, expected=None):
        h = digest(f)
        require(expected is None or h == expected, f)
        rows[f.relative_to(AGENTS).as_posix()] = h
    for f,h in PIN.items(): verify(f,h)
    join = PREP/'P80/join.py'
    for f in (BUILD, DEV, DEV.parent/'apply.py', join): verify(f)
    p80 = run_path(str(join))
    for name in p80['LAYERS']: verify(PREP/name/'wire.py')
    src = TMP/'p4-prep-p78/Project'
    hashes = p80['listing'](src.parent/'candidate.sha256')
    used = {p.as_posix() for p in p80['sources']()} | {'Assets/Data/Campaign.json'}
    used.update(n for n in hashes if n.endswith('.cs') and n.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')))
    for n in sorted(used):
        verify(src/n, hashes[n]); (folder/n).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(src/n,folder/n)
    p80['apply'](folder)
    production = p80['listing'](P80/'candidate.sha256')
    for f in sorted((folder/'Assets').rglob('*')):
        if f.is_file() and f.suffix in ('.cs','.json'):
            name = f.relative_to(folder).as_posix()
            rows['P80/'+name] = digest(f)
            require(production.get(name)==digest(f), 'pinned P80 mismatch: '+name)
            if compare: require(digest(compare/name) == digest(f), 'P80 assembled drift: '+name)
    (folder/'inputs.sha256').write_bytes(manifest(rows))
    wire = run_path(str(HERE/'wire.py'))['apply']
    def must_refuse():
        old = {f:digest(f) for f in (folder/RT).rglob('*.cs*')}
        try: wire(folder)
        except ValueError: pass
        else: raise ValueError('accepted a conflicting copy')
        require(old == {f:digest(f) for f in (folder/RT).rglob('*.cs*')}, 'mutated on refusal')
    conflict = folder/RT/'Adventure/SummonBar.cs'
    content = conflict.read_bytes()
    conflict.write_bytes(content.replace(b'var id = game.Battle.SummonSlot(i);', b'/* upstream change */'))
    must_refuse()
    conflict.write_bytes(content)
    changes = wire(folder)
    must_refuse()
    (folder/'changes.sha256').write_bytes(manifest({f.relative_to(folder).as_posix():digest(f) for f in changes}))
    for f in PIN:
        if f.suffix == '.cs': shutil.copyfile(f,folder/'Assets'/f.name)
    shutil.copyfile(HERE/'Check.cs',folder/'Check.cs')
    # Execute the actual pane methods with headless drawing primitives as well as
    # compiling their original M4Game context. The test driver owns the recorder.
    hud = (HERE/'Runtime/SoloAbilityHud.cs').read_text('utf8')
    (folder/'Assets/Recorded.cs').write_bytes(hud.replace('public sealed partial class M4Game','internal sealed partial class Recorded').encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compare', type=Path, help='read-only P80 Project to match before installation')
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve()==WORK, WORK)
    folder = Path(tempfile.mkdtemp(dir=WORK,prefix='run-'))/'Project'
    folder.mkdir()
    print(folder,flush=True)
    stage(folder,args.compare)
    sys.path.insert(0,str(DEV.parent))
    run_path(str(DEV))['compile_campaign'](folder, True)
    run_path(str(BUILD))['compile_and_run'](folder)
    shutil.copyfile(folder/'run.log',folder/'results.txt')
    files = ['inputs.sha256','changes.sha256','matrix.csv','hud.txt','results.txt']
    evidence = {n:digest(folder/n) for n in files}
    for f in [HERE/'Check.cs',HERE/'check.py',HERE/'wire.py',*sorted((HERE/'Runtime').glob('*.cs*'))]:
        evidence[f.relative_to(HERE).as_posix()] = digest(f)
    (folder/'evidence.sha256').write_bytes(manifest(evidence))
    for n in files+['evidence.sha256']:
        if args.record: shutil.copyfile(folder/n,HERE/n)
        else: require(digest(folder/n)==digest(HERE/n), 'evidence drift: '+n)
    print('P82 PASS',digest(folder/'evidence.sha256'))


if __name__ == '__main__': main()
