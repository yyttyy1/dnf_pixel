"""Verify campaign and seal the five input folders; never regenerate the input files."""
import argparse
import re
import sys
from compose import WORK, NEXT, RT, COMBO, files, store, read, require, digest, run, module


def verify(project, dev):
    guids, resources = {}, {}
    for asset in (project/'Assets').rglob('*'):
        if asset.suffix == '.meta':
            require(asset.with_suffix('').exists(), asset)
            continue
        meta = asset.with_name(asset.name+'.meta')
        key, = re.findall(rb'(?m)^guid: ([0-9a-f]{32})\r?$', meta.read_bytes())
        require(key not in guids, asset)
        guids[key] = asset
        if asset.is_file() and 'Resources' in asset.parts:
            name = asset.with_suffix('').as_posix().split('/Resources/',1)[1].casefold()
            require(name not in resources, name)
            resources[name] = asset
    scene = (project/'Assets/Scenes/Campaign.unity').read_bytes()
    refs = set(re.findall(rb'guid: ([0-9a-f]{32}), type: [^0]', scene))
    require(refs <= guids.keys(), 'missing scene references')
    data, = re.findall(rb'combatConfig: .*guid: ([0-9a-f]{32})', scene)
    require(guids[data] == project/'Assets/Data/Campaign.json', 'Campaign config')
    require((project/'Assets/Resources/P4/j56/lab').exists() == dev, 'J56 partition')
    atlas = (project/RT/'Adventure/TownAtlas.cs').read_text('utf8')
    require('TestSeatLocked(AtlasPage page) => game.Summoner' in atlas and 'TestSeatLocked(AtlasPage.Lobby)' in atlas, 'seat')
    print('GUIDs',len(guids),'Resources',len(resources),'Campaign references',len(refs),flush=True)


def freeze(home, dev):
    project = home/'Project'
    require(home.resolve() == home and home.is_relative_to(WORK) and not (home/'candidate.sha256').exists(), home)
    if dev:
        require(digest(home/'j52-output.sha256') == COMBO, 'combo mismatch')
    expected = {**read(home/'town.sha256'), **read(home/'p07.sha256')}
    require(files(project) == expected, 'preflight drift')
    verify(project, dev)
    for flags in (['--verify'], ['--tables', '--verify']):
        run(project, 'node', 'Tools/export-campaign.mjs', *flags)
    run(project, 'node', 'Tools/export-config.mjs', '--check')
    sys.path.insert(0, str(NEXT/'J56'))
    module(NEXT/'J56/check.py').compile_campaign(project, dev)
    require(files(project) == expected, 'verification changed project')
    store(home/'candidate.sha256', expected)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--release', action='store_true')
    args = cli.parse_args()
    freeze(WORK/'release' if args.release else WORK, not args.release)
