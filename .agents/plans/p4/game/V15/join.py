"""Build an isolated V14 -> V15 development copy. No changes to the input or any saved game."""
from pathlib import Path
from hashlib import sha256
import argparse, difflib, re, tempfile, zipfile

HERE = Path(__file__).resolve().parent
AG = HERE.parents[3]
PREP = HERE.parents[1]/'prep'
TMP = AG/'tmp'
WORK = TMP/'p4-game-v15'
BASE = TMP/'p4-game-v14'
P88 = TMP/'p4-prep-p88/close'
P108 = TMP/'p4-prep-p108/final'
RT = 'Assets/Campaign/Runtime/'
ADV = RT+'Adventure/'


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


V14 = 'b13a654ca6f2510ec50e3779f266faf47f5c3f551d0cf54dee2481ffc8ffa421'
V15 = 'c2d72a244541b3c2940442ba7b98861a1067da465b8b5746fc2a1f752b3315e3'


def layers(before):
    prior=manifest(P88/'V14.sha256','1a3c3067b0538a5e2018f2b064da01261e9a46c91fe1b3027f76cd291bfd4239')
    hall=manifest(P88/'V15-Archives.sha256','c5a7d38abc05712589a75c44f6685234f0d04b4949c2eae0f4f78d023f726446')
    chorus=manifest(P108/'candidate.sha256','57cf12139434e10424f1c3c90cd0dad295d2519c4445ce38c990362adfc6259c')
    need(prior.keys()<=hall.keys()<=chorus.keys(),'unexpected deletion')
    delta={}
    for k,h in hall.items():
        # V14 already has the reader fence, receipt fix and journal; don't reinstall these.
        if h==prior.get(k) or h==before.get(k): continue
        target=read(P108/'Project'/k,chorus[k])
        if k in before:
            original=read(BASE/'Project'/k,before[k]).decode()
            new=target.decode()
            if k==ADV+'CampaignSounds.cs':
                hook='else if (item.id=="StopPreview")'
                new=once(original,hook,'else if (item.id=="StopMirror") MirrorSounds.Stop(mixer);\n                    '+hook)
            elif k==ADV+'M4Game.cs':
                new=original
                for mark in ('UpgradeAdventures(DataFolder, config, ', 'MarkFirstCampaign(DataFolder, ', 'SideStore(game.Service, RosterId, '):
                    new=once(new,mark+'14)',mark+'15)')
                new=once(new,'if (TickHomecoming()', 'if (PairFrame(Time.unscaledDeltaTime) || TickHomecoming()')
            # P88 was built with P79/P81's extra raid slots. Retain the actual V14 protocol.
            elif k==ADV+'ExpeditionHall.cs':
                new=once(new,'const string Version = ExpeditionForms.Version;', 'const string Version = "0.9-J30";')
            elif k==ADV+'ExpeditionSession.cs':
                new=once(original,'sealed class ExpeditionSession :','sealed partial class ExpeditionSession :')
                new=once(new,'if (!link.Host || link.PlayerId != hostOwner.PlayerId)',
                             'if (ledger.IsMirror || !link.Host || link.PlayerId != hostOwner.PlayerId)')
            elif k==RT+'Features/j28/ExpeditionSeat.cs':
                new=once(original,'static string Rules(byte[]','internal static string Rules(byte[]')
            elif k==ADV+'QuayPanel.cs':
                hook='            Label(40,386,826,expedition.Status'
                block=new[new.index('            if (PairEnabled && world.PartyEligible)'):new.index(hook)]
                new=once(original,hook,block+hook)
            need('ExpeditionForms.' not in new,k)
            target=new.encode()
        delta[k]=target
    need(len(delta)==101 and len(delta.keys()-before.keys())==79,'unexpected layer')
    need('ReaderVersion = 15;' in delta[ADV+'ArchiveFence.cs'].decode(),'archive version')
    for k in ['Features/lanternTown/LanternBoard.cs','Adventure/OptionalJournal.cs','Adventure/JournalRoute.cs',
              'Adventure/ChorusEntry.cs','Adventure/MistRooms.cs','Features/side_adventures/AdventureUpgrade.cs']:
        need(RT+k not in delta and before[RT+k]==chorus[RT+k],k)
    return delta


def write(path,raw):
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('xb') as f: f.write(raw)


def build(out, prep=False, fixed=False):
    need(out.is_relative_to(WORK) and out.resolve()==out,out)
    folder,pin,overlay=HERE,V15,'ea5e178980d671cfbd960238928a9218224be8957a4ab40ca020f7e6da451726'
    if fixed:
        from fix import FIX, PIN, ENTRY, fix
        folder,pin,overlay=FIX,PIN,'9da4af4134244809df2953b058e1895e4f30e6adde2b276527450efe6159d869'
    p=out/'Project'
    need(not p.exists() and not (out/'candidate.sha256').exists(),'new destination required')
    before=manifest(HERE.parent/'V14/candidate.sha256',V14)
    if prep:
        delta=layers(before)
        if fixed: delta[ENTRY]=fix(delta[ENTRY].decode()).encode()
    else:
        read(folder/'overlay.zip',overlay)
        changed=manifest(folder/'delta.sha256')
        with zipfile.ZipFile(folder/'overlay.zip') as archive:
            need(sorted(changed)==sorted(archive.namelist()),'overlay entries')
            delta={k:archive.read(k) for k in changed}
        need({k:sha(v) for k,v in delta.items()}==changed,'overlay drift')
    changed={k:sha(v) for k,v in delta.items()}
    after=before|changed
    need(sha(listing(after))==pin and manifest(folder/'candidate.sha256',pin)==after,'wrong V15')
    need(not any('/j56/lab/' in k for k in after),'lab leak')
    print('V14',len(before),'V15',len(after),len(delta),'changes',sha(listing(after)),flush=True)
    p.mkdir(parents=True)
    for k in sorted(after):
        base=read(BASE/'Project'/k,before[k]) if k in before else None
        write(p/k,delta.get(k,base))
    need(files(p)==after,'copy drift')
    write(out/'delta.sha256',listing(changed))
    write(out/'candidate.sha256',listing(after))
    return p


def export(p):
    dest=p.parent
    before=manifest(HERE.parent/'V14/candidate.sha256',V14)
    changed=manifest(dest/'delta.sha256')
    diff=[]
    with zipfile.ZipFile(dest/'overlay.zip','x') as archive:
        for k,v in sorted(changed.items()):
            raw=read(p/k,v)
            archive.writestr(zipfile.ZipInfo(k),raw,compress_type=zipfile.ZIP_DEFLATED)
            if k.endswith('.cs'):
                old=read(BASE/'Project'/k,before[k]).decode() if k in before else ''
                diff.extend(difflib.unified_diff(old.splitlines(True),raw.decode().splitlines(True),
                    'a/'+k if k in before else '/dev/null','b/'+k))
    write(dest/'changes.patch',''.join(diff).encode())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from-prep',action='store_true')
    variant=parser.add_mutually_exclusive_group()
    variant.add_argument('--fixed',dest='fixed',action='store_true',default=True,help='build the corrected development copy (default)')
    variant.add_argument('--original',dest='fixed',action='store_false',help='reproduce the earlier final-attack issue for comparison')
    args=parser.parse_args()
    WORK.mkdir(exist_ok=True)
    dest=Path(tempfile.mkdtemp(prefix='build-',dir=WORK))
    print(dest,flush=True)
    project=build(dest,args.from_prep,args.fixed)
    if args.from_prep: export(project)
