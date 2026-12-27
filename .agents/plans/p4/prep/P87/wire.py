"""P87: install once after P85's P48/P50/P69 layers and P86 in a private V15 copy."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
PREP = HERE.parent
RT = Path('Assets/Campaign/Runtime')
ADV = RT / 'Adventure'
VISIT = ADV / 'MirrorVisit.cs'
PAIR = RT / 'MirrorPairEntry.cs'
SESSION = RT / 'MirrorSession.cs'
VIEW = RT / 'MirrorView.cs'
TRACK = RT / 'Combat/ReviewTrack.cs'
REC = RT / 'Combat/TraceRecorder.cs'


def install(stage):
    def edit(file, before, after):
        path = stage/file
        src = path.read_bytes()
        nl = b'\r\n' if b'\r\n' in src else b'\n'
        def enc(s): return s.encode().replace(b'\n', nl)
        if src.count(enc(before)) != 1:
            raise ValueError(f'P87 stale anchor: {file}: {before}')
        path.write_bytes(src.replace(enc(before), enc(after)))

    edit(TRACK, 'readonly struct TraceFrame', 'readonly partial struct TraceFrame')
    edit(REC, 'sealed class TraceRecorder', 'sealed partial class TraceRecorder')
    edit(VISIT, 'sealed class MirrorPairPanel', 'sealed partial class MirrorPairPanel')
    edit(VISIT, 'sealed class MirrorVisit', 'sealed partial class MirrorVisit')
    edit(VISIT, 'Audio=new MirrorSounds(hud.game.Sound);', '''Audio=new MirrorSounds(hud.game.Sound);
                Review=new HallReview(Audio);''')
    edit(VISIT, 'if (keys.IsPressed(Pause)) return FerryExit.Quay;', '''if (run.Frame.Ended && Review.Step(keys.IsPressed,ms/1000.0)) return FerryExit.Stay;
                if (keys.IsPressed(Pause)) return FerryExit.Quay;''')
    edit(VISIT, 'Audio.Clear(); run.Retry();', 'Review.Reset(); Audio.Clear(); run.Retry();')
    edit(VISIT, 'var f=run.Step(new MirrorInput(x,y,interact,attack || keys.IsHeld(BasicAttack)));',
         '''var input=new MirrorInput(x,y,interact,attack || keys.IsHeld(BasicAttack));
                    var f=run.Step(input);
                    Review.Solo(f,input);''')
    edit(VISIT, 'var f=run.Frame;', '''if (Review.Visible && DrawReview(hud.canvas.Appearance(),default)) return;
                var f=run.Frame;''')
    edit(VISIT, 'f.Ended ? hud.Key(Interact)+" 回镇"',
         'f.Ended ? hud.Key(BasicAttack)+" 回看       "+hud.Key(Interact)+" 回镇"')
    edit(VISIT, 'Audio.Dispose(); clock.Clear();', 'Review.Dispose(); Audio.Dispose(); clock.Clear();')
    edit(SESSION, 'MirrorRun mirror;', 'MirrorRun mirror;\n        readonly MirrorHistory history=new MirrorHistory();')
    edit(SESSION, 'mirror=new MirrorRun(2,MirrorMode.Full);', 'history.Reset(); mirror=new MirrorRun(2,MirrorMode.Full);')
    edit(SESSION, 'mirror.Step(MirrorPair.Decode(a),MirrorPair.Decode(b));',
         'history.Push(mirror.Step(MirrorPair.Decode(a),MirrorPair.Decode(b)),a,b);')
    edit(VIEW, 'public MirrorSample Sample;', 'public MirrorSample Sample;\n        public string Trace;')
    edit(VIEW, 'public readonly string Ticket;', 'public readonly string Ticket;\n        internal MirrorMoment[] History;')
    edit(VIEW, 'Sample=Frame.HasValue ?', 'Trace=MirrorHistory.Pack(History), Sample=Frame.HasValue ?')
    edit(SESSION, 'Outstanding=', 'History=q.RunId==null ? null : history.Read(), Outstanding=')
    edit(VIEW, 'Outstanding=data.Outstanding', 'History=MirrorHistory.Unpack(data.Trace,frame), Outstanding=data.Outstanding')
    edit(PAIR, 'pairPanel.Listen(view.Frame,view.Recent);', 'pairPanel.Observe(view);')
    edit(PAIR, '// P87:ReviewStep', 'if (pairPanel?.ReviewStep(Down,seconds)==true) return;')
    edit(PAIR, '// P87:DrawReview', 'if (pairPanel.DrawReview(pairLooks[0],pairLooks[1])) return;')
    for src in sorted((HERE/'Runtime').glob('*.cs')):
        dest = stage/ADV/src.name
        guid = sha256(('dnf_pixel:P87:'+src.name).encode()).hexdigest()[:32]
        with dest.open('xb') as f:
            f.write(src.read_bytes())
        with dest.with_suffix('.cs.meta').open('xb') as f:
            f.write(f'fileFormatVersion: 2\nguid: {guid}\n'.encode())


def apply(project):
    api = run_path(str(PREP/'P85/join.py'))
    root = api['private'](project)
    return api['transact'](root,install,[VISIT,SESSION,VIEW,PAIR,TRACK,REC])


if __name__ == '__main__':
    print('P87 changes:', len(apply(sys.argv[1])))
