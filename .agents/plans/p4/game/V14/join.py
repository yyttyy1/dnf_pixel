"""Build an isolated V13 -> V14 development copy. No changes to the input or any saved game."""
from pathlib import Path
from hashlib import sha256
import argparse, difflib, re, tempfile, zipfile

HERE = Path(__file__).resolve().parent
AG = HERE.parents[3]
PREP = HERE.parents[1]/'prep'
TMP = AG/'tmp'
WORK = TMP/'p4-game-v14'
BASE = TMP/'p4-game-v13'
P88 = TMP/'p4-prep-p88/close'
P108 = TMP/'p4-prep-p108/final'
RT = 'Assets/Campaign/Runtime/'
ADV = RT+'Adventure/'
V13 = 'c937cfffee83ac3d694a6104d7f28cc4eeb0de6ad4839e4f3f6bad08a22517c4'
V14 = 'b13a654ca6f2510ec50e3779f266faf47f5c3f551d0cf54dee2481ffc8ffa421'


def need(condition, detail):
    if not condition: raise ValueError(str(detail))


def sha(raw): return sha256(raw).hexdigest()


def read(path, pin=None):
    need(path.resolve(strict=True) == path, path)
    raw = path.read_bytes()
    if pin: need(sha(raw) == pin, 'changed input: '+str(path))
    return raw


def listing(items):
    return ''.join(f'{v}  {k}\n' for k,v in sorted(items.items())).encode()


def manifest(path, pin=None):
    data = read(path, pin)
    entries = {}
    for row in data.decode().splitlines():
        v,k = row.split('  ',1)
        need(re.fullmatch('[a-f0-9]{64}',v) and not Path(k).anchor and '..' not in Path(k).parts and ':' not in k and k not in entries,k)
        entries[k] = v
    return entries


def files(p):
    return {f.relative_to(p).as_posix():sha(read(f)) for f in p.rglob('*') if f.is_file()}


def once(text, old, new):
    need(text.count(old)==1,'ambiguous hook: '+old[:120])
    return text.replace(old, new)


def layers(before,parent):
    prior=manifest(P88/'V13.sha256','e8d72b38859aae131ed6c4f6c9298826c9551984f1296ff06fb54abc48bb542f')
    festival=manifest(P88/'V14.sha256','1a3c3067b0538a5e2018f2b064da01261e9a46c91fe1b3027f76cd291bfd4239')
    chorus=manifest(P108/'candidate.sha256','57cf12139434e10424f1c3c90cd0dad295d2519c4445ce38c990362adfc6259c')
    need(prior.keys()<=festival.keys(),'unexpected deletion')
    delta={}
    def base(k): return read(parent/k,before[k]).decode()
    with zipfile.ZipFile(P88/'objects.zip') as z:
        def blob(h):
            raw=z.read(h)
            need(sha(raw)==h,h)
            return raw
        for k,h in festival.items():
            if prior.get(k)==h: continue
            raw=blob(h)
            if prior.get(k)!=before.get(k):
                need(k in (ADV+'M4Game.cs',ADV+'CampaignSounds.cs'),'unexpected conflict '+k)
                a,b=blob(prior[k]).decode().splitlines(True),raw.decode().splitlines(True)
                text=base(k)
                for op,i,j,u,w in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
                    if op!='equal': text=once(text,''.join(a[i-1:j+1]),''.join(b[u-1:w+1]))
                raw=text.encode()
            if k==RT+'Features/lanternTown/LanternBoard.cs':
                anchor='if (!f.Begin()) { CloseSite(); return true; }'
                raw=once(raw.decode(),anchor,anchor+'\n                DiscoverSailings(true);').encode()
                need(sha(raw)==chorus[k],'P90 notice hook drift')
            delta[k]=raw
    fence=ADV+'ArchiveFence.cs'
    delta[fence]=once(base(fence),'ReaderVersion = 13;','ReaderVersion = 14;').encode()
    for marker in ('UpgradeAdventures(DataFolder, config, 14)', 'MarkFirstCampaign(DataFolder, 14)',
                   'new DnfPixel.SideAdventures.SideStore(game.Service, RosterId, 14)', 'game.Chorus.Bind =',
                   'if (folderNotice != null)', 'if (DrawMistStage())','mist.Rooms.LoseFocus();'):
        need(delta[ADV+'M4Game.cs'].decode().count(marker)==1,marker)
    # The P108 ferry HUD also has V15's lesson provider; retain V13's two-map HUD.
    need('ChorusEntry.FerryGuide' in base(ADV+'FerryHud.cs'),'chorus guide missing')
    for name in ('ChorusEntry','ChorusPage','ChorusHud','MistRooms','OptionalJournal','JournalRoute'):
        key=ADV+name+'.cs'
        need(key not in delta and before[key]==chorus[key],key)
    need(len(delta)==76 and len(delta.keys()-before.keys())==67,'unexpected layer')
    return delta


