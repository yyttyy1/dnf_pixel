"""Build on J30. apply(project) expects a writable, unfrozen disposable copy."""
from pathlib import Path
from hashlib import sha256
from runpy import run_path
import argparse, os, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
NEXT = PREP.parent/'next'
TMP = HERE.parents[3]/'tmp'
WORK = TMP/'p4-prep-p78'
J26, J30, P38 = (TMP/('p4-'+name)/'Project' for name in ('j26','j30','prep-p38'))
RT = Path('Assets/Campaign/Runtime')
P73 = PREP/'P73'
JOINED = TMP/'p4-prep-p74/joined/Project'
P74 = 'ddf3432df8ca203170e1130e0f4172016fffe9a5107c16f3b379397d27805101'
DEV = 'f02288c778998db459ef26817222d55db5c3fd0e20996dec6c132a270fea8e50'
NONDEV = 'ae14c2e61dc6dde71c6c79b5197a50c434d1e702d060b54ecff5689acb23a953'
PIN = {
    J26.parent/'candidate.sha256': 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e',
    J30.parent/'candidate.sha256': 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c',
    P38.parent/'candidate.sha256': '7353162be0bca4d0687f44eb50216f0d8c9ce6d8c5bf55fe519769e54392b83b',
    PREP/'P23/RaidCore.patch': '1f54abc3bef7a5e30e983ca12eb908ef0906c130e9c361b3725c6806e02569ca',
    P73/'evidence.sha256': '0975179bc74d12b0cc06f698feb50f4f2a9d345dbe8c2cd5753a8625b3a2bae5',
}

def need(ok, why):
    if not ok: raise ValueError(str(why))

def sha(raw): return sha256(raw).hexdigest()
def read(path): return {k:h for h,k in (l.split('  ',1) for l in path.read_text('utf8').splitlines())}
def encode(rows): return ''.join(f'{h}  {k}\n' for k,h in sorted(rows.items())).encode()
def checked(path, digest):
    raw = path.read_bytes()
    need(sha(raw)==digest, path)
    return raw

def inputs():
    for p,h in PIN.items(): checked(p,h)
    for k,h in read(P73/'evidence.sha256').items(): checked(P73/k,h)
    return [read(p.parent/'candidate.sha256') for p in (J26,J30,P38)]

def private(path):
    path = Path(path).absolute()
    need(path.resolve()==path and path.is_relative_to(TMP) and path!=TMP and
         path.relative_to(TMP).parts[0].startswith('p4-prep-'),path)
    need(not any(p.lower()=='project' for p in path.relative_to(TMP).parts),'nested projects forbidden')
    need(not (path/'candidate.sha256').exists(), 'frozen: '+str(path))
    return path

def files(project):
    rows = {}
    for path in project.rglob('*'):
        need(path.resolve()==path,path)
        if path.is_file():
            need(path.stat().st_nlink==1, path)
            rows[path.relative_to(project).as_posix()] = sha(path.read_bytes())
    return rows

def revise(folder,name,changes):
    path = folder/RT/name
    raw = path.read_bytes()
    text = raw.decode().replace('\r\n','\n')
    for old,new in changes:
        need(text.count(old)==1,(name,old))
        text = text.replace(old,new)
    path.write_bytes((text.replace('\n','\r\n') if b'\r\n' in raw else text).encode())

