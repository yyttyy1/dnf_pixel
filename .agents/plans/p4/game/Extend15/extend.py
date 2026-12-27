"""Replay Mirror -> Pace -> Summit into private copies, with a physical rollback for each."""
from pathlib import Path
import sys,tempfile,zipfile
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'Join15'))
import build
from build import GAME,TMP,RT,ADV,confirm,read,write,sha,listing,manifest,need,once,index
WORK=TMP/'p4-game-extend15'
MIRROR=TMP/'p4-game-join15/merge-4c1n2mzv/Mirror'
BASE='b85670119536c8ea129c141d0f5aedacd0d108d324ede887b718880bde8e2834'
V15='c2d72a244541b3c2940442ba7b98861a1067da465b8b5746fc2a1f752b3315e3'
PACE='2fdbf3e1f7d97f6a1a9975d4cf5c0e6bb2dc1d85712e8ddce45166a4c4ac996d'
SUMMIT='d4dac2ab4cb693f8fcaf775501ebcff065386ab684fea5dc835e686a7717077c'
PINS={'Pace':('44a257f3e45cb2b20023a9ecd4c8c48b67e015aaab3650cc76cc8019e63900c5',2063),
      'Summit':('89b72fa0e651c57fef5fc880bf634e92c5e385d0810826e3b7216fbdd3aa9772',2065)}
BOARD=RT+'Features/Market/JournalBoard.cs'
HUD=ADV+'JournalHud.cs'
CASTER=RT+'SoloTrial/TrialCaster.cs'
FIGHTER=RT+'Eraser/RaidFighter.cs'

def incoming(name,pin,before,overlap,count):
    source=GAME/name
    base=manifest(GAME/'V15/candidate.sha256',V15)
    target=manifest(source/'candidate.sha256',pin)
    delta=manifest(source/'delta.sha256')
    need(base|delta==target and len(delta)==count and base.keys()<=before.keys(),name)
    need({k for k in delta if before.get(k)!=base.get(k)}==overlap,'unexpected overlap')
    if name=='Pace15': return {k:read(source/'Runtime'/Path(k).name,h) for k,h in delta.items()}
    with zipfile.ZipFile(source/'overlay.zip') as z:
        need(sorted(z.namelist())==sorted(delta),'overlay')
        blobs={k:z.read(k) for k in delta}
        need({k:sha(b) for k,b in blobs.items()}==delta,'delta')
        return blobs

def pace(p,before):
    blobs=incoming('Pace15',PACE,before,{HUD},2)
    old=read(p/HUD,before[HUD]).decode()
    src=blobs[HUD].decode()
    split='        string JournalInteract'
    text=src[:src.index(split)]+old[old.index(split):]
    text=once(text,'传闻与补遗','支线')
    text=once(text,'            journalGroup = group;', '            journalFeedback = null;\n            journalGroup = group;')
    text=once(text,'                journalIndex = (journalIndex', '                if (row != 0) journalFeedback = null;\n                journalIndex = (journalIndex')
    branch='            else if (!game.TrackJournal(row.Id))'
    text=once(text,branch+' { OpenJournal(); return; }\n',old[old.index(branch):old.index('            world.UnmarkDoor();')])
    text=once(text,'game.Outings(journal, group) : null;', 'journalOutings[(int)group] : null;')
    blobs[HUD]=text.encode()
    board=read(p/BOARD,before[BOARD]).decode()
    board=once(board,'        void JournalFirstPage()\n        {','''        readonly JournalOuting[][] journalOutings = new JournalOuting[journalGroups.Length][];

        void JournalFirstPage()
        {
            // The two filters and their counters share this journal snapshot until it is reopened.
            journalOutings[(int)JournalGroup.Challenge] = game.Outings(journal, JournalGroup.Challenge);
            journalOutings[(int)JournalGroup.Leisure] = game.Outings(journal, JournalGroup.Leisure);''')
    board=once(board,'int n = journal.Tasks.Count','int n = journalOutings[g]?.Length ?? journal.Tasks.Count')
    board=once(board,'(active ? "›  " : "") + journalGroups[g] + "  " + n', 'journalGroups[g] + " " + n')
    board=once(board,'368+211*g,136,201','364+142*g,136,136')
    board=once(board,'count = journalRows.Length','count = JournalCount')
    board=once(board,'                var entry = journalRows[i];','''                var item = outings?[i];
                var entry = item == null ? journalRows[i] : null;''')
    board=once(board,'string marker = game.JournalPinned(entry)', '''string marker = item != null ? (OutingPinned(item) ? "追踪 · " : "") :
                    game.JournalPinned(entry)''')
    board=once(board,'+ "一二三四"[entry.Chapter-1] + "章 " + marker + "  " + entry.Title;', '''+ (item != null ? marker + item.Title :
                    "一二三四"[entry.Chapter-1] + "章 " + marker + "  " + entry.Title);''')
    board=once(board,'            if (count == 0)','            if (outings != null) { DrawOuting(); return; }\n            if (count == 0)')
    board=once(board,'        void DrawJournalBoard()',src[src.index('        void DrawOuting()'):src.index('        string journalNotice;')]+'        void DrawJournalBoard()')
    blobs[BOARD]=board.encode()
    return blobs

def summit(p,before):
    blobs=incoming('Summit15',SUMMIT,before,{CASTER,FIGHTER},14)
    caster=read(p/CASTER,before[CASTER]).decode()
    caster=once(caster,'TrialInterceptCost => config.Skill','TrialInterceptCost => Tariff.Summit ? Tariff.Intercept : config.Skill')
    caster=once(caster,'A solo caster has no such slots.', 'Only paired seats and opted-in campaign trials bind slots.')
    blobs[CASTER]=caster.encode()
    fighter=read(p/FIGHTER,before[FIGHTER]).decode()
    fighter=once(fighter,'readonly float cost;', '''readonly float cost;
        float CurrentCost => caster?.Tariff.Summit == true ? caster.TrialInterceptCost : cost;''')
    fighter=once(fighter,'caster.Mp < cost','caster.Mp < CurrentCost')
    fighter=once(fighter,'InterruptCost = cost,','InterruptCost = CurrentCost,')
    blobs[FIGHTER]=fighter.encode()
    return blobs

def main():
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,WORK)
    build.WORK=WORK
    build.core.layout=build.final_layout
    out=Path(tempfile.mkdtemp(prefix='merge-',dir=WORK))
    print(out,flush=True)
    parent=MIRROR
    before=confirm(parent,BASE,2063)
    for name,adapt in [('Pace',pace),('Summit',summit)]:
        p=parent/'Project'
        layer=out/name
        blobs=adapt(p,before)
        build.stage(layer,p,before,blobs)
        with zipfile.ZipFile(layer/'rollback.zip','x') as z:
            for k in sorted(blobs):
                if k in before: z.writestr(zipfile.ZipInfo(k),read(p/k,before[k]),compress_type=zipfile.ZIP_DEFLATED)
        write(layer/'before.sha256',listing({k:before[k] for k in blobs if k in before}))
        parent=layer
        before=manifest(layer/'candidate.sha256',PINS[name][0])

if __name__=='__main__': main()
