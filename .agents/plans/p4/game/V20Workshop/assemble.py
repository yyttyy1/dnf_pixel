"""Stage only under p4-game-v20workshop. The pinned V15 trees are read-only."""
from pathlib import Path
import argparse, difflib, re, sys, tempfile, zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'V15'))
from join import TMP, RT, ADV, PREP, need, sha, read, write, manifest, listing, once, files

WORK = TMP/'p4-game-v20workshop'
OLD = TMP/'p4-game-v15'
FIX = OLD/'Fix'
ORIGINAL = 'c2d72a244541b3c2940442ba7b98861a1067da465b8b5746fc2a1f752b3315e3'
PARENT = 'b57ad87a31992f6256584e6ce7b77d715dd6a19ffda4b9534a5e99d918791253'
FEATURE = RT+'Features/StoneSamples'
GUARD = 'DEVELOPMENT_BUILD && V20_WORKSHOP_SAMPLES'
FIXTURE = PREP/'P89/fixtures.zip'
REFS = HERE.parent/'V14/references.rsp'


def parents():
    before = manifest(OLD/'candidate.sha256', ORIGINAL)
    fixed = manifest(FIX/'candidate.sha256', PARENT)
    need(before.keys() == fixed.keys() and [k for k in fixed if fixed[k]!=before[k]] == [RT+'MirrorPairEntry.cs'], 'unexpected fix')
    return before, fixed


def splice(t, start, end, body=''):
    i = t.index(start)
    return once(t,t[i:t.index(end,i)],body)


def panel(src):
    src = once(src,'        public int Condition { get; private set; }','''        public string Compatibility { get; private set; }
        internal void Inspect(int level, bool learned, string[] slots) => Compatibility =
            inspector.Job == "summoner" ? "no_segment" : inspector.InspectWave(level, learned, slots);''')
    src = splice(src, '        public string Compatibility =>', '        internal static string Name')
    return splice(src,'            if (id == "inspect")', '            for (int row =')


def view(src):
    # Keep P106's inventory, paging, preview and navigation. The active campaign,
    # not the page, owns the store, party, round handle and 120 Hz clock.
    src = splice(src,'        readonly StoneStore[] stores', '        void Add(', '''        readonly List<Cell> cells = new();
        int page;
        long revision;
        string cursor;
        internal StonePanel Panel { get; }
        internal StoneStore Store { get; }
        internal bool Closed { get; private set; }

        internal StoneWorkshop(StoneStore store, StonePanel panel)
        { Store = store; Panel = panel; }

''')
    src = once(src,'job == 0 ? "剑士"', 's.Job == "swordsman" ? "剑士"')
    src = splice(src,'                if (!s.Locked) Add(910','                Add(1094')
    src = splice(src,'                Add(435, 350, 160, "出招"', '            }\n            else',
                 '                Add(438, 350, 750, "暂停时冷却停止。返回战斗后继续计时。 ");\n')
    src = once(src,'战中锁定   ·   收招后免费切换，已出招式沿用原形态','两套已锁定   ·   收招后免费切换，仅本次战斗有效')
    src = splice(src,'            if (job == 0) Add(', '        internal string Key(', '''            Add(438, 502, 750, "样品不会改变招式或伤害。换角色请回镇打开名册。");
        }

''')
    src = once(src,'                case "job": job = 1-job; page = 0; return "ok";\n','')
    src = splice(src,'                case "room":', '            string result = Panel.Command','            }\n')
    src = src[:src.index('        string ToggleRoom()')] + '        public void Dispose() => Closed = true;\n    }\n}\n'
    src = once(src, 'Panel.Notice ?? "先选库存，再点槽位装入或替换。两套预设共用库存，样品不会带入正式旅程。"',
               'Panel.Notice ?? (s.Locked ? "回镇后恢复入场前的预设。" : s.Inventory.Length == 0 ? "样品库存为空。旧档从空槽开始。" : "先选库存，再点槽位装入或替换。两套预设共用库存。")')
    return src


def augment(name,text):
    def block(s): return f'#if {GUARD}\n{s}\n#endif\n'
    def before(anchor,hook):
        nonlocal text
        text = once(text,anchor,block(hook)+anchor)
    if name=='M4Game':
        old='''                DataFolder = CampaignDataFolder.Open(Application.dataPath,
                    Application.isEditor ? null : Application.persistentDataPath, Application.isEditor, out string folderNotice);'''
        text=once(text,old,f'''#if {GUARD}
                DataFolder = WorkshopSession.OpenSandbox(Environment.GetEnvironmentVariable("DNF_V20_WORKSHOP_SANDBOX"), out string folderNotice);
#else
{old}
#endif''')
        before('                if (game.Sides.Pending)', '                WorkshopSession.Attach(game, roster, DataFolder);')
        before('            world?.Ferries.Close();','            game?.Stones?.Dispose();')
    elif name=='SettingsHud':
        before('            Panel(363,107,554,506);','            if (StonePauseHud()) return;')
        before('                if (key==Pause) PausePick(0);','                if (StonePauseKey(key,d)) return true;')
    elif name=='CampaignSignals':
        before('            Feedback.Reset(Battle, Range, Sound);','            Stones?.BeginRound();')
    elif name=='Campaign':
        before('            ResetSiteOffers();\n            PatrolOffer = -1;','            Stones?.Leave();')
        before('            using var tacticStep = Feedback.BeginTick();','            if (Running) Stones?.Room?.Advance(1);')
    return text


