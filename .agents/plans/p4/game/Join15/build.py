"""Integrate one pinned branch into a fresh private copy, and prove a byte-for-byte rollback."""
import argparse, difflib, re, sys, tempfile, zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
GAME=HERE.parent
sys.path.insert(0,str(GAME/'Merge14'))
import assemble as core
from assemble import TMP, RT, ADV, V13, V14, read, write, once, manifest, listing, need, sha, index
WORK=TMP/'p4-game-join15'
MARKET=TMP/'p4-game-merge14/join-35w1p2lm/Market'
PARENT='460f6e547e82792cf73b6023fb9e958b277c7bf9127ed3d785ef049bb113d617'
PARTY='32071e6de68dbda4d1e0a368cca98afc69379005d91590c3208eafe87663291c'
FIRST='9424259dac08108f3d5b208be222d278d8338e36fe3f5621c7baf7c7876d7c7a'
TOWN='0d26677d7d93448bfa1f0ca9e6cab156fea423b455f2471b1918cec132c8bd7d'
TOWN_ROOT=TMP/'p4-game-townmod/run-wbv5yygs'
TOWN_SHARED={ADV+name+'.cs' for name in ('CampaignHud','M4Game','TownAtlas','TownCanvas')}|{core.RESIDENT}
SECOND='b380742994aa97f8a42a99b04daed6b347b362352c7f10b340b0ef2f52c502f4'
FIX='b57ad87a31992f6256584e6ce7b77d715dd6a19ffda4b9534a5e99d918791253'
THIRD='b85670119536c8ea129c141d0f5aedacd0d108d324ede887b718880bde8e2834'
MIRROR=TMP/'p4-game-v15/Fix'
PAIR_SHARED={ADV+name+'.cs' for name in ('CampaignHud','CampaignTown','M4Game','QuayHud','ExpeditionHall',
                                         'ExpeditionSession','QuayPanel')}|{RT+'Features/j28/ExpeditionSeat.cs'}


def confirm(layer,pin,n):
    entries=manifest(layer/'candidate.sha256',pin)
    need(len(entries)==n and index(layer/'Project')==entries,layer)
    print('Checked',layer,n,pin,flush=True)
    return entries


def party(before):
    ancestor=manifest(GAME/'V13/candidate.sha256',V13)
    incoming=manifest(GAME/'Party/candidate.sha256',PARTY)
    delta=manifest(GAME/'Party/delta.sha256')
    need(len(ancestor)==1769 and len(incoming)==1773 and ancestor.keys()<=before.keys(),'lineage')
    need(ancestor|delta==incoming and len(delta)==16 and len(delta.keys()-before.keys())==4,'Party delta')
    with zipfile.ZipFile(GAME/'Party/overlay.zip') as overlay:
        need(sorted(overlay.namelist())==sorted(delta),'Party overlay')
        additions={k:overlay.read(k) for k in delta}
    for k,digest in delta.items():
        need(before.get(k)==ancestor.get(k)!=digest and sha(additions[k])==digest,k)
    return additions


def merge_file(k,base,here,incoming):
    # Coordinates always refer to the pinned ancestor. Simultaneous insertions run
    # in left-to-right order (release style previews, then release town art).
    ancestor=base.splitlines(True)
    def edits(text):
        target=text.splitlines(True)
        return [(i,j,target[a:b]) for tag,i,j,a,b in difflib.SequenceMatcher(None,ancestor,target,autojunk=False).get_opcodes() if tag!='equal']
    left,right=edits(here),edits(incoming)
    if k==ADV+'TownAtlas.cs':
        # The UI replaced the enum and old text table. Keep its page IDs and add the new street-map page.
        need(right[0][0:2]==(8,9) and 'TownMods = 152' in right[0][2][0],k)
        right.pop(0)
        left=edits(once(here,'HubTrade, HubSkills }','HubTrade, HubSkills, TownMods = 152 }'))
    parts=[]; cursor=0
    for start,end,lines in sorted(left+right,key=lambda edit:edit[:2]):
        need(start>=cursor,(k,start,end))
        parts.extend(ancestor[cursor:start]+lines); cursor=end
    text=''.join(parts+ancestor[cursor:])
    if k==ADV+'TownAtlas.cs':
        text=once(text,'next != TownStylePage && !HubAllowed(next)','next != TownStylePage && next != AtlasPage.TownMods && !HubAllowed(next)')
    return text.encode()


