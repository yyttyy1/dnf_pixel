"""Reassemble or check an isolated town UI source overlay. Never write into the base."""
from pathlib import Path
import argparse, difflib, hashlib, re, subprocess, tempfile, uuid

HERE = Path(__file__).resolve().parent
SOLO = HERE.parent
AGENTS = HERE.parents[3]
BASE = AGENTS/'tmp/p4-walkbuild/run-walk01/Project'
WORK = AGENTS/'tmp/p4-townjoin'
OUT = HERE/'overlay'
CODE = OUT/'Assets/Campaign/Runtime/Adventure'
PARTS = ('TownHud/TownStreetHud.cs','TownPaper/TownPaperHud.cs','TownCrest/TownCrestHud.cs',
         'TownFrames/TownFrames.cs','TownEnamel/TownGlyphs.cs')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def write(path, data, check):
    if check:
        if not path.is_file() or path.read_bytes()!=data:
            raise ValueError('Mismatch: '+str(path))
    else:
        path.write_bytes(data)

def assemble(code=CODE):
    for name in PARTS:
        data=(SOLO/name).read_bytes()
        (code/Path(name).name).write_bytes(data)
    for name in ['TownLook.cs']+[Path(n).name for n in PARTS]:
        guid=uuid.uuid5(uuid.NAMESPACE_URL,'dnfpixel/campaign/town/'+name).hex
        (code/(name+'.meta')).write_bytes(f'fileFormatVersion: 2\nguid: {guid}\n'.encode())

def replay():
    # Replay only this project's own whole-file and line hunks. The shipping directory
    # and the reference project are read-only, even on an interrupted replay.
    WORK.mkdir(exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix='replay-',dir=WORK))
    code=run/CODE.relative_to(HERE)
    code.mkdir(parents=True)
    assemble(code)
    (code/'TownLook.cs').write_bytes((CODE/'TownLook.cs').read_bytes())
    def sums(name):
        return {line[66:]:line[:64] for line in (HERE/name).read_text('utf-8').splitlines()}
    base=sums('base.sha256')
    rows=(HERE/'changes.diff').read_text('utf-8').splitlines(keepends=True)
    i=0
    while i<len(rows):
        rel=rows[i].removeprefix('--- a/').strip()
        if not rel.startswith('Assets/Campaign/Runtime/') or '..' in Path(rel).parts or rows[i+1]!='+++ b/'+rel+'\n':
            raise ValueError(rel)
        raw=(BASE/rel).read_bytes()
        if base.pop(rel)!=sha(raw): raise ValueError('Reference changed: '+rel)
        i+=2
        old=raw.decode('utf-8-sig').splitlines(keepends=True)
        buf=[]; line=0
        while i<len(rows) and rows[i].startswith('@@ '):
            start=int(re.match(r'@@ -(\d+)',rows[i])[1])-1
            buf.extend(old[line:start]); line=start; i+=1
            while i<len(rows) and rows[i][0] in ' +-' and not rows[i].startswith('--- a/'):
                tag,content=rows[i][0],rows[i][1:]
                if tag!='+':
                    if old[line]!=content: raise ValueError('Hunk mismatch: '+rel)
                    line+=1
                if tag!='-': buf.append(content)
                i+=1
        buf.extend(old[line:])
        dest=run/'overlay'/rel
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(''.join(buf).encode())
    actual={p.relative_to(run).as_posix():sha(p.read_bytes()) for p in run.rglob('*') if p.is_file()}
    expected=sums('SHA256SUMS')
    if base or actual!=expected:
        raise ValueError([name for name in expected.keys()|actual.keys() if actual.get(name)!=expected.get(name)])
    print('Reproduced',len(actual),'files in',run)

def compile_overlay():
    # Use the exact player references, defines and analyzers from the approved build.
    rsp, = (BASE/'Library/Bee/artifacts').glob('*P.dag/DnfPixel.Campaign.rsp')
    rows=[]
    sources = {f.relative_to(OUT).as_posix():f for f in OUT.rglob('*.cs')}
    for row in rsp.read_text('utf-8-sig').splitlines():
        if row.startswith(('-out:', '-refout:')):
            continue
        if row.startswith('"Assets/'):
            rel=row.strip('"')
            row='"'+sources.pop(rel,BASE/rel).as_posix()+'"'
        elif '"Library/' in row:
            row=row.replace('"Library/','"'+BASE.as_posix()+'/Library/')
        rows.append(row)
    if any((BASE/name).exists() for name in sources):
        raise ValueError('Overlaid an unexpected assembly')
    rows.extend('"'+p.as_posix()+'"' for p in sorted(sources.values()))
    rows.append('-out:"DnfPixel.Campaign.dll"')
    WORK.mkdir(exist_ok=True)
    (WORK/'player.rsp').write_text('\n'.join(rows)+'\n','utf-8')
    tool=Path('D:/Unity/2022.3.62f3/Editor/Data')
    result=subprocess.run([tool/'NetCoreRuntime/dotnet.exe',tool/'DotNetSdkRoslyn/csc.dll','@player.rsp'],
                          cwd=WORK,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (WORK/'compile.log').write_bytes(result.stdout)
    print(result.stdout.decode('utf-8','replace')[:1800])
    result.check_returncode()
    print('Roslyn player sources:',sum(row.endswith('.cs"') for row in rows))

def manifest(check):
    before=[]; overlay=[]; changes=[]; guids=set()
    for f in sorted(p for p in OUT.rglob('*') if p.is_file()):
        rel=f.relative_to(OUT).as_posix()
        if not rel.startswith('Assets/Campaign/Runtime/') or not rel.endswith(('.cs','.cs.meta')):
            raise ValueError(rel)
        original=BASE/rel
        data=f.read_bytes()
        if original.exists():
            old=original.read_bytes()
            if data==old: raise ValueError('Unchanged file: '+rel)
            before.append(f'{sha(old)}  {rel}\n')
            changes.extend(difflib.unified_diff(old.decode('utf-8-sig').splitlines(True),
                data.decode('utf-8-sig').splitlines(True),'a/'+rel,'b/'+rel))
        elif rel.endswith('.cs.meta'):
            guid=re.search(rb'guid: ([0-9a-f]{32})',data)[1]
            if guid in guids or not f.with_suffix('').exists(): raise ValueError(rel)
            guids.add(guid)
        elif not Path(str(f)+'.meta').exists(): raise ValueError('Missing metadata: '+rel)
        overlay.append(f'{sha(data)}  overlay/{rel}\n')
    if len(guids)!=6: raise ValueError('Wrong number of new scripts')
    for f in (BASE/'Assets').rglob('*.meta'):
        header=f.read_bytes()[:160]
        if any(g in header for g in guids): raise ValueError('GUID collision: '+str(f))
    sums=''.join(overlay).encode()
    write(HERE/'changes.diff',''.join(changes).encode(),check)
    write(HERE/'base.sha256',''.join(before).encode(),check)
    write(HERE/'SHA256SUMS',sums,check)
    print('Changed:',len(before),'overlay:',len(overlay),'SHA256SUMS:',sha(sums))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action', choices=['assemble','check','freeze','compile','replay'])
    args=parser.parse_args()
    if args.action in ('assemble','freeze'): assemble()
    if args.action in ('compile','freeze'): compile_overlay()
    if args.action in ('freeze','check'): manifest(args.action=='check')
    if args.action=='replay': replay()
