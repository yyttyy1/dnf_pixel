"""Assemble the V12 development layers on an unsigned J30 or P78 private copy."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import argparse
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
AGENTS = HERE.parents[3]
TMP = AGENTS/'tmp'
SOURCE = TMP/'p4-j30/Project'
J30 = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
P78 = 'f02288c778998db459ef26817222d55db5c3fd0e20996dec6c132a270fea8e50'
P80 = 'db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0'
RT = Path('Assets/Campaign/Runtime')
ART = Path('Assets/Resources/P4')
LAYERS = ('P39', 'P40', 'P41', 'P60', 'P70')


def need(ok, why):
    if not ok:
        raise ValueError('P80: ' + str(why))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def listing(path):
    return {name: h for h, name in (row.split('  ', 1) for row in path.read_text('utf8').splitlines())}


def private(project):
    project = Path(project).absolute()
    need(project.name == 'Project' and project.is_relative_to(TMP) and
         project.relative_to(TMP).parts[0].startswith('p4-prep-') and project.resolve(strict=True) == project
         and not (project.parent/'candidate.sha256').exists(), 'expected private unsigned Project')
    return project


def sources():
    for name in (
        'Adventure/Campaign', 'Adventure/CampaignHud', 'Adventure/CampaignTown',
        'Adventure/CampaignControls', 'Adventure/WorldDriver', 'Adventure/SummonBar',
        'Adventure/SummonArt', 'Adventure/CampaignSignals', 'Adventure/SoundBank',
        'Combat/SummonPact', 'Combat/SummonBattle', 'Combat/BattleSimulation',
        'Progression/SummonGear', 'Progression/SkillLoadout', 'Progression/ProgressionService',
        'Features/guide/GuideHud', 'Features/guide/JourneyTips',
        'Features/j52/SignalTable', 'Features/j52/SummonPose', 'SideHunts/HuntCampaign'):
        yield RT/(name+'.cs')
    yield ART/'j52/summoner/index.json'
    yield ART/'j52/summoner/page0.png.meta'
    yield ART/'j56/lab/summoner/index.json'


def stage(project, folder):
    # Upstream wires validate against one another's results. Nothing is written to
    # the caller until the last anchor, bank checksum and addition has passed.
    old = {}
    for rel in sources():
        src = project/rel
        need(src.resolve(strict=True) == src and src.stat().st_nlink == 1, src)
        old[rel] = src.read_bytes()
        (folder/rel).parent.mkdir(exist_ok=True, parents=True)
        (folder/rel).write_bytes(old[rel])
    world = folder/RT/'Adventure/WorldDriver.cs'
    text = world.read_text('utf8')
    guard = 'if (blocked || Party != null && !Party.MayWalk) { Freeze(); return; }'
    need(text.count(guard) == 1, 'missing or ambiguous J30 party gate')
    world.write_bytes(text.replace(guard, 'blocked = blocked || Party != null && !Party.MayWalk;\n'
                                        '            if (blocked) { Freeze(); return; }').encode())
    for package in LAYERS:
        run_path(str(PREP/package/'wire.py'))['apply'](folder)
    combined = world.read_text('utf8')
    need(combined.index('!Party.MayWalk') < combined.index('game.Book.Read(') <
         combined.index('JournalInput?.Invoke()'), 'panel precedence')
    changes = {}
    for file in sorted(folder.rglob('*')):
        if not file.is_file():
            continue
        rel = file.relative_to(folder)
        content = file.read_bytes()
        if content == old.get(rel):
            continue
        dest = project/rel
        need(dest.resolve() == dest and not dest.is_symlink(), dest)
        if rel in old:
            need(dest.stat().st_nlink == 1 and dest.read_bytes() == old[rel], dest)
        else:
            need(not dest.exists(), 'collision: '+str(rel))
        changes[rel] = content
    return old, changes


def apply(project):
    project = private(project)
    need(digest(SOURCE.parent/'candidate.sha256') == J30, 'J30 manifest drift')
    need(not (project/RT/'Combat/OrderState.cs').exists(), 'P39 or V12 already present')
    if not (project/RT/'Combat/SwordForms.cs').is_file():
        run_path(str(PREP/'P78/join.py'))['apply'](project)
    for name in ('Adventure/JournalTasks.cs', 'Adventure/ExpeditionHall.cs', 'Adventure/SoloForms.cs',
                 'SideHunts/HuntCampaign.cs', 'Combat/SwordForms.cs'):
        need((project/RT/name).is_file(), 'missing P78 source '+name)
    for name, token in [('RaidFighter', 'CombatBuild build, string[] slots'), ('RaidFrame', 'LiftContacts')]:
        need(token in (project/RT/'Eraser'/(name+'.cs')).read_text('utf8'), 'incomplete P78: '+name)
    with TemporaryDirectory(prefix='v12-', dir=project.parent) as tmp:
        old, changes = stage(project, Path(tmp)/'Project')
    for rel, content in changes.items():
        target = project/rel
        target.parent.mkdir(exist_ok=True, parents=True)
        with target.open('wb' if rel in old else 'xb') as f:
            f.write(content)
    return [project/k for k in changes]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    print('P80:', len(apply(parser.parse_args().project)), 'V12 changes')