def delta(fixed,record):
    inputs={}
    def take(path):
        raw=read(path).decode('utf-8-sig').replace('\r\n','\n')
        inputs[path.relative_to(HERE.parents[1]).as_posix()]=sha(raw.encode())
        return raw
    out={}
    def install(key,source,folder=False):
        need(key not in out and key not in fixed and key+'.meta' not in fixed,key)
        if not folder: out[key]=f'#if {GUARD}\n{source.rstrip()}\n#endif\n'.encode()
        guid=sha(('v20-workshop:'+key).encode())[:32]
        out[key+'.meta']=(f'fileFormatVersion: 2\nguid: {guid}\n'+('folderAsset: yes\n' if folder else '')).encode()
    install(FEATURE,'',True)
    for number,names in [(54,'Conversion'),(71,'StoneDesk'),(102,'StoneCodec StoneState StoneStore StoneMigration'),
                         (103,'StoneExchange'),(104,'BattleLock'),(106,'StonePanel StoneWorkshop')]:
        for name in names.split():
            text=take(PREP/f'P{number}/Runtime/{name}.cs')
            if name=='StonePanel': text=panel(text)
            if name=='StoneWorkshop': text=view(text)
            install(f'{FEATURE}/{name}.cs',text)
    for name in ('WorkshopSession','WorkshopHud'):
        install(f'{FEATURE}/{name}.cs',take(HERE/f'Runtime/{name}.cs'))
    for name in ('M4Game','SettingsHud','CampaignSignals','Campaign'):
        key=ADV+name+'.cs'
        raw=read(FIX/'Project'/key,fixed[key])
        line='\r\n' if b'\r\n' in raw else '\n'
        out[key]=augment(name,raw.decode().replace('\r\n','\n')).replace('\n',line).encode()
    take(REFS)
    inputs['prep/P89/fixtures.zip']=sha(read(FIXTURE,'a1be996b296b7f3e8f842b5f64e984de6d797d6edb5fdc3fc187cf91ca88d9d7'))
    inputs['game/V15/candidate.sha256']=ORIGINAL
    inputs['game/V15/Fix/candidate.sha256']=PARENT
    for k in ['V15/join.py','V15/check.py','V20Workshop/assemble.py','V20Workshop/verify.py','V20Workshop/Probe.cs','../prep/P106/run.py']:
        take((HERE.parent/k).resolve())
    if not record: need(manifest(HERE/'inputs.sha256')==inputs,'input drift')
    return out,inputs


def apply(src, base, changes, dest):
    need(dest.is_relative_to(WORK) and dest.resolve()==dest and not dest.exists(),dest)
    p=dest/'Project'
    need({f.relative_to(src).as_posix() for f in src.rglob('*') if f.is_file()}==set(base),'parent file list')
    for k in sorted(base.keys() | changes.keys()):
        old=read(src/k,base[k]) if k in base else None
        write(p/k,changes.get(k,old))
    expected=base | {k:sha(v) for k,v in changes.items()}
    need(files(p)==expected,'stage mismatch')
    write(dest/'candidate.sha256',listing(expected))
    return p


def stage(record=False):
    old,fixed=parents()
    changes,inputs=delta(fixed,record)
    need(RT+'MirrorPairEntry.cs' not in changes,'mirror conflict')
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,WORK)
    dest=Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(dest,flush=True)
    changed={k:sha(v) for k,v in changes.items()}
    if not record: need(changed==manifest(HERE/'delta.sha256'),'overlay drift')
    write(dest/'delta.sha256',listing(changed))
    write(dest/'inputs.sha256',listing(inputs))
    diff=[]
    with zipfile.ZipFile(dest/'overlay.zip','x') as archive:
        for key,raw in sorted(changes.items()):
            archive.writestr(zipfile.ZipInfo(key),raw,compress_type=zipfile.ZIP_DEFLATED)
            if key in fixed:
                before=read(FIX/'Project'/key,fixed[key]).decode()
                diff.extend(difflib.unified_diff(before.splitlines(True),raw.decode().splitlines(True),'a/'+key,'b/'+key))
    write(dest/'hooks.patch',''.join(diff).encode())
    with zipfile.ZipFile(dest/'overlay.zip') as archive:
        unpacked={k:archive.read(k) for k in archive.namelist()}
        need(unpacked==changes,'overlay mismatch')
    target=apply(FIX/'Project',fixed,unpacked,dest/'Fix')
    print('Staged V15 Fix',len(fixed),len(changed),sha(read(target.parent/'candidate.sha256')),flush=True)
    return target


if __name__=='__main__': stage()
