"""Apply after J50, optionally after J51 and the J25 join. Disposable Projects only."""
import argparse
from pathlib import Path
from stage import HERE, RT, TEMP, LIVE, LAB, files, read, require, store, reference
from pack import build, CODE, BOOK, j56


def edit(file, *changes):
    data=file.read_bytes()
    crlf=b'\r\n' in data
    text=data.decode().replace('\r\n','\n')
    for old,new in changes:
        require(text.count(old)==1, f'Unexpected context in {file}: {old[:80]}')
        text=text.replace(old,new)
    file.write_bytes((text.replace('\n','\r\n') if crlf else text).encode())


DRAW='''            body.color = Color.white;
            int age = SummonPact.BlinkTime - s.Blink;
            int phase = age * 8 / SummonPact.BlinkTime;
            var ground = Ground(b);
            var pose = Signal.Sample(b, out int tick);
            float delta = Vector2.Distance(new Vector2(previousX, previousY), new Vector2(b.X,b.Y));
            if (s.Age != lastAge && s.Blink == 0 && b.Walking && !b.IsJumping && b.HurtMs <= 0)
                stride = (stride + delta) % 48f;
            if (pose == null) view.Draw(worn, ground.sheet, ground.frame, b.Facing);
            else if (pose == Signal.BlinkCast && s.Phased) view.Conceal();
            else
            {
                int slot = pose.Slot(tick,b.Facing);
                bool stepping = slot < 256 && b.Walking;
                if (stepping) slot = slot * 8 + ((int)(stride / 6) + (left ? 4 : 0)) % 8;
                view.Draw(worn,stepping ? "stride" : "action",slot,b.Facing);
            }

            // The rabbit and glints are already in J48. P11/12 have no attached art; use
            // J38's separate native-side sheets only on complete figures, never during a cut.
            bool attached = s.Blink == 0 || age < 3 || age >= 14;
            if (pose != null && attached && b.Hp > 0)
            {
                int star = (left ? 24 : 16) + s.Age / 12 % 8;
                float x = b.X - b.Facing * 15;
                Place(3, Frame("J38/spirit",star,256,192,180,32), x, y, z-1, false);
                Place(4, Frame("J38/fx",star,256,192,180,32), x, y, z-1, false);
            }
            if (b.Hp <= 0) return;'''


def wire(project,joined):
    dest=project/CODE
    dest.mkdir()
    pose=(HERE/'SummonPose.cs').read_text('utf8')
    if not joined:
        # J50 has no public hold clock. No fabricated key state or duplicate HoldTicks.
        pose=pose.replace('s.HoldTicks((SummonHold)(1 << i))','0')
    (dest/'SummonPose.cs').write_bytes(pose.encode())
    edit(project/RT/'Combat/SummonBattle.cs',
         ('summonGear = gearFactory;', 'summonGear = gearFactory;\n            SummonSignal += RememberSummonPose;'),
         ('s.Blink = 0; s.CancelHolds(); return false;', 'PoseReceipt = default; s.Blink = 0; s.CancelHolds(); return false;'))
    edit(project/RT/'Features/j50/WornBook.cs',('Atlas standing, moves;', 'Atlas standing, moves, signals;'),
         ('            if (clip == "idle")','''            if (actor == "summoner" && (clip == "action" || clip == "stride"))
            {
                if (signals == null) signals = Open("P4/j52/",actor);
                if (Select(signals,clip,slot,worn)) return true;
            }
            else if (clip == "idle")'''))
    edit(project/RT/'Features/wardrobe/WardrobeMirror.cs',
         ('public int[] grip, off;', 'public int[] grip, off;\n            public int summonCell;'))
    edit(project/RT/'Features/wardrobe/WardrobeLab.cs',
         ('        Atlas lab;', '        Atlas lab, summonActions;'),
         ('            Frame f = Current;', '''            Frame f = Current;
            if (Actor == "summoner" && f.summonCell > 0)
            {
                if (summonActions == null) summonActions = Atlas.Load("P4/j52/summoner/", Actor);
                atlas = summonActions;
                f = atlas.clips[0].frames[f.summonCell - 1];
                if (f.body[0] == -1) return; // Intentional transit, including weapon-only view.
            }'''),
         ('Cross(f.grip, Color.cyan); Cross(f.off, Color.magenta);',
          'Cross(Current.grip, Color.cyan); Cross(Current.off, Color.magenta);')
         if 'Cross(f.grip' in (project/RT/'Features/wardrobe/WardrobeLab.cs').read_text('utf8') else
         ('Cross(Current.grip, Color.cyan);', 'Cross(Current.grip, Color.cyan);'))
    edit(project/RT/'Features/j50/LayeredHeroSprites.cs',('        bool Hide()', '''        // A deliberate star-gate transit must not trigger a fallback to the equipped idle.
        internal void Conceal()
        {
            if (disposed) return;
            if (fallback) { fallback.enabled = false; fallback.sprite = null; }
            foreach (var layer in layers) if (layer) { layer.enabled = false; layer.sprite = null; }
            Hide();
        }

        bool Hide()'''))
    path=project/RT/'Adventure/SummonArt.cs'
    text=path.read_text('utf8')
    old=text[text.index('            body.color = s.Phased'):text.index('\n\n            Sprite Wind')]
    require('else Ground(b,view,worn);' in old and old.count('view.Draw')==4,'J50 pose dispatch changed')
    edit(path,('float previousX, previousY;','float previousX, previousY, stride;'),
         ('void Ground(BattleSimulation b, LayeredHeroSprites view, WornAppearance worn)',
          '(string sheet, int frame) Ground(BattleSimulation b)'),
         ('view.Draw(worn,sheet,frame,b.Facing);','return (sheet,frame);'),
         ('run = s.RunId; previousX', 'run = s.RunId; stride = 0; previousX'),
         ('float y = b.Y - b.JumpHeight;','float y = b.Hp <= 0 ? b.Y : b.Y - b.JumpHeight;'),
         ('            float delta = Vector2.Distance(new Vector2(previousX, previousY), new Vector2(b.X,b.Y));\n',''),
         (old,DRAW),('if (s.Ward > 0) Place(7,','if (s.Ward > 0 && attached) Place(7,'))


