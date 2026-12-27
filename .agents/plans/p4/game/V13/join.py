"""Build an isolated V12 -> V13 development copy. No changes to the input or any saved game."""
from pathlib import Path
from hashlib import sha256
import argparse, difflib, re, tempfile, zipfile

HERE = Path(__file__).resolve().parent
AG = HERE.parents[3]
PREP = HERE.parents[1]/'prep'
TMP = AG/'tmp'
WORK = TMP/'p4-game-v13'
BASE = TMP/'p4-game-v12'
P88 = TMP/'p4-prep-p88/close'
P108 = TMP/'p4-prep-p108/final'
RT = 'Assets/Campaign/Runtime/'
ADV = RT+'Adventure/'
V12 = 'a49965a75a2540892a3239ca768f4965cf2431c32fe67566bf1b17065574f236'
V13 = 'c937cfffee83ac3d694a6104d7f28cc4eeb0de6ad4839e4f3f6bad08a22517c4'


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


def layers(before):
    # P88 is a much older cumulative project. Use only the V12-Modes -> V13 delta.
    prior = manifest(P88/'V12-Modes.sha256','128530d25826ee34851883fe023acdbe205520bc1b7b3054c94f935c6606a807')
    voyage = manifest(P88/'V13.sha256','e8d72b38859aae131ed6c4f6c9298826c9551984f1296ff06fb54abc48bb542f')
    later = manifest(P88/'candidate.sha256','c5a7d38abc05712589a75c44f6685234f0d04b4949c2eae0f4f78d023f726446')
    chorus = manifest(P108/'candidate.sha256','57cf12139434e10424f1c3c90cd0dad295d2519c4445ce38c990362adfc6259c')
    for k,v in manifest(HERE/'inputs.sha256').items(): read(AG/k,v)
    delta = {}
    def get(k): return delta[k] if k in delta else read(BASE/'Project'/k,before[k])
    def patch(k,old,new): delta[k]=once(get(k).decode(),old,new).encode()
    def add(k,raw):
        need(k not in delta and k not in before,'collision: '+k)
        delta[k] = raw
    game = ADV+'M4Game.cs'
    with zipfile.ZipFile(P88/'objects.zip') as z:
        def blob(table,k):
            data = z.read(table[k]); need(sha(data)==table[k],k)
            return data
        for k,v in voyage.items():
            if v==prior.get(k) or v==before.get(k): continue
            raw = blob(voyage,k)
            if prior.get(k)==before.get(k):
                delta[k]=raw
            elif k==game:
                # Keep J34's late folder notice and V12's key binding hook in their own positions.
                for token in ('CampaignDataFolder.UpgradeAdventures(', 'CampaignDataFolder.MarkFirstCampaign(',
                              'canvas.ReadKeepsakes = ', 'if (DrawMistStage())', 'world?.Ferries.Close();'):
                    src = raw.decode().splitlines(True)
                    i, = [i for i,line in enumerate(src) if token in line]
                    count = 3 if 'MarkFirstCampaign' in token else 1
                    if token.startswith(('if (','world?.')): patch(k,src[i+1],''.join(src[i:i+2]))
                    elif count==3: patch(k,src[i+count],''.join(src[i:i+count+1]))
                    else: patch(k,src[i-1],''.join(src[i-1:i+1]))
            elif k in (ADV+'Campaign.cs',ADV+'CombatSliceView.cs'):
                # Merge only the tight hunks so J34 teardown and V12 Unequipped survive.
                a,b = blob(prior,k).decode().splitlines(True),raw.decode().splitlines(True)
                for op,i,j,u,w in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
                    if op!='equal': patch(k,''.join(a[i-1:j+1]),''.join(b[u-1:w+1]))
            elif k==ADV+'CampaignDataFolder.cs':
                patch(k,'internal static class CampaignDataFolder','internal static partial class CampaignDataFolder')
                need(get(k)==raw,k)
            else: raise ValueError('unexpected overlap: '+k)

    # P89 directory fence, including both copies, all seats and the existing J34 ledger validator.
    for rel in ('Adventure/CampaignDataFolder','Features/roster/ProfileRecovery','Progression/ProfileStorage',
                'Features/side_adventures/AdventureUpgrade','Adventure/ArchiveFence','Adventure/ArchiveFence.cs.meta'):
        k = RT+rel+('' if rel.endswith('.meta') else '.cs')
        if k in before:
            ref = ADV+'CampaignDataFolder.cs'==k and voyage[k] or prior[k]
            need(sha(get(k))==ref,k)
        raw = read(P88/'Project'/k,later[k])
        if k==ADV+'ArchiveFence.cs': raw=once(raw.decode(),'ReaderVersion = 15;','ReaderVersion = 13;').encode()
        delta[k]=raw
    need(before[ADV+'ExpeditionSettlement.cs']==later[ADV+'ExpeditionSettlement.cs'],'J34 receipt drift')

    def hunks(path,include):
        for item in read(path).decode().split('--- a/')[1:]:
            key=item.splitlines()[0]
            if key not in include: continue
            k=key if key.startswith('Assets/') else RT+key
            for hunk in re.split(r'^@@ [^\n]+\n',item,flags=re.M)[1:]:
                lines=hunk.splitlines(True)
                old=''.join(s[1:] for s in lines if s[0]!='+')
                new=''.join(s[1:] for s in lines if s[0]!='-')
                patch(k,old,new)

    # P90 is driven by registered routes, so the next two maps are invisible on this build.
    for name in ('OptionalJournal','JournalRoute'):
        k=ADV+name+'.cs'
        for key in (k,k+'.meta'): add(key,read(P88/'Project'/key,later[key]))
    for patchfile,names in [('journal',['JournalTasks','WorldDriver']),
                            ('route',['FerryDriver','QuayTravel','QuayWalk','QuayCanvas','QuayHud'])]:
        hunks(PREP/('P90/'+patchfile+'.patch'),{ADV+n+'.cs' for n in names})

    # P108 uses a per-visit snapshot. Do not copy cumulative Campaign, M4Game, Mirror or Input.
    for name in ('Adventure/ChorusEntry','Adventure/ChorusPage','Adventure/ChorusHud','Adventure/SoloAbilityHud',
                 'Adventure/SummonBar','Adventure/MistHud','Adventure/MistRooms','Combat/PetVariantBattle','Combat/TideBattle'):
        k=RT+name+'.cs'
        if name.endswith('/ChorusEntry'):
            for key in (k,k+'.meta'): add(key,read(P108/'Project'/key,chorus[key]))
        else:
            if '/Mist' in name: need(sha(get(k))==later[k],k)
            delta[k]=read(P108/'Project'/k,chorus[k])
    hunks(PREP/'P108/chorus.patch',{'Adventure/M4Game.cs','Adventure/FerryHud.cs'})
    src=get(game).decode()
    for marker in ['CampaignDataFolder.Open(', 'if (folderNotice != null)', 'game.Chorus.Bind =',
                   'UpgradeAdventures(DataFolder, config, 13)', 'MarkFirstCampaign(DataFolder, 13)',
                   'new DnfPixel.SideAdventures.SideStore(game.Service, RosterId, 13)',
                   'if (DrawMistStage())','world?.Ferries.Close();','mist.Rooms.LoseFocus();']:
        need(src.count(marker)==1,marker)
    need('HuntPending || EndingRetry' in get(ADV+'Campaign.cs').decode() and
         'Chorus.Unequipped' in get(ADV+'Campaign.cs').decode(),'campaign gates')
    need('ReleaseWarning(view.WarningMask)' in get(ADV+'CombatSliceView.cs').decode(),'J34 teardown')
    need('EchoSlot(i)' in get(ADV+'SummonBar.cs').decode(),'echo slots')
    need(all(sha(v)!=before.get(k) for k,v in delta.items()),'unchanged layer')
    return delta