def branch(main,before,root,pin,n,shared):
    base=TMP/'p4-game-v14'
    ancestor=confirm(base,V14,1836)
    incoming=confirm(root,pin,n)
    need(ancestor.keys()<=before.keys() and ancestor.keys()<=incoming.keys(),'missing V14 files')
    delta={k:h for k,h in incoming.items() if h!=ancestor.get(k)}
    overlap={k for k in delta if before.get(k)!=ancestor.get(k)}
    need(overlap==shared,overlap)
    additions={k:read(root/'Project'/k,h) for k,h in delta.items()}
    for k in overlap:
        additions[k]=merge_file(k,read(base/'Project'/k,ancestor[k]).decode(),
            read(main/k,before[k]).decode(),additions[k].decode())
    return additions


def restore(out,previous,before,project,after):
    change={k:h for k,h in after.items() if before.get(k)!=h}
    need(before|change==after and manifest(out/'delta.sha256')==change,'incomplete diff')
    with zipfile.ZipFile(out/'overlay.zip') as z:
        need(sorted(z.namelist())==sorted(change) and {k:sha(z.read(k)) for k in change}==change,'overlay drift')
    old=out/'rollback/Project'
    def one(k): write(old/k,read((previous if k in change else project)/k,before[k]))
    with ThreadPoolExecutor(6) as pool: list(pool.map(one,sorted(before)))
    need(index(old)==before,'rollback drift')
    write(old.parent/'candidate.sha256',listing(before))
    print('Restored',len(before),sha(listing(before)),flush=True)


def final_layout(project,after):
    meta=[k for k in after if k.endswith('.meta')]
    ids=[re.search(rb'(?m)^guid: ([0-9a-f]{32})\s*$',read(project/k)) for k in meta]
    need(len(meta)==len({m[1] for m in ids if m}) and all((project/k[:-5]).exists() for k in meta),'asset GUIDs')
    need(after[RT+'MirrorPairEntry.cs']=='c0808924c941c84c564ba17d9544b72cb042911040d25b4e9ffd521b737bb5c0','missing final X fix')
    for file,markers in {
        'M4Game':['UpgradeAdventures(DataFolder, config, 15)','MarkFirstCampaign(DataFolder, 15)',
                  'SideStore(game.Service, RosterId, 15)','canvas.LoadStyle(DataFolder)','PairFrame(Time.unscaledDeltaTime)',
                  'canvas.LoadScenery(LocalClothesRoot)','CloseExchange();','ReleaseSkinMods();','ResidentModView.Release();'],
        'ArchiveFence':['ReaderVersion = 15;'], 'CampaignHud':['DrawLanternNotice()','DrawPair();','城镇风格','镇景 Mod','试衣镜'],
        'TownAtlas':['CloseExchange();','CloseResidentMods();','canvas.Sample.Dispose();','TickLobby(','TickSword(','TickSummon('],
        'ExpeditionHall':['Version = ExpeditionForms.Version;','AdmitMirror(partner,hostSeat);','seat.Link.Adopt('],
        'QuayPanel':['BeginPair(true)','BeginPair(false)','BeginExpedition(true)','BeginExpedition(false)','LobbyConnect(true)','HasCarry'],
        'ExpeditionSession':['ledger.IsMirror','ExpeditionForms']}.items():
        text=read(project/(ADV+file+'.cs')).decode()
        for key in markers: need(key in text,(file,key))
    return len(meta)


