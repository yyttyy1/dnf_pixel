"""Offline C# 9 and two TCP endpoints, both on 127.0.0.1 with synthetic characters."""
import argparse, os, re, runpy, sys, tempfile
from pathlib import Path
from join import (AG, HERE, PREP, WORK, BASE, RT, V13, VERSION, PIN, need, read, write,
                  manifest, files, listing, once)


def driver(folder):
    # Both test packages import their own sibling join.py.
    own = sys.modules.pop('join')
    sys.path.insert(0,str(folder))
    try:
        return runpy.run_path(str(folder/'check.py'))
    finally:
        sys.path.pop(0)
        sys.modules['join'] = own


def setup(case):
    for k,h in manifest(HERE/'inputs.sha256').items(): read(AG/k,h)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1', LOCALAPPDATA=str(case), APPDATA=str(case),
        USERPROFILE=str(case), DOTNET_NOLOGO='1', TEMP=str(case), TMP=str(case))
    return driver(HERE.parent/'V13'), driver(PREP/'P81')


def extra(p,case,v,p81):
    def sources(project,target,code):
        adapter = project/RT/'Input/UnityKeyboardAdapter.cs'
        p81['keyboard_fixture'](target,adapter)
        code.remove(adapter)
        code.extend([target/'Keyboard.cs',target/'Controls.cs',p81['PROFILES'],p81['PILOT'],HERE/'Party.cs'])
        src = read(PREP/'P81/Check.cs').decode()
        write(target/'Orders.cs', once(src,'static void Main()', 'static void OrderTests()').encode())
        # The pre-party hall rejects or is rejected before either side constructs an E2 seat.
        legacy = read(BASE/'Project'/RT/'Adventure/ExpeditionHall.cs').decode()
        legacy = legacy.replace('ExpeditionHall','LegacyHall').replace('ExpeditionIdentity','LegacyIdentity')
        write(target/'LegacyHall.cs',legacy.encode())
        code.extend([target/'Orders.cs',target/'LegacyHall.cs'])
        v['copy'](project/v['DATA'], target/'Project'/v['DATA'])
    v['compile_project'](p,case,sources)
    return v['run'](case,'run','Game.dll')


def rollback(p,case):
    old = manifest(BASE/'candidate.sha256',V13)
    after = manifest(HERE/'candidate.sha256',PIN)
    delta = manifest(HERE/'delta.sha256')
    need(delta=={k:h for k,h in after.items() if old.get(k)!=h} and after==old|delta, 'delta mismatch')
    dest = case/'rollback/Project'
    for k,h in old.items():
        source = BASE/'Project' if k in delta else p
        write(dest/k,read(source/k,h))
    need(files(dest)==old,'rollback drift')
    write(dest.parent/'candidate.sha256',listing(old))
    print('PASS restored',len(old),V13,flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,default=WORK/'Project')
    p = parser.parse_args().project.absolute()
    need(p.name=='Project' and p.is_relative_to(WORK) and p.resolve(strict=True)==p,p)
    case = Path(tempfile.mkdtemp(prefix='check-',dir=WORK))
    print(case,flush=True)
    v,p81 = setup(case)
    after = manifest(HERE/'candidate.sha256',PIN)
    need(files(p)==after==manifest(p.parent/'candidate.sha256',PIN),'source mismatch')
    meta = [k for k in after if k.endswith('.meta')]
    ids = [re.search(rb'^guid: ([a-f0-9]{32})\s*$',read(p/k),re.M) for k in meta]
    need(len(meta)==len({m[1] for m in ids if m}) and all((p/k[:-5]).exists() for k in meta),'GUIDs')
    print('PASS',len(meta),'unique GUIDs',flush=True)
    v['compile_project'](p,case/'production')
    # Exercise the original suite without changing its Main or the network implementation.
    orders = case/'orders'
    v['copy'](p/v['DATA'],orders/'Project'/v['DATA'])
    p81['replay'](orders,p)
    need(read(orders/'results.txt')==read(PREP/'P81/results.txt'),'original P81 regression')
    need(extra(p,case/'party',v,p81)==read(HERE/'formal.txt'),'formal hall regression')
    rollback(p,case)
    need(files(p)==after,'tests changed candidate')
    print('PASS',VERSION,PIN)


if __name__=='__main__': main()
