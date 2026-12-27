"""Install the V14 lantern journey after P88.common (14/15) on a private J30 copy."""
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import argparse
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
TMP = HERE.parents[3] / 'tmp'
RT = Path('Assets/Campaign/Runtime')
ADV = RT / 'Adventure'
RES = Path('Assets/Resources')


def apply(project):
    project = Path(project).absolute()
    if (project.name != 'Project' or project.resolve(strict=True) != project or not project.is_relative_to(TMP)
            or not re.fullmatch('p4-prep-p(?:84|85|88|89|90)|p4-v14-join', project.relative_to(TMP).parts[0])
            or (project.parent/'candidate.sha256').exists()):
        raise ValueError('P84: expected an unsigned private Project')
    original = {}

    def read(key):
        p = project/key
        if p.resolve(strict=True) != p or not p.is_file() or p.stat().st_nlink != 1:
            raise ValueError(p)
        original[key] = p.read_bytes()
        return original[key]

    game = read(ADV/'M4Game.cs').decode('utf-8-sig')
    versions = [re.findall(re.escape(marker)+r'(14|15)\);', game) for marker in (
        'CampaignDataFolder.UpgradeAdventures(DataFolder, config, ',
        'CampaignDataFolder.MarkFirstCampaign(DataFolder, ',
        'game.Sides = new DnfPixel.SideAdventures.SideStore(game.Service, RosterId, ')]
    if len(versions[0]) != 1 or versions[1:] != [versions[0]]*2:
        raise ValueError('P84: P57 upgrade, marker and SideStore must agree on 14 or 15')
    for key, anchor in ((ADV/'QuayTravel.cs', b'FerrySolo => Party == null'),
                        (ADV/'M4Game.cs', b'canvas.ReadKeepsakes = CurrentKeepsakes;'),
                        (RT/'Features/j09/LandmarkHud.cs', b'DrawVoyageLamp(left, top, scale);'),
                        (ADV/'FerryHud.cs', b'partial void RegisterLantern();')):
        if read(key).count(anchor) != 1:
            raise ValueError(f'P84: missing J44/P56/P72 in {key}')
    if read(RES/'TownV02/side_keepsakes.bytes') != (PREP/'P72/Art/keepsakes.png').read_bytes():
        raise ValueError('P84: P72 atlas drift')

    # Run the original three installers in sequence on a minimal, disposable tree.
    # A late anchor mismatch or resource collision never leaves a half-registered map.
    edits = [ADV/(s+'.cs') for s in ('CampaignTown','CampaignHud','TownCanvas','SoundBank','CampaignSounds')]
    edits += [RT/'Features/residents/ResidentStreet.cs']
    templates = [RES/'P4/idle/06B.png.meta', RES/'TownV02/chapter_decor.bytes.meta', RES/'CampaignSounds/Bell.wav.meta']
    routes = ADV/'FerryRoutes.cs'
    intro = '引车到两座灯台，亲手点灯守火。失火可追回，也可等傀儡开罩。先点哪盏？'.encode()
    hint = '本场用基础招式，原装配保留。引车点亮两台，失火可追回或等开罩。先点哪盏？'.encode()
    if read(routes).count(intro) != 1:
        raise ValueError('P84: expected the P56 lantern briefing')
    delta = {routes: original[routes].replace(intro,hint)}
    edits.append(routes)
    with TemporaryDirectory(prefix='lamps-', dir=project.parent) as temp:
        root = Path(temp)/'Project'
        for key in edits + templates + [ADV/'FerryHud.cs']:
            (root/key).parent.mkdir(exist_ok=True, parents=True)
            (root/key).write_bytes(read(key))
        for pkg in ('P46','P45','P68'):
            files = run_path(str(PREP/pkg/'apply.py'))['apply'](root)
            for f in files:
                delta[f.relative_to(root)] = f.read_bytes()
    # The event uses its own base moves. No inventory multipliers or order callbacks.
    pact = read(RT/'Combat/SummonPact.cs')
    if pact.count(b'Action<OrderLeg> resolve, Action<OrderLeg> close)') == 1:
        actions = ADV/'LanternActions.cs'
        old = b'new SummonPact(null);'
        if delta[actions].count(old) != 1:
            raise ValueError('P84: P47 base pact drift')
        delta[actions] = delta[actions].replace(old,b'new SummonPact(null, null, null);')
    elif pact.count(b'internal SummonPact(Func<long, Func<SummonEvent, bool, SummonBonus>> factory)') != 1:
        raise ValueError('P84: unknown pact constructor')
    for key, data in original.items():
        f = project/key
        if f.resolve(strict=True) != f or f.stat().st_nlink != 1 or f.read_bytes() != data:
            raise ValueError(f'Changed while staging: {key}')
    for key in delta:
        f = project/key
        if f.resolve() != f or f.is_symlink() or (key not in edits and f.exists()):
            raise ValueError(f'P84 collision: {key}')
    for key, data in delta.items():
        f = project/key
        f.parent.mkdir(parents=True, exist_ok=True)
        with f.open('wb' if key in edits else 'xb') as out:
            out.write(data)
    return [project/k for k in delta]


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project', type=Path)
    print('P84:', len(apply(cli.parse_args().project)), 'files')
