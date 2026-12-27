"""V13 -> {V14, HubJoin} -> 01 Hub -> 02 Exchange, in fresh isolated copies."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse, difflib, re, runpy, sys, tempfile, zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
GAME = HERE.parent
sys.path.insert(0, str(GAME/'V14'))
from join import V13, V14, ADV, RT, TMP, read, write, once, need, sha, manifest, listing
WORK = TMP/'p4-game-merge14'
HUB = 'e4a99db3aba304200fa79d1448aa8147196d4dc7c3dd68c18851d707f508f3d9'
FIRST = '1c7e36b94e4a4915b5e2693d37d7ace4fa95f6669d8b2be3a9cf0679a7c0a9c4'
SECOND = '460f6e547e82792cf73b6023fb9e958b277c7bf9127ed3d785ef049bb113d617'
PINS = {'Hub':FIRST,'Market':SECOND}
RESIDENT = RT+'Features/residents/ResidentStreet.cs'
SHARED = {ADV+n+'.cs' for n in ('CampaignHud','CampaignTown','M4Game','TownCanvas')} | {RESIDENT}


def index(project):
    def one(f): return f.relative_to(project).as_posix(), sha(read(f))
    with ThreadPoolExecutor(6) as pool:
        return dict(pool.map(one, sorted(f for f in project.rglob('*') if f.is_file())))


def source(name, pin, count):
    folder = TMP/('p4-game-'+name.lower())
    entries = manifest(GAME/name/'candidate.sha256', pin)
    need(len(entries)==count and entries==manifest(folder/'candidate.sha256',pin)==index(folder/'Project'), name)
    print(name, count, pin, flush=True)
    return folder/'Project', entries


def canvas(text):
    # Style picker: full map + saved lamps. Commission: small map + saved base + draft lamps.
    for a,b in [
        ('dest,maps[i],uv,true', 'dest,i == 0 ? StyleBase() : maps[i],uv,true'),
        ('Overview(WorldDriver world) => Overview(world, world.StreetLamps, false);',
         'Overview(WorldDriver world, bool stylePreview = false) => Overview(world, world.StreetLamps, false, stylePreview);'),
        ('LanternScene scene, bool preview)', 'LanternScene scene, bool preview, bool stylePreview = false)'),
        ('GUI.DrawTexture(r,maps[i]);', 'GUI.DrawTexture(r,i == 0 ? StyleBase(stylePreview) : maps[i]);'),
        ('if (preview) return;', 'if (preview || stylePreview) return;'),
        ('            DisposeQuay();', '            ReleasePreviews(true);\n            DisposeQuay();')]:
        text = once(text,a,b)
    return text


def three_way(k, base, main, ui):
    if k == ADV+'TownCanvas.cs': return canvas(main)
    # Replay nonoverlapping V14 changes on the complete dual-class UI, never the solo entry.
    a,b = base.splitlines(True), main.splitlines(True)
    for op,i,j,u,v in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if op=='equal': continue
        left,right = a[i-1],a[j]
        ui = once(ui,left+''.join(a[i:j])+right,left+''.join(b[u:v])+right)
    return ui


def dual():
    ancestor,base = source('V13',V13,1769)
    main,version = source('V14',V14,1836)
    hub,ui = source('HubJoin',HUB,1838)
    touched = {k for k in version if version[k]!=base.get(k)}
    changes = {k for k in ui if ui[k]!=base.get(k)}
    need(base.keys() <= ui.keys() and base.keys() <= version.keys() and touched & changes == SHARED, 'unexpected overlap')
    adds = {}
    for k in changes:
        blob = read(hub/k,ui[k])
        if k in SHARED:
            blob = three_way(k,read(ancestor/k,base[k]).decode(),read(main/k,version[k]).decode(),blob.decode()).encode()
        adds[k]=blob
    need(len(adds)==84 and len(changes-version.keys())==69,'UI delta')
    return main,version,adds


def exchange(project,before,out):
    need(sha(listing(before))==FIRST,'first layer')
    packages={}
    for name in ('Exchange','ExchangeJoin'):
        for item in sorted((GAME/name/'Runtime').glob('*.cs')):
            k=RT+'Features/Market/'+item.name
            need(k not in before and k not in packages,k)
            packages[k]=read(item)
            guid=sha(('DnfPixel/UI/'+k).encode())[:32]
            packages[k+'.meta']=f'fileFormatVersion: 2\nguid: {guid}\n'.encode()
        if name=='Exchange':
            need(sha(listing({k:sha(v) for k,v in packages.items()}))=='a45d8d2c84e884efa54b51b08613ccb7dae12a772fed8d7b4acaaafa0b30a8d3','escrow drift')
    need(len(packages)==12,'expected six scripts')
    # Wire only the five seam files. All are copied from layer 1 (not the solo UI).
    seams=[RT+'Features/lobby/LobbySession.cs', RT+'Features/Market/M4Game.Trade.cs',
           RT+'Features/Market/TownHub.cs',ADV+'TownAtlas.cs', ADV+'M4Game.cs']
    scratch=out/'anchors'
    for k in seams: write(scratch/k,read(project/k,before[k]))
    wire=runpy.run_path(str(GAME/'ExchangeJoin/wire.py'))['wire']
    wire(scratch)
    for k in seams: packages[k]=read(scratch/k)
    wire(scratch,reverse=True)
    need(index(scratch)=={k:before[k] for k in seams},'reverse wiring')
    return packages


def layout(project, entries):
    meta = [k for k in entries if k.endswith('.meta')]
    guids = [re.search(rb'(?m)^guid: ([0-9a-f]{32})\s*$',read(project/k)) for k in meta]
    need(len(meta)==len({m[1] for m in guids if m}) and all((project/k[:-5]).exists() for k in meta),'asset GUIDs')
    for k, anchors in [
        (ADV+'M4Game.cs', ['UpgradeAdventures(DataFolder, config, 14)', 'MarkFirstCampaign(DataFolder, 14)',
            'SideStore(game.Service, RosterId, 14)', 'canvas.LoadStyle(DataFolder)', 'game.Chorus.Bind =','if (DrawMistStage())']),
        (ADV+'ArchiveFence.cs',['ReaderVersion = 14;']), (RT+'Progression/ProfileCodec.cs',['CurrentVersion = 7;']),
        (ADV+'CampaignHud.cs',['DrawLanternNotice()', '技能学习与装配', 'JournalFirstPage();','城镇风格']),
        (ADV+'CampaignTown.cs',['EndLantern();','OfferLantern();','PickLantern(index)','RouteHighlightGate(routeTask)']),
        (ADV+'TownAtlas.cs',['HubMenu()', 'TickLobby(', 'TickSummon(', 'TickSword(']),
        (RESIDENT,['world.GuardInFestivalDress','逛桂婆婆的商店'])]:
        text=read(project/k).decode()
        for marker in anchors: need(marker in text,marker)
    return len(meta)


def stage(out, previous, before, adds):
    project=out/'Project'
    need(out.is_relative_to(WORK) and out.resolve()==out and not project.exists(),out)
    delta={k:sha(b) for k,b in adds.items()}
    need(all(before.get(k)!=v for k,v in delta.items()),'empty diff')
    after=before|delta
    need(after==manifest(HERE/out.name/'candidate.sha256',PINS[out.name]),'candidate drift')
    need(delta==manifest(HERE/out.name/'delta.sha256'),'delta drift')
    def make(k): write(project/k,adds[k] if k in adds else read(previous/k,before[k]))
    with ThreadPoolExecutor(6) as pool: list(pool.map(make,sorted(after)))
    need(index(project)==after,'copy drift')
    count=layout(project,after)
    write(out/'delta.sha256',listing(delta))
    write(out/'candidate.sha256',listing(after))
    diff=[]
    with zipfile.ZipFile(out/'overlay.zip','x') as z:
        for k,b in sorted(adds.items()):
            z.writestr(zipfile.ZipInfo(k),b,compress_type=zipfile.ZIP_DEFLATED)
            if k.endswith('.cs'):
                old=read(previous/k,before[k]).decode() if k in before else ''
                diff.extend(difflib.unified_diff(old.splitlines(True),b.decode().splitlines(True),'a/'+k if k in before else '/dev/null','b/'+k))
    write(out/'changes.patch',''.join(diff).encode())
    print(out,len(after),len(delta),'delta',count,'GUIDs',sha(listing(after)),flush=True)
    return project,after


def replay(out,base):
    before=manifest(GAME/'V14/candidate.sha256',V14)
    need(index(base)==before,'expected V14 parent')
    for name in ('Hub','Market'):
        delta=manifest(HERE/name/'delta.sha256')
        with zipfile.ZipFile(HERE/name/'overlay.zip') as z:
            need(sorted(z.namelist())==sorted(delta),'overlay entries')
            adds={k:z.read(k) for k in delta}
        base,before=stage(out/name,base,before,adds)


def undo(layer,out,base):
    need(layer.is_relative_to(WORK) and layer.resolve(strict=True)==layer and layer.name in PINS,layer)
    current=layer/'Project'
    after=index(current)
    need(after==manifest(HERE/layer.name/'candidate.sha256',PINS[layer.name]),'changed candidate')
    for name,parent,original in [('Market','Hub',layer.parent/'Hub/Project'),('Hub','V14',base)]:
        if name=='Market' and layer.name=='Hub': continue
        before=(manifest(HERE/'Hub/candidate.sha256',FIRST) if parent=='Hub' else manifest(GAME/'V14/candidate.sha256',V14))
        delta=manifest(HERE/name/'delta.sha256')
        need(after==before|delta and set(before)<=set(after),'rollback delta')
        restored=out/parent/'Project'
        def one(k): write(restored/k,read((original if k in delta else current)/k,before[k]))
        with ThreadPoolExecutor(6) as pool: list(pool.map(one,sorted(before)))
        need(index(restored)==before,'restore drift')
        write(restored.parent/'candidate.sha256',listing(before))
        print('Restored',parent,len(before),sha(listing(before)),flush=True)
        current,after=restored,before


def run():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--from-sources',action='store_true',help='Reconcile the 3 frozen source candidates and wire Exchange.')
    mode.add_argument('--undo',type=Path,help='Roll a private Hub or Market back to V14, in a new folder.')
    parser.add_argument('--base',type=Path,default=TMP/'p4-game-v14/Project',help='Verified V14 Project for overlay replay or rollback.')
    args=parser.parse_args()
    WORK.mkdir(exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix='undo-' if args.undo else 'join-',dir=WORK))
    print(out,flush=True)
    if args.undo: undo(args.undo.absolute(),out,args.base.absolute())
    elif args.from_sources:
        project,before=stage(out/'Hub',*dual())
        stage(out/'Market',project,before,exchange(project,before,out))
    else: replay(out,args.base.absolute())


if __name__=='__main__': run()