def guard(project):
    path=project.absolute()
    require(path.resolve(strict=True)==path and path.name=='Project' and any(path.is_relative_to(TEMP/d)
            for d in ('p4-j52','p4-j26')),'Disposable copies under p4-j52/ or p4-j26/ only')
    require(not (path/CODE).exists() and not (path/BOOK.parent).exists(),'Use a fresh J50 copy')
    return path


def apply(project,lab=False):
    project=guard(project)
    mode='development' if lab else 'release'
    original=reference(mode)
    before=files(project)
    require((project/LAB).is_dir()==lab,'Wrong J50 variant')
    for path,value in original.items():
        if any(path.startswith(folder.as_posix()+'/') for folder in (LIVE,LAB)):
            require(before[path]==value,path)
    joined='int HoldTicks(SummonHold' in (project/RT/'Combat/SummonPact.cs').read_text('utf8')
    require(joined==('void IssueChoice(' in (project/RT/'Combat/SummonBattle.cs').read_text('utf8')),'Incomplete J25')
    wire(project,joined)
    build(project,lab)
    for path in [project/CODE,*(project/CODE).glob('*.cs')]: j56.metadata(path,project)
    output=files(project)
    require(before.keys()<=output.keys(),'unexpected deletion')
    delta={path:h for path,h in output.items() if before.get(path)!=h}
    expected=read(HERE/f'{mode}.sha256')
    if joined:
        accepted=read(HERE/'joined.sha256')
        for key in expected:
            if key.endswith(('SummonArt.cs','SummonBattle.cs','SummonPose.cs')): expected[key]=accepted[key]
    if (project/RT/'Features/j51/WornActions.cs').is_file():
        combined=read(HERE/'combo.sha256')
        for key in expected:
            if key.endswith(('WornBook.cs','LayeredHeroSprites.cs','WardrobeMirror.cs','WardrobeLab.cs')):
                expected[key]=combined[key]
    require(delta==expected,'Unexpected J52 delta: '+str([k for k in sorted(delta.keys()|expected.keys())
            if delta.get(k)!=expected.get(k)]))
    store(project.parent/'j52-input.sha256',before)
    store(project.parent/'j52-delta.sha256',delta)
    store(project.parent/'j52-output.sha256',output)
    print('J25 hold/skills:',joined,flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    cli.add_argument('--lab',action='store_true')
    args=cli.parse_args()
    apply(args.project,args.lab)