def write(path,raw):
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('xb') as f: f.write(raw)


def build(out, prep=False, parent=BASE/'Project'):
    need(out.is_relative_to(WORK) and out.resolve()==out,out)
    p=out/'Project'
    need(not p.exists() and not (out/'candidate.sha256').exists(),'new destination required')
    before=manifest(HERE.parent/'V13/candidate.sha256',V13)
    need(parent.name=='Project' and parent.resolve(strict=True)==parent,parent)
    if prep:
        delta=layers(before,parent)
    else:
        read(HERE/'overlay.zip','dec2cac01b20239795dea58201b30f877851b7e9692a13ede110cc69596e8130')
        changed=manifest(HERE/'delta.sha256')
        with zipfile.ZipFile(HERE/'overlay.zip') as archive:
            need(sorted(changed)==sorted(archive.namelist()),'overlay entries')
            delta={k:archive.read(k) for k in changed}
        need({k:sha(v) for k,v in delta.items()}==changed,'overlay drift')
    changed={k:sha(v) for k,v in delta.items()}
    after=before|changed
    need(sha(listing(after))==V14 and manifest(HERE/'candidate.sha256',V14)==after,'wrong V14')
    need(not any('/j56/lab/' in k for k in after),'lab leak')
    print('V13',len(before),'V14',len(after),len(delta),'changes',sha(listing(after)),flush=True)
    p.mkdir(parents=True)
    for k in sorted(after):
        base=read(parent/k,before[k]) if k in before else None
        write(p/k,delta.get(k,base))
    need(files(p)==after,'copy drift')
    write(out/'delta.sha256',listing(changed))
    write(out/'candidate.sha256',listing(after))
    return p


def export(p,parent=BASE/'Project'):
    dest=p.parent
    before=manifest(HERE.parent/'V13/candidate.sha256',V13)
    changed=manifest(dest/'delta.sha256')
    diff=[]
    with zipfile.ZipFile(dest/'overlay.zip','x') as archive:
        for k,v in sorted(changed.items()):
            raw=read(p/k,v)
            archive.writestr(zipfile.ZipInfo(k),raw,compress_type=zipfile.ZIP_DEFLATED)
            if k.endswith('.cs'):
                old=read(parent/k,before[k]).decode() if k in before else ''
                diff.extend(difflib.unified_diff(old.splitlines(True),raw.decode().splitlines(True),
                    'a/'+k if k in before else '/dev/null','b/'+k))
    write(dest/'changes.patch',''.join(diff).encode())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from-prep',action='store_true')
    parser.add_argument('--parent',type=Path,default=BASE/'Project',help='Read-only V13/Project, checked against the V13 manifest')
    args=parser.parse_args()
    WORK.mkdir(exist_ok=True,parents=True)
    dest=Path(tempfile.mkdtemp(prefix='build-',dir=WORK))
    print(dest,flush=True)
    parent=args.parent.resolve(strict=True)
    project=build(dest,args.from_prep,parent)
    if args.from_prep: export(project,parent)
