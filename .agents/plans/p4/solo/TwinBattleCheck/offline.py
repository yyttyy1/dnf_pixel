"""Managed preflight for the approved TwinBattle/Solo tree. Never launches Unity or Player."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREV = HERE.parent/'TwinBuild'
PINS = {
    'twin.py':'0353af155f7d20f361c9d25a7ef2e16787776464544a1886861b31c625d29b8e',
    'ship.py':'0ec7375d53b4e05db436e2e193c7510ce41fded0c61bb2fcb5e1778d54df235e',
    'check.py':'1a215d3564df4280cf248517a03077363577236200b8b010bdc3d9efd934a5d7',
}
for file,pin in PINS.items():
    if hashlib.sha256((PREV/file).read_bytes()).hexdigest() != pin:
        raise ValueError('TwinBuild script changed: '+file)
sys.path.insert(0,str(PREV))
import twin as t
from twin import read, write, need, sha, listing, manifest, P4, TMP, ADV, FEATURES

OUT = TMP/'p4-twinbattlecheck'
TOWN = P4/'game/TwinTown/Solo/candidate.sha256'
TOWN_PIN = 'f74c4cb07721a084712034b713798241282711a850b43cd92f37afe3e3e2b82f'
BATTLE = P4/'game/TwinBattle/Solo'
JOIN = HERE.parent/'BattleJoin'
DONOR = '7c7603693d66f510d6dbff93aa211365ff52809721b75d0c547dbc9bb36ad185'
FIXTURES = 'f69a6e2e1e82925789b9abfd4705ff56d6125cc0b728fb9f926ccfcb2755f2e4'
PRIOR = PREV/'merged/proof'
PRIOR_PIN = '26574427dc9fd402b09efdaf4fc9d708dc959be6fd93ce7f427108aeb960bfdb'
DELTA_PIN = '0bc6f165050c941201de7ba9dc3795253bbdf3ecd0c48fee7db1976caf67e46d'
LEGACY_PIN = '60330ed46b697527a3442f41dcccdcd9453117e25b301674b432052733099bcd'
HUD, MAIN, SLICE = [ADV+n+'.cs' for n in ('CampaignHud','M4Game','CombatSliceView')]
LAYER = FEATURES+'j50/LayeredHeroSprites.cs'
PORTS = {HUD,MAIN,SLICE,LAYER,ADV+'FightHudSkin.cs',ADV+'FightRead.cs'}
REPLACED = {HUD,MAIN,SLICE,LAYER,FEATURES+'finale/FinaleStage.cs',FEATURES+'hero/HeroMobilityArt.cs',
            FEATURES+'monsterfx/MonsterSkillFx.cs'}
ADDED = {ADV+n+suffix for n in ('FightHudSkin','FightRead','FightNotices','FightIcons','Forge','Grove','Neon')
                    for suffix in ('.cs','.cs.meta')}
town_check = t.check_delta


def delta(files,pin):
    base = manifest(TOWN,TOWN_PIN)
    town = town_check(base,TOWN_PIN)
    need(len(base)==2077 and len(town)==29 and town==manifest(PRIOR/'ui.sha256',
         '3996f9aecbba8200edfaa538bd7bfd613cfdce08088ac05c564440e679b76855'),'town UI parent')
    donor = {k.removeprefix('overlay/'):v for k,v in manifest(JOIN/'SHA256SUMS',DONOR).items()}
    changed = {k:v for k,v in files.items() if base.get(k)!=v}
    need(files.keys()==base.keys()|ADDED and len(files)==2091,'missing or unexpected files')
    need(changed.keys()==donor.keys()==REPLACED|ADDED,'out of scope battle edits')
    need({k for k in changed if changed[k]!=donor[k]}==PORTS,'wrong port or changed donor')
    need(town.keys() & changed.keys()=={HUD,MAIN},'unexpected town overlap')
    need(changed==manifest(BATTLE/'delta.sha256') and manifest(BATTLE/'before.sha256')==
         {k:base[k] for k in REPLACED},'changed battle port')
    need(sha(listing(files))==pin and files==manifest(BATTLE/'candidate.sha256',pin),'Solo candidate mismatch')
    return town|changed


def probe(p,case,sources):
    solo = HERE.parent/'Win15Ready/Solo.cs'
    read(solo,'2f29926077bad3d0bacf9cb7fea3b48b5bb349d8aa98141298439fe592cbb00d')
    sources.extend([solo,HERE/'Probe.cs'])
    fixtures = {}
    for pack in ('P35','P65','P66'):
        src = P4/'prep'/pack/'Mods'
        for name,h in t.tree(src).items():
            fixtures[pack+'/Mods/'+name] = h
            write(case/'mock/DuskBell/TwinJourney15/local-appearance/Mods'/name,read(src/name,h))
    need(len(fixtures)==42 and sha(listing(fixtures))==FIXTURES,'changed Mod sample')
    write(case/'samples.sha256',listing(fixtures))
    write(case/'town_base.bytes',read(p/'Assets/Resources/TownV02/town_base.bytes',
          json.loads(read(PRIOR/'preflight.json',PRIOR_PIN))['assets']['styles']['town_base']))


# Use the frozen implementation, with its private target and hooks bound in this process only.
# Bind before importing ship.py because it snapshots OUT and verify_inputs at import time.
t.OUT, t.check_delta, t.solo_probe = OUT, delta, probe
# Win15Ready adds other folders with unrelated ship.py/check.py to sys.path.
sys.path.insert(0,str(PREV))
import ship
need(Path(ship.__file__)==PREV/'ship.py' and ship.OUT==OUT and ship.verify_inputs==t.verify_inputs,'wrong gate module')


def isolate(folder):
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',
                      **{k:str(folder) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})


def presentation(p):
    def require(path,*tokens):
        text = ' '.join(read(p/path).decode('utf-8-sig').split())
        for token in tokens: need(token in text, path+': '+token)
    require(ADV+'FightHudSkin.cs', '熔金双仪','苔灯旅团','霓虹断层',
            'DrawGrove(frame);','DrawNeon(frame);','DrawForge(frame);',
            'bool UsesSwordHud => game.Running && !game.Summoner && !game.InTrial && game.Practice == null && '
            'game.Range == null && game.Hunt == null && game.Echo == null && game.Battle != null && game.Battle.Summon == null;')
    require(HUD,'if (UsesSwordHud) { DrawSwordHud(); return; } TacticHud();',
            'if (game.Battle.Summon != null) { SummonBar(game.Battle.Summon); return; }')
    require(MAIN,'DisposeForge();','DisposeFightIcons();','ResidentModView.Bind(LocalClothesRoot)',
            'canvas.LoadScenery(LocalClothesRoot)')
    require(ADV+'FightRead.cs','ManaRules.BreakCost','ManaRules.CrossingCost','ManaRules.Price(skill.id, skill.mp)')
    require(LAYER,'book.PrepareCloth(worn.Mod);','var tile = book.ClothLayer(i);','int order = 2 * book.Order(i);',
            'SwordsmanScale = .68f;', 'group.transform.localScale = swordsman ? Vector3.one * SwordsmanScale : Vector3.one;',
            'blade[i].Draw(cell, texture, pose, book.Flip, tint, order, fallback.gameObject.layer, clip, slot);',
            'clothBlade[i].Draw(cell, tile.Texture, pose, book.Flip, tint, order + 1, fallback.gameObject.layer, clip, slot, true);',
            'if (oldTexture == texture && oldCell == cell','tile ? 0 : cell.x','tile ? 0 : cell.y',
            'foreach (var part in clothBlade) if (part != null && part.Mesh) Object.Destroy(part.Mesh);')


def verify(case,qa,pin):
    prior = json.loads(read(PRIOR/'preflight.json',PRIOR_PIN))
    report = json.loads(read(qa/'preflight.json'))
    approved = sha(read(qa/'preflight.json'))
    need(report['files']==2091 and report['ui_changes']==48 and report['assets']==prior['assets']|{'guids':1067} and
         not any(report[k] for k in ('editor','player','release')),'preflight claims')
    for k,v in prior['results'].items():
        if k!='menu/run.log': need(report['results'][k]==v,'changed '+k)
    read(case/'delta.sha256',DELTA_PIN)
    read(qa/'menu/samples.sha256',FIXTURES)
    lines = read(qa/'menu/run.log')
    need(lines==read(HERE/'legacy.txt',LEGACY_PIN),'managed gameplay or Mod probe differs from TwinTown')
    presentation(case/'Project')
    resources = ship.preflight(case,pin,qa.name,approved)
    counts = {k:sum(v['kind']==k for v in resources.values()) for k in (28,49,83)}
    need(counts=={28:199,49:89,83:116},counts)
    return approved


def rejection(case,qa,pin):
    # Keep all ten original negative cases including the 47-row single-class import limit.
    before = set(case.glob('audit-*'))
    runpy.run_path(str(PREV/'check.py'))['check'](case.name,qa.name)
    audit, = set(case.glob('audit-*'))-before
    original = json.loads(read(audit/'gates.json'))
    need(len(original['rejected'])==10 and original['synthetic_audio_rows']==116,'legacy gates')
    files = manifest(case/'candidate.sha256',pin)
    donor = manifest(JOIN/'SHA256SUMS',DONOR)
    def reject(files):
        try: delta(files,sha(listing(files)))
        except ValueError as error: return str(error)
        raise ValueError('unexpectedly accepted drift')
    errors = {'unported':reject(manifest(TOWN,TOWN_PIN))}
    for path in sorted(PORTS):
        errors['sword/'+path] = reject(files|{path:donor['overlay/'+path]})
    for path in (ADV+'SummonBar.cs',t.RT+'Combat/SummonPact.cs',FEATURES+'roster/RosterHud.cs',
                 FEATURES+'wardrobe/SkinModStore.cs',FEATURES+'residents/ResidentModStore.cs',
                 FEATURES+'townMods/TownModStore.cs',next(k for k in files if k.endswith('.wav'))):
        need(path in files,path)
        errors['tamper/'+path] = reject(files|{path:'0'*64})
    errors['arbitrary localized change'] = reject(files|{LAYER:'0'*64})
    errors['missing metadata'] = reject({k:v for k,v in files.items() if k!=ADV+'FightRead.cs.meta'})
    t.save(audit/'battle-gates.json',errors)
    print('Battle rejection cases:',len(errors),flush=True)
    return audit,len(errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--legacy', action='store_true', help='probe only, using the frozen TwinTown parent')
    mode.add_argument('--source', type=Path, help='approved merge-*/Solo candidate, after TwinBattle archives its manifests')
    mode.add_argument('--undo', help='restore from a run-* into a fresh sibling directory')
    parser.add_argument('--pin', help='approved SHA-256 of Solo/candidate.sha256')
    args = parser.parse_args()
    need(OUT.resolve()==OUT,OUT)
    OUT.mkdir(exist_ok=True)
    if args.legacy:
        need(not args.pin,'parent has its own fixed hash')
        parent = TMP/'p4-game-twintown/merge-m3pygf0l/Solo'
        files = t.ready.checked(parent,TOWN_PIN)
        try: delta(files,TOWN_PIN)
        except ValueError as err: need(str(err)=='missing or unexpected files',err)
        else: raise ValueError('incorrectly accepted unported parent')
        out = Path(tempfile.mkdtemp(prefix='legacy-',dir=OUT))
        print('Parent probe:',out,flush=True)
        isolate(out)
        t.tools['compile_project'](parent/'Project',out/'probe',probe)
        result = t.tools['run'](out/'probe','run','Game.dll')
        need(result==read(HERE/'legacy.txt',LEGACY_PIN) and files==t.ready.checked(parent,TOWN_PIN),'parent drift')
        print('PASS parent probe only',flush=True)
        return
    pin = args.pin
    need(pin and re.fullmatch('[0-9a-f]{64}',pin) and pin not in {TOWN_PIN,t.PIN,DONOR},'explicit Solo pin required')
    if args.undo:
        need(re.fullmatch('run-[a-z0-9_]+',args.undo),args.undo)
        case = OUT/args.undo
        t.verify_inputs(case,pin)
    else:
        source = args.source.absolute()
        need(source.name=='Solo' and source.parent.parent==TMP/'p4-game-twinbattle' and
             re.fullmatch('merge-[a-z0-9_]+',source.parent.name) and source.resolve(strict=True)==source,source)
        # Stop before copying anything from an unconfirmed or unarchived successor.
        files = manifest(BATTLE/'candidate.sha256',pin)
        delta(files,pin)
        for name in ('candidate.sha256','delta.sha256','before.sha256'):
            need(read(source/name)==read(BATTLE/name),name)
        need(t.tree(JOIN/'overlay')=={k.removeprefix('overlay/'):v for k,v in manifest(JOIN/'SHA256SUMS',DONOR).items()},'donor drift')
        case = t.stage(source,pin)
        qa = t.inspect(case,pin)
        approved = verify(case,qa,pin)
        audit,battle_cases = rejection(case,qa,pin)
        need(t.ready.checked(source,pin)==files,'source changed')
    restored = Path(tempfile.mkdtemp(prefix='restore-',dir=OUT))
    need(t.rollback(case,restored)==pin and t.ready.checked(restored,pin)==manifest(BATTLE/'candidate.sha256',pin),
         'independent restore failed')
    print('PASS restore',restored,pin,flush=True)
    if not args.undo:
        evidence = ['inputs.sha256','ui.sha256','delta.sha256','cache.sha256','candidate.sha256',
                    'rollback/candidate.sha256',qa.name+'/preflight.json',qa.name+'/menu/samples.sha256',
                    audit.name+'/gates.json',audit.name+'/battle-gates.json']
        record = dict(run=case.name,qa=qa.name,audit=audit.name,restore=restored.name,
                      preflight=approved,candidate=pin,donor=DONOR,parent=TOWN_PIN,
                      ui_changes=48,town=29,battle=21,overlap=2,legacy_cases=10,battle_cases=battle_cases,
                      files={k:sha(read(case/k)) for k in evidence},
                      scripts={k:sha(read(HERE/k)) for k in ('Probe.cs','offline.py','legacy.txt')},
                      editor=False,player=False,release=False)
        t.save(case/'accepted.json',record)
        print('PASS offline only',case,qa.name,approved,sha(read(case/'accepted.json')))


if __name__=='__main__': main()