def solo(stage):
    # Reuse P23's original host hitbox, counters, and detached snapshot hunks.
    # The fifth argument belongs to EraserRaid; P79 alone switches on party use.
    chunks = (PREP/'P23/RaidCore.patch').read_text('utf8').split('diff --git ')[1:]
    patch = ''.join('diff --git '+c for c in chunks if c.startswith(('a/P13/Runtime/RaidFighter.cs ', 'a/P13/Runtime/RaidFrame.cs ')))
    subprocess.run(['git','apply','--whitespace=nowarn','-p3','--directory='+str((RT/'Eraser').as_posix()),'-'],
                   input=patch.encode(),cwd=stage,check=True,env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(stage.parent)))
    need('LiftContacts' in (stage/RT/'Eraser/RaidFrame.cs').read_text('utf8'),'P23 frame not applied')
    revise(stage,'Eraser/RaidFighter.cs', [('CombatBuild build, string[] slots)', 'CombatBuild build, string[] slots = null)')])
    ctor = 'EraserRaid(CombatConfig config, ulong seed, string[] jobs, CombatBuild[] builds)'
    revise(stage,'Eraser/EraserRaid.cs',[
        ('public sealed class EraserRaid','public sealed partial class EraserRaid'),
        (ctor,ctor+'\n            : this(config, seed, jobs, builds, null) { }\n\n        internal '+ctor[:-1]+', string[][] slots)'),
        ('laneSign = DeterministicRng.', 'lockedSlots = FreezeSlots(this.jobs, this.builds, slots);\n            laneSign = DeterministicRng.'),
        ('rules, jobs[i], builds[i]);','rules, jobs[i], builds[i], lockedSlots[i]);')])
    revise(stage,'SoloTrial/SoloTrial.cs',[
        ('TrialPlayer player;', '''TrialPlayer player;
        internal string FormId => player?.FormId;
        internal float FormCooldown(string id) => player?.FormCooldown(id) ?? 0;'''),
        ('new[] { profile.classId }, new[] { build });', 'new[] { profile.classId }, new[] { build },\n                new[] { profile.skillLoadout.Snapshot(build) });')])
    revise(stage,'SoloTrial/TrialPlayer.cs',[
        ('foreach (var time in times.Values) time.CancelCurrent();', '''foreach (var time in times.Values) time.CancelCurrent();
            foreach (var form in forms.Values) form.CancelCurrent();
            FormId = null;'''),
        ('foreach (string id in slots)\n                {\n                    if (id == null || !input.Requests(id)', '''for (int i = 0; i < slots.Length; i++)
                {
                    string id = slots[i];
                    string requested = i == 0 ? input.EquippedSkillId : i == 1 ? input.SecondSkillId : input.ThirdSkillId;
                    if (id == null || id != requested''')])
    revise(stage,'Adventure/CampaignHud.cs',[
        ('expeditionHud.Draw(game.Trial.Sample,keys,font);','expeditionHud.Draw(game.Trial.Sample,keys,font,soloActor:PaintSoloForm);\n                    SoloFormStatus();')])
    revise(stage,'Eraser/RaidHudUnity.cs',[
        ('ExpeditionLink link = null)', 'ExpeditionLink link = null, System.Func<Rect,bool> soloActor = null)'),
        ('ReadKeys(keys), link), font);','ReadKeys(keys), link), font, soloActor);'),
        ('Draw(RaidHudFrame frame, Font font)', 'Draw(RaidHudFrame frame, Font font, System.Func<Rect,bool> soloActor = null)'),
        ('if (!textures.TryGetValue(c.Value,out var sheet))','if (c.Value == "P4/duel/actors" && frame.Seats.Length == 1 && soloActor?.Invoke(rect) == true) continue;\n                        if (!textures.TryGetValue(c.Value,out var sheet))')])
    for f in (HERE/'Runtime').glob('*.cs*'):
        dest = stage/RT/('Eraser' if f.name.startswith('Locked') else 'Adventure')/f.name
        with dest.open('xb') as out: out.write(f.read_bytes())