def stage(out,previous,before,changes):
    project=out/'Project'
    need(out.is_relative_to(WORK) and out.resolve()==out and not out.exists(),out)
    delta={k:sha(raw) for k,raw in changes.items()}
    need(all(before.get(k)!=h for k,h in delta.items()),'unchanged entry')
    after=before|delta
    def one(k): write(project/k,changes[k] if k in changes else read(previous/k,before[k]))
    with ThreadPoolExecutor(6) as pool: list(pool.map(one,sorted(after)))
    need(index(project)==after,'copy drift')
    count=(final_layout if out.name=='Mirror' else core.layout)(project,after)
    write(out/'candidate.sha256',listing(after))
    write(out/'delta.sha256',listing(delta))
    patch=[]
    with zipfile.ZipFile(out/'overlay.zip','x') as z:
        for k,raw in sorted(changes.items()):
            z.writestr(zipfile.ZipInfo(k),raw,compress_type=zipfile.ZIP_DEFLATED)
            if k.endswith('.cs'):
                old=read(previous/k,before[k]) if k in before else b''
                patch.extend(difflib.unified_diff(old.decode().splitlines(True),raw.decode().splitlines(True),
                                                 'a/'+k if k in before else '/dev/null','b/'+k))
    write(out/'changes.patch',''.join(patch).encode())
    print(out,len(after),len(delta),'delta',count,'GUIDs',sha(listing(after)),flush=True)
    restore(out,previous,before,project,after)


def replay(parent):
    need(parent.is_relative_to(TMP) and parent.name=='Project' and parent.resolve(strict=True)==parent,parent)
    before=manifest(GAME/'Merge14/Market/candidate.sha256',PARENT)
    need(index(parent)==before,'expected Market Project')
    root=Path(tempfile.mkdtemp(prefix='replay-',dir=WORK))
    for name,pin in [('Party',FIRST),('Town',SECOND),('Mirror',THIRD)]:
        source=HERE/name
        delta=manifest(source/'delta.sha256')
        after=manifest(source/'candidate.sha256',pin)
        need(before|delta==after and all(before.get(k)!=h for k,h in delta.items()),name)
        with zipfile.ZipFile(source/'overlay.zip') as z:
            need(sorted(z.namelist())==sorted(delta),name)
            changes={k:z.read(k) for k in delta}
        need({k:sha(raw) for k,raw in changes.items()}==delta,name)
        stage(root/name,parent,before,changes)
        for f in ('candidate.sha256','delta.sha256','changes.patch'):
            need(read(root/name/f)==read(source/f),f)
        parent,before=root/name/'Project',after


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--after',type=Path)
    mode.add_argument('--replay',type=Path,metavar='MARKET_PROJECT',help='Replay three overlays, each with a fresh rollback copy.')
    args=parser.parse_args()
    prior=args.after
    WORK.mkdir(exist_ok=True)
    if args.replay: return replay(args.replay.absolute())
    if prior:
        prior=prior.absolute()
        need(prior.is_relative_to(WORK) and prior.resolve(strict=True)==prior and prior.name in ('Party','Town'),prior)
        if prior.name=='Party':
            before=confirm(prior,FIRST,1921)
            changes=branch(prior/'Project',before,TOWN_ROOT,TOWN,1899,TOWN_SHARED)
            need(len(changes)==77,'TownMod delta')
            stage(prior.parent/'Town',prior/'Project',before,changes)
        else:
            before=confirm(prior,SECOND,1984)
            changes=branch(prior/'Project',before,MIRROR,FIX,1915,PAIR_SHARED)
            need(len(changes)==101,'Mirror delta')
            stage(prior.parent/'Mirror',prior/'Project',before,changes)
    else:
        out=Path(tempfile.mkdtemp(prefix='merge-',dir=WORK))/'Party'
        before=confirm(MARKET,PARENT,1917)
        stage(out,MARKET/'Project',before,party(before))


if __name__=='__main__': main()
