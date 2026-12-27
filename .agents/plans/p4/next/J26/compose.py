"""Build fresh isolated J26 trees. Run from the repository using Python -B."""
import argparse
import json
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'J52'))
from stage import TEMP, NEXT, PREP, RT, j16, module, require, files, read, store, digest, reference, run

WORK = TEMP / 'p4-j26'
START = TEMP / 'p4-j51/run-or8efuam'
PINS = {'development': 'a525d2ff61ea11a6a298a9f0e74634f0893b6d3491dfd6b2b7bf1f71ffc5b7aa',
        'release': '91d7834e3178e22f6d8919b26c0d3ccc7a4fa63d603ac2e9661335b1ee6fd00f'}
COMBO = '4ba2c7e52259130372de2909340d41c07144af9a7b0825e0e00b728d631e5611'
TOWN = '628ff87bf52bab4fbdd73646a820e5de28c76dc551ecc9e2036d1510a0276b73'
TOWN_DELTA = '4026b883b969c4a106d373170f103eb0f3b74d7d9c32cf71295391b5884e3e8c'
CHAPTERS = '39d7606e778ef66a3818d40ae8ca0c658f6bbed3d23e59bee64d659279ecbc97'


def copy(home, mode):
    project = home / 'Project'
    require(home.resolve() == home and home.is_relative_to(WORK) and not project.exists(), project)
    src = START / mode
    source = src / 'j51-output.sha256'
    require(digest(source) == PINS[mode], source)
    expected = {**reference(mode), **read(NEXT / f'J51/{mode}.sha256')}
    require(expected == read(source) == files(src / 'Project'), source)
    home.mkdir(exist_ok=True, parents=True)
    require(not (home/'candidate.sha256').exists(), 'locked')
    for folder in j16.INPUT:
        shutil.copytree(src / 'Project' / folder, project / folder)
    require(files(project) == expected, 'J51 copy drift')
    store(home/'source.sha256', expected)
    return project


def assemble(home, mode):
    project = copy(home, mode)
    dev = mode == 'development'
    def install(script, *flags):
        run(project, sys.executable, '-B', '-X', 'utf8', '-u', NEXT/script, project, *flags)
    install('J52/join.py')
    install('J52/apply.py', *(['--lab'] if dev else []))
    if dev:
        require(digest(home / 'j52-output.sha256') == COMBO, 'J52 combo mismatch')
    require(digest(TEMP/'p4-j43/candidate.sha256') == TOWN and
            digest(NEXT/'J43/changes.sha256') == TOWN_DELTA, 'J43 drift')
    install('J43/apply.py', '--joined')
    store(home / 'town.sha256', files(project))


def chapters(home):
    project = home / 'Project'
    require(home.resolve() == home and home.is_relative_to(WORK) and not (home/'candidate.sha256').exists(), home)
    require(files(project) == read(home/'town.sha256'), 'expected fresh town join')
    prior = TEMP / 'p4-prep-p07/verify-cw_ciy3y/changes.json'
    require(digest(prior) == CHAPTERS, prior)
    expected = json.loads(prior.read_bytes())
    # Adapt P07's J16 line anchor on a two-file staging copy only. J23 now releases
    # summoner on the same line as MonsterSkillFx; keep that call exactly once.
    view = RT/'Adventure/CombatSliceView.cs'
    entry = RT/'Adventure/M4Game.cs'
    stage = home/'p07-hooks'
    (stage/view.parent).mkdir(parents=True)
    shutil.copyfile(project/entry, stage/entry)
    raw = (project/view).read_bytes()
    old = b'summoner?.Dispose(); monsterFx.Dispose();'
    new = b'monsterFx.Dispose();'
    require(raw.count(old) == 1 and raw.count(new) == 1, view)
    (stage/view).write_bytes(raw.replace(old, new))
    # The assembler reads its .meta templates from the input tree.
    for path in ['Assets/Resources/P4/monsterfx', (RT/'Features/monsterfx').as_posix()]:
        shutil.copytree(project/path, stage/path)
        shutil.copyfile(project/(path+'.meta'), stage/(path+'.meta'))
    p07 = module(PREP/'P07/prepare.py')
    p07.TEMP = home/'p07'
    raw_overlay = p07.assemble(stage, ['mine', 'rift', 'court'])/'overlay'
    root = stage/'joined'
    shutil.copytree(raw_overlay,root)
    pending = (root/view).read_bytes()
    require(pending.count(new) == 1, view)
    (root/view).write_bytes(pending.replace(new, old))
    delta = files(root, ('Assets',))
    require(delta.keys() == expected.keys(), 'P07 file set')
    for k, h in delta.items():
        if Path(k) in (view, entry): continue
        require(not (project/k).exists() and expected[k]['overlay'] == h, k)
    store(home/'p07.sha256', delta)
    shutil.copytree(root/'Assets', project/'Assets', dirs_exist_ok=True)
    require(files(project) == {**read(home/'town.sha256'), **delta}, 'P07 copy mismatch')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--release', action='store_true')
    cli.add_argument('--chapters-only', action='store_true')
    args = cli.parse_args()
    home = WORK/'release' if args.release else WORK
    if not args.chapters_only:
        assemble(home, 'release' if args.release else 'development')
    chapters(home)