def apply(project):
    project = Path(project).absolute()
    home = private(project.parent)
    need(project.name=='Project' and project.resolve(strict=True)==project,project)
    base,j30,p38 = inputs()
    before = files(project)
    release = sha(encode(before))==P74
    journal = run_path(str(P73/'wire.py'))['apply']
    delta = {k for k,h in p38.items() if base.get(k)!=h}
    names = delta | set(read(P73/'changes.sha256')) | {(RT/'Eraser'/n).as_posix() for n in
             ('EraserRaid.cs','RaidFrame.cs','RaidFighter.cs','RaidHudUnity.cs')}
    need(len(delta)==84,'P38 changes')
    with tempfile.TemporaryDirectory(dir=home,prefix='v11-') as scratch:
        work = Path(scratch)
        stage = work/'Project'
        for k in names & j30.keys():
            (stage/k).parent.mkdir(exist_ok=True,parents=True)
            (stage/k).write_bytes(checked(J30/k,j30[k]))
        if before!=j30:
            only = work/'journal/Project'
            shutil.copytree(stage,only)
            journal(only)
            journal_base = {**j30,**files(only)}
            if release:
                checked(JOINED.parent/'candidate.sha256',P74)
                # P32's two lab changes are development only. For a P74
                # non-development source, retain its settings and migration.
                delta.remove('Assets/Resources/P4/j56/lab/swordsman/index.json')
                delta.remove((RT/'Features/wardrobe/WardrobeLab.cs').as_posix())
            else:
                need(before==journal_base, 'Expected J30, J30 + P73, or P74 joined')
        for k in sorted(delta):
            path = stage/k
            path.parent.mkdir(exist_ok=True,parents=True)
            data = checked(P38/k,p38[k])
            if base.get(k)!=j30.get(k):
                if path.name=='SoloTrial.cs': continue  # J30 replaced the entire earlier simulation
                checked(J26/k,base[k])
                data = subprocess.check_output(['git','merge-file','-p',path,J26/k,P38/k],cwd=work)
            path.write_bytes(data)
        journal(stage)
        solo(stage)
        if release:
            for k in files(stage):
                if before.get(k)==journal_base.get(k): continue
                path = stage/k
                if '/j56/lab/' in k:
                    path.unlink()  # scratch only, staged from J30
                    continue
                need(k.endswith('.cs') and (only/k).is_file(), 'unexpected non-development delta '+k)
                path.write_bytes(subprocess.check_output(['git','merge-file','-p',project/k,only/k,path],cwd=work))
        changes = {k:h for k,h in files(stage).items() if before.get(k)!=h}
        need(sha(encode({**before,**changes}))==(NONDEV if release else DEV),'P78 delta mismatch')
        for k in changes:
            p = project/k
            need(p.resolve()==p and (k in before and p.stat().st_nlink==1 and sha(p.read_bytes())==before[k]
                                      or k not in before and not p.exists()),'conflict: '+k)
        for k in changes:
            (project/k).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(stage/k,project/k)
    return changes

def build(home,release=False):
    home = private(home)
    inputs()
    project = home/'Project'
    need(not project.exists(),project)
    source = JOINED if release else J30
    checked(source.parent/'candidate.sha256',P74 if release else PIN[J30.parent/'candidate.sha256'])
    shutil.copytree(source,project)
    delta = apply(project)
    after = files(project)
    need(after=={**read(source.parent/'candidate.sha256'),**delta},'post-build drift')
    for name,rows in [('delta',delta),('candidate',after)]:
        with (home/(name+'.sha256')).open('xb') as out: out.write(encode(rows))
    print('P78',project,len(after),len(delta),sha(encode(after)),flush=True)
    return project

def rollback(source,home):
    # Restore to an empty sibling project only. Never touch a profile or the
    # signed input tree. Copy the original bytes for every replaced path.
    home = private(home)
    source = Path(source).resolve(strict=True)
    need(source.is_relative_to(TMP) and source.name=='Project' and not (home/'Project').exists(),source)
    actual = files(source)
    need(actual==read(source.parent/'candidate.sha256'),'changed input')
    delta = read(source.parent/'delta.sha256')
    need(sha(encode(actual)) in (DEV,NONDEV),'unrecognized snapshot')
    base = J30 if sha(encode(actual))==DEV else JOINED
    pin = PIN[J30.parent/'candidate.sha256'] if base==J30 else P74
    checked(base.parent/'candidate.sha256',pin)
    original = read(base.parent/'candidate.sha256')
    need({**original,**delta}==actual,'unexpected changes')
    for key,h in original.items():
        dest = home/'Project'/key
        dest.parent.mkdir(exist_ok=True,parents=True)
        with dest.open('xb') as f: f.write(checked((base if key in delta else source)/key,h))
    need(sha(encode(files(home/'Project')))==pin,'rollback drift')
    with (home/'candidate.sha256').open('xb') as out: out.write(encode(original))
    print('rollback',home,len(original),pin)

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--apply',type=Path)
    mode.add_argument('--p74',action='store_true')
    mode.add_argument('--rollback',type=Path)
    args = parser.parse_args()
    if args.apply:
        print('Installed',len(apply(args.apply)))
    else:
        WORK.mkdir(exist_ok=True)
        target = args.out or Path(tempfile.mkdtemp(dir=WORK,prefix='build-'))
        if args.rollback: rollback(args.rollback,target)
        else: build(target,args.p74)
