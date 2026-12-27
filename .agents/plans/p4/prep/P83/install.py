"""Install the complete Mist Crossing overlay after P80 and P88.common(project,13)."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
TMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')
ADV = RT/'Adventure'
ART = Path('Assets/Resources/P4')
MAP = Path('Assets/Resources/TownV02/Mist')
SFX = Path('Assets/Resources/CampaignSounds')
VIEW = ADV/'CombatSliceView.cs'
M4 = ADV/'M4Game.cs'
META = ART/'j01/markers.png.meta'
J30 = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'


def need(ok, reason):
    if not ok:
        raise ValueError('P83: '+str(reason))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def manifest(path):
    return {s[66:]:s[:64] for s in path.read_text('utf8').splitlines()}


def preflight(c):
    need(not (c.project.parent/'candidate.sha256').exists(), 'frozen candidate')
    need(digest(TMP/'p4-j30/candidate.sha256') == J30, 'J30 drift')
    for key, pin in manifest(HERE/'sources.sha256').items():
        need(digest(PREP/key) == pin, 'source drift: '+key)
    for rel, token in [(ADV/'FerryHud.cs', 'partial void RegisterMist();'),
                       (ADV/'QuayTravel.cs', 'bool FerrySolo => Party == null;'),
                       (M4, 'game.Sides = new DnfPixel.SideAdventures.SideStore('),
                       (ADV/'Campaign.cs', 'Sides?.Pending == true ||'),
                       (ADV/'SkillBook.cs', 'internal sealed class SkillPage'),
                       (RT/'Combat/SummonPact.cs', 'public IOrderView Orders'),
                       (RT/'Combat/SwordForms.cs', 'swordsman_star_lift')]:
        need((c.original(rel) or b'').count(token.encode()) == 1, 'missing or ambiguous: '+str(rel))
    need((c.project/'Assets/Resources/TownV02/side_keepsakes.bytes').read_bytes() ==
         (PREP/'P72/Art/keepsakes.png').read_bytes(), 'P72 atlas')
    for rel, token in [(M4, 'DrawMistStage('), (VIEW, 'ReleasePilotArt('),
                       (VIEW, 'ReleaseCrewArt('), (ADV/'SoundBank.cs', '"Mist')]:
        need(token.encode() not in c.original(rel), 'duplicate hook: '+token)


def art_asset(c, rel, package, data=None, importer=None):
    guid = sha256((package+':'+rel.as_posix()).encode()).hexdigest()[:32]
    if importer is None:
        kind = 'folderAsset: yes\nDefaultImporter:' if data is None else (
            'MonoImporter:' if rel.suffix == '.cs' else 'TextScriptImporter:')
        importer = (kind+'\n  externalObjects: {}\n').encode()
    c.asset(rel, data, meta=f'fileFormatVersion: 2\nguid: {guid}\n'.encode()+importer)


def encounters(c):
    # Both existing installers mutate the shared view. Run them on one staging
    # copy, then preflight the combined diff against the caller's private tree.
    with TemporaryDirectory(prefix='p83-', dir=c.project.parent) as tmp:
        stage = Path(tmp)/'Project'
        for key in [VIEW, META]:
            (stage/key).parent.mkdir(parents=True, exist_ok=True)
            (stage/key).write_bytes(c.original(key))
        run_path(str(PREP/'P44/check.py'))['wire'](stage)
        run_path(str(PREP/'P43/wire.py'))['install'](stage)
        art_asset(c, RT/'MistCrew', 'P83')
        for src in sorted(stage.rglob('*')):
            if not src.is_file():
                continue
            key = src.relative_to(stage)
            if key == VIEW:
                c.out[c.project/key] = src.read_bytes()
            elif key != META:
                c.new(key, src.read_bytes())


def map_layers(c):
    p42 = run_path(str(PREP/'P42/pack.py'))
    atlas = (PREP/'P61/Art/mist-atlas.png').read_bytes()
    p42['verify_art'](atlas)
    art_asset(c, MAP, 'P42')
    art_asset(c, MAP/'mist-atlas.bytes', 'P42', atlas)
    for key, raw in p42['masks']().items():
        need(raw == (PREP/'P42/Masks'/key).read_bytes(), key)
        if key.endswith('.bytes'):
            art_asset(c, MAP/key, 'P42', raw)
    for src in sorted((PREP/'P42/Runtime').glob('*.cs')):
        art_asset(c, ADV/src.name, 'P42', src.read_bytes())
    anchor = 'void DrawStage()\n        {'
    c.replace(M4, anchor, anchor+'\n            if (DrawMistStage()) return;')


def audio(c):
    bank = json.loads((PREP/'P67/bank.json').read_bytes())
    code = (PREP/'P67/Runtime/MistAcoustics.cs').read_bytes()
    need(set(bank) == set(re.findall(r'"(Mist[A-Za-z]+)"', code.decode())), 'sound binding')
    art_asset(c, ADV/'MistAcoustics.cs', 'P67', code)
    meta = c.original(SFX/'WarningWall.wav.meta')
    need(b'AudioImporter:' in meta and b'compressionFormat: 0' in meta, 'PCM reference')
    rules = []
    for name, info in bank.items():
        raw = (PREP/'P67/Bank'/(name+'.wav')).read_bytes()
        need(sha256(raw).hexdigest() == info['sha256'] and len(raw) == 44+96*info['ms'], name)
        art_asset(c, SFX/(name+'.wav'), 'P67', raw, meta[meta.index(b'AudioImporter:'):])
        rules.append(f'"{name}" => ({info["rank"]}, {info["ms"]}),')
    anchor = '_ => (4,0)'
    c.replace(ADV/'SoundBank.cs', anchor, '\n            '.join(rules+[anchor]))
    # Preserve P67's exact Step/Map ordering. These two generated sources must
    # match its replay manifest, even with P70 already occupying the bank.
    room, visit = ADV/'MistRooms.cs', ADV/'MistVisit.cs'
    c.replace(room, 'int attempt;', 'internal readonly MistAcoustics Sounds;\n        int attempt;')
    c.replace(room, 'summoner = game.Summoner;', 'summoner = game.Summoner;\n            Sounds = new MistAcoustics(game.Sound, game.Sides.State.FerryLamp);')
    c.replace(room, 'attempt = v.Attempt;', 'attempt = v.Attempt;\n            Sounds.Begin(attempt);')
    c.replace(room, 'Paused = !Paused;', 'Paused = !Paused; if (Paused) Sounds.Silence();')
    for who, arg in [('Crew','Crew'), ('Pilot','Pilot.Pilot')]:
        step = who+'.Step(command,i == 0 && interact);'
        c.replace(room, step, step+f'\n                    Sounds.{who}(attempt, {arg});')
    c.replace(visit, 'Click = Back = false;', 'Rooms.Sounds.Map(v);\n            Click = Back = false;')
    c.replace(visit, 'Voyage.Dispose(); Rooms.Clear();', 'if (Voyage.Exit != Exit.Town) Rooms.Sounds.Silence();\n            Voyage.Dispose(); Rooms.Clear();')
    proof = manifest(PREP/'P67/Review/inputs.sha256')
    for rel in [room, visit]:
        need(sha256(c.out[c.project/rel]).hexdigest() == proof[rel.as_posix()], 'P67 mismatch: '+str(rel))


def apply(project):
    common = run_path(str(PREP/'P88/join.py'))
    c = common['Changes'](project)
    preflight(c)
    encounters(c)
    map_layers(c)
    audio(c)
    return c.commit()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    print('P83:', len(apply(parser.parse_args().project)), 'night voyage changes')