def write(path,raw):
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('xb') as f: f.write(raw)


def build(out, prep=False):
    need(out.is_relative_to(WORK) and out.resolve()==out,out)
    p=out/'Project'
    need(not p.exists() and not (out/'candidate.sha256').exists(),'new destination required')
    before=manifest(BASE/'candidate.sha256',V12)
    if prep:
        delta=layers(before)
    else:
        read(HERE/'overlay.zip','3174ba77ac068b5e23e3f53a7427acaf5a249ee3f4b1149edf21810c891cc1f6')
        changed=manifest(HERE/'delta.sha256')
        with zipfile.ZipFile(HERE/'overlay.zip') as archive:
            need(sorted(changed)==sorted(archive.namelist()),'overlay entries')
            delta={k:archive.read(k) for k in changed}
        need({k:sha(v) for k,v in delta.items()}==changed,'overlay drift')
    changed={k:sha(v) for k,v in delta.items()}
    after=before|changed
    need(sha(listing(after))==V13 and manifest(HERE/'candidate.sha256',V13)==after,'wrong V13')
    need(not any('/j56/lab/' in k for k in after),'lab leak')
    print('V12',len(before),'V13',len(after),len(delta),'changes',sha(listing(after)),flush=True)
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
    before=manifest(BASE/'candidate.sha256',V12)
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
    args=parser.parse_args()
    WORK.mkdir(exist_ok=True)
    dest=Path(tempfile.mkdtemp(prefix='build-',dir=WORK))
    print(dest,flush=True)
    project=build(dest,args.from_prep)
    if args.from_prep: export(project)
