"""J30 + P88.common + P84. All replay data and build products stay in P84 scratch."""
import argparse
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from runpy import run_path

sys.dont_write_bytecode = True
from join import HERE, TMP, PREP, RT, RES, ADV, apply
J43 = PREP.parent/'next/J43'
sys.path.insert(0, str(J43))
import merge

BASE = TMP/'p4-j30/Project'
PIN = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
WORK = TMP/'p4-prep-p84'
merge.SRC, merge.WORK = BASE, WORK
from merge import require, text, sha, manifest, index


def lock_inputs():
    for name, pin in index((HERE/'inputs.sha256').read_bytes()).items():
        require(sha(TMP.parent/name)==pin, 'P84 dependency changed: '+name)


def stage(case, source):
    project = case/'Project'
    source = source.resolve(strict=True)
    require(source == BASE or source.is_relative_to(TMP/'p4-prep-p80') and source.name == 'Project', source)
    require(sha(BASE.parent/'candidate.sha256') == PIN, 'J30 manifest drift')
    if source != BASE:
        require(sha(source.parent/'candidate.sha256') == 'db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0', 'P80 manifest drift')
    locked = index((source.parent/'candidate.sha256').read_bytes())
    use = [RT, RES/'TownV02', RES/'P4/idle', RES/'P4/portraits', RES/'P4/j56', RES/'P4/j50', RES/'P4/j51', RES/'P4/j52']
    files = [p for folder in use for p in (source/folder).rglob('*') if p.is_file()]
    files.extend([source/'Assets/Data/Campaign.json',source/RES/'CampaignSounds/Bell.wav.meta'])
    selected = {}
    for p in files:
        name = p.relative_to(source).as_posix()
        data = p.read_bytes()
        selected[name] = sha256(data).hexdigest()
        require(selected[name] == locked[name], name)
        (project/name).parent.mkdir(exist_ok=True,parents=True)
        (project/name).write_bytes(data)
    (case/'source.sha256').write_bytes(manifest(selected))
    print('Verified input', source, len(selected), sha(case/'source.sha256'), flush=True)
    common = run_path(str(PREP/'P88/join.py'))
    common['common'](project, 13)
    common['bump'](project, 13, 14)
    return project


def snapshot(project):
    return {p.relative_to(project).as_posix():sha(p) for p in project.rglob('*') if p.is_file()}


def install(project):
    # Last installer fails after the map and the town have been staged.
    sound = project/ADV/'CampaignSounds.cs'
    old = sound.read_bytes()
    sound.write_bytes(old.replace(b'"StopPulse"',b'"StopPulseChanged"'))
    def refuse():
        before = snapshot(project)
        try: apply(project)
        except ValueError: pass
        else: raise AssertionError('bad overlay accepted')
        require(before == snapshot(project), 'partial overlay left behind')
    refuse()
    sound.write_bytes(old)
    before = snapshot(project)
    paths = apply(project)
    after = snapshot(project)
    changed = {p.relative_to(project).as_posix():sha(p) for p in paths}
    require({k:v for k,v in after.items() if before.get(k) != v} == changed and before.keys() <= after.keys(), 'delta')
    for name in changed:
        if name not in before and not name.endswith('.meta'):
            require(name+'.meta' in changed,name)
    refuse()
    case = project.parent
    for name,data in [('before',before),('changes',changed),('after',after)]:
        (case/(name+'.sha256')).write_bytes(manifest(data))
    print('PASS late sound conflict + duplicate refused unchanged, files:',len(paths),flush=True)
    merge.compile_campaign(project)
    return after


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--source',type=Path,default=BASE)
    args = cli.parse_args()
    lock_inputs()
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK,'redirected scratch')
    case = Path(tempfile.mkdtemp(prefix='join-',dir=WORK))
    print(case,flush=True)
    project = stage(case,args.source)
    after = install(project)
    from replay import audio, probe
    tag = 'j30' if args.source.resolve() == BASE else 'p80'
    if tag=='j30': probe(case)
    else:
        audio(case)
        require(text(case/'events.csv')==text(PREP/'P68/events.csv'),'audio event drift')
    for name in ['changes.sha256','after.sha256','rules.log', 'routes.csv' if tag=='j30' else 'events.csv']:
        require(text(case/name)==text(HERE/'evidence'/tag/name.replace('.log','.txt')),'P84 evidence changed: '+name)
    require(snapshot(project) == after, 'replay changed candidate')
    print('PASS',tag,'evidence and staged runtime unchanged')


if __name__ == '__main__': main()
