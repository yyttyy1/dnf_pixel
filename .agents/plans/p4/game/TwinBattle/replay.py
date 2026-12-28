"""Rebase the pinned sword presentation over both TwinTown entries and verify offline."""
import argparse
import difflib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
sys.path.insert(0, str(P4/'solo/Win15Ready'))
import ready
from ready import TMP, ADV, RT, FEATURES, need, once, read, write, sha, manifest, listing

WORK = TMP/'p4-game-twinbattle'
DEFAULT = TMP/'p4-game-twintown/merge-m3pygf0l'
SWORD = TMP/'p4-townbuild/run-town02'
JOIN = P4/'solo/BattleJoin'
TOWN = HERE.parent/'TwinTown'
PINS = {'Walk':'4d97a42401bd3d0fd87dc372901b2346ed2e71501a73ecd33bf331a93851b68f',
        'Solo':'f74c4cb07721a084712034b713798241282711a850b43cd92f37afe3e3e2b82f'}
SWORD_PIN = 'db7db0a47041fa2423bd307900cb2d959c6d806bf1f60e4bc58d07e7b57ba052'
ENTRY_PIN = '2c671409e375526555ae7f64d6044ac7c1b61499f456920b0d1e13c73c8bd20f'
BASE_PIN = 'cf29515e71b70680a2ad999ba4f2ec2868c1a6133da4dc9e5ea17c4ba61aaa78'
HUD = ADV+'CampaignHud.cs'
MAIN = ADV+'M4Game.cs'
LAYER = FEATURES+'j50/LayeredHeroSprites.cs'
SLICE = ADV+'CombatSliceView.cs'
REPLACED = {HUD, MAIN, SLICE, LAYER, FEATURES+'finale/FinaleStage.cs',
            FEATURES+'hero/HeroMobilityArt.cs', FEATURES+'monsterfx/MonsterSkillFx.cs'}
ADDED = {ADV+name+ext for name in ('FightHudSkin','FightRead','FightNotices','Forge','Grove','Neon','FightIcons')
                   for ext in ('.cs','.cs.meta')}


def parents(source):
    result = {name:ready.checked(source/name,pin) for name,pin in PINS.items()}
    for name, table in result.items():
        need(len(table)==2077 and table==manifest(TOWN/name/'candidate.sha256',PINS[name]),name)
    return result


def sword_inputs(approved):
    art = manifest(JOIN/'SHA256SUMS',approved)
    need(all(k.startswith('overlay/'+RT) for k in art),'overlay path')
    art = {k.removeprefix('overlay/'):v for k,v in art.items()}
    need(art.keys()==REPLACED | ADDED,'unexpected presentation file list')
    # Unity caches and packaging files are outside the pinned source manifest.
    base = manifest(SWORD/'inputs.sha256',SWORD_PIN)
    need(len(base)==1569,'sword source count')
    need(manifest(JOIN/'base.sha256',BASE_PIN)=={k:base[k] for k in REPLACED} and not ADDED & base.keys(),
         'sword parent replacements')
    inventory = {}
    for root in ('Assets','Config','Packages','ProjectSettings','Tools'):
        path = SWORD/'Project'/root
        inventory.update({root+'/'+k:v for k,v in ready.index(path).items()})
    need(inventory==base,'sword source drift')
    need(ready.index(JOIN/'overlay')==art,'changed or unlisted overlay files')
    incoming = {k:read(JOIN/'overlay'/k,v) for k,v in art.items()}
    need(all(sha(v)!=base.get(k) for k,v in incoming.items()),'no-op in sword delta')
    return base,incoming


def migrate(k, parent, before, after):
    if k == HUD:
        # Both entry HUDs still have the Echo, Hunt, and Summon branches. The donor
        # can remove the sword fallback; here it remains the branch for Echo and Hunts.
        pause = 'if (game.Running && keys.Profile.GetKey(Pause)==InputKey.None && Button(1120,110,130,"暂停"))'
        sword = '            if (UsesSwordHud) { DrawSwordHud(); return; }\n'
        need(sword in after and '!UsesSwordHud && keys.Profile.GetKey(Pause)' in after,'sword HUD donor hooks')
        p = once(parent,pause,pause.replace('game.Running &&','game.Running && !UsesSwordHud &&'))
        return once(p,'            TacticHud();\n',sword+'            TacticHud();\n')
    if k == MAIN:
        dispose = '            DisposeCrest();\n'
        added = '            DisposeForge();\n            DisposeFightIcons();\n'
        need(once(before,dispose,dispose+added)==after,'M4Game donor changed outside battle disposal')
        return once(parent,dispose,dispose+added)
    if k == LAYER:
        return layer_with_cloth(parent,after)
    if k == SLICE:
        start='            sweep.enabled = guardAura.enabled = false;\n'
        stop='            if (battle.Summon != null)\n'
        hook=after[after.index(start):after.index(stop,after.index(start))]
        need(once(before,start+stop,hook+stop)==after and 'heroShadow.transform.localScale' in hook,
             'unexpected shadow edits')
        return once(parent,start+stop,hook+stop)
    raise ValueError('unknown TwinTown divergence: '+k)


def layer_with_cloth(parent, donor):
    # The two versions branch here: TwinTown has per-piece cloth sprites with a
    # reserved order above each piece; the sword donor adds per-piece motion meshes.
    # Import both paths and draw a dyed tile on the same vertices as its base mesh.
    need('book.PrepareCloth(worn.Mod);' in parent and '2 * book.Order(i)' in parent,'missing TwinTown cloth')
    start = '                var tile = book.ClothLayer(i);\n'
    end = '            }\n            if (!group.gameObject.activeSelf)'
    sprite_cloth = parent[parent.index(start):parent.index(end,parent.index(start))]
    # Pull the existing sprite behavior byte-for-byte except that its tile has already been defined.
    sprite_cloth = once(sprite_cloth,start,'')
    s = once(donor,'        readonly SpriteRenderer fallback;','''        readonly SpriteRenderer[] cloth = new SpriteRenderer[WornBook.Count];
        readonly BladeMesh[] clothBlade = new BladeMesh[WornBook.Count];
        readonly SpriteRenderer fallback;''')
    s = once(s,'            group.sortingLayerID = fallback.sortingLayerID;','''            book.PrepareCloth(worn.Mod);
            group.sortingLayerID = fallback.sortingLayerID;''')
    s = once(s,'                if (!layer) return Hide();','''                if (!layer) return Hide();
                if (cloth[i]) { cloth[i].enabled = false; cloth[i].sprite = null; }
                if (clothBlade[i] != null) clothBlade[i].Renderer.enabled = false;''')
    s = once(s,'                int order = book.Order(i);','''                int order = 2 * book.Order(i);
                var tile = book.ClothLayer(i);''')
    mesh = '                    blade[i].Draw(cell, texture, pose, book.Flip, tint, order, fallback.gameObject.layer, clip, slot);\n'
    s = once(s,mesh,mesh+'''                    if (tile != null)
                    {
                        if (clothBlade[i] == null) clothBlade[i] = new BladeMesh(group.transform, Names[i]+" cloth", layer.sharedMaterial);
                        clothBlade[i].Draw(cell, tile.Texture, pose, book.Flip, tint, order + 1, fallback.gameObject.layer, clip, slot, true);
                    }
''')
    sprite = '                layer.transform.localPosition = new Vector3((book.Flip ? -x : x) / 32f, (cell.dy + offset.y) / 32f, 0);\n'
    s = once(s,sprite,sprite+sprite_cloth)
    s = once(s,'            foreach (var layer in layers) if (layer) { layer.enabled = false; layer.sprite = null; }\n',
        '            foreach (var layer in layers) if (layer) { layer.enabled = false; layer.sprite = null; }\n'
        '            foreach (var layer in cloth) if (layer) { layer.enabled = false; layer.sprite = null; }\n')
    dispose = '            foreach (var part in blade) if (part != null && part.Mesh) Object.Destroy(part.Mesh);\n'
    s = once(s,dispose,dispose+'            foreach (var part in clothBlade) if (part != null && part.Mesh) Object.Destroy(part.Mesh);\n')
    s = once(s,'                Color tint, int order, int objectLayer, string clip, int slot)',
        '                Color tint, int order, int objectLayer, string clip, int slot, bool tile = false)')
    s = once(s,'if (oldCell == cell && oldFlip == flip', 'if (oldTexture == texture && oldCell == cell && oldFlip == flip')
    return once(s,'                        uvs[n] = new Vector2((cell.x + sx - xMin) / texture.width, (cell.y + sy - yMin) / texture.height);',
        '                        uvs[n] = new Vector2(((tile ? 0 : cell.x) + sx - xMin) / texture.width,\n'
        '                            ((tile ? 0 : cell.y) + sy - yMin) / texture.height);')


def localize(k,text):
    if k.endswith('/FightHudSkin.cs'):
        old = 'bool UsesSwordHud => !game.InTrial && game.Practice == null && game.Battle != null && game.Battle.Summon == null;'
        return once(text,old,'bool UsesSwordHud => game.Running && !game.Summoner && !game.InTrial &&\n'
            '            game.Practice == null && game.Range == null && game.Hunt == null &&\n'
            '            game.Echo == null && game.Battle != null && game.Battle.Summon == null;')
    if k.endswith('/FightRead.cs'):
        # TwinTown checks the active mana policy on cast; the readout follows the same price.
        text = once(text,'                Detail = skill != null && skill.mp > 0 ? $"{detail}  ·  消耗 {skill.mp:0.##} 蓝" : detail;',
            '                float cost = skill == null ? 0 : Price(skill);\n'
            '                Detail = cost > 0 ? $"{detail}  ·  消耗 {cost:0.##} 蓝" : detail;')
        text = once(text,'            public void Cast(', '            static float Price(SkillDefinition skill) => skill.id == "swordsman_break"\n'
            '                ? ManaRules.BreakCost : ManaRules.Price(skill.id, skill.mp);\n\n            public void Cast(')
        text = once(text,'b.Mp < Skill.mp','b.Mp < Price(Skill)')
        text = once(text,'"配合方向连按三段  ·  首段消耗 12 蓝"',
            'ManaRules.CrossingCost > 0 ? $"配合方向连按三段  ·  首段消耗 {ManaRules.CrossingCost} 蓝" : "配合方向连按三段"')
        text = once(text,'b.Crossing == 0 && b.Mp < 12','b.Crossing == 0 && b.Mp < ManaRules.CrossingCost')
        text = once(text,'                    _ => "地面施放"',
            '                    SwordForms.Lift => "挑起前方可打断的敌人",\n'
            '                    SwordForms.Arc => "斩向远处并击退可打断的敌人",\n'
            '                    _ => "地面施放"')
    return text


def overlay(project,parent,sword,incoming):
    need(incoming.keys()==REPLACED | ADDED and (REPLACED | ADDED) & parent.keys()==REPLACED,'unexpected scope')
    need({k for k in REPLACED if parent[k]!=sword[k]}=={HUD,MAIN,LAYER,SLICE},'TwinTown divergence')
    result={}
    for k,raw in incoming.items():
        need((k in parent)==(k in sword),'colliding overlay file: '+k)
        if k.endswith('.cs'):
            text=raw.decode('utf-8-sig')
            if k in sword and parent[k]!=sword[k]:
                old=read(SWORD/'Project'/k,sword[k]).decode('utf-8-sig')
                local=read(project/k,parent[k]).decode('utf-8-sig')
                text=migrate(k,local,old,text)
            text=localize(k,text)
            raw=text.encode('utf-8')
        need(sha(raw)!=parent.get(k),'no-op in twin delta: '+k)
        result[k]=raw
    return result


def entry_delta(tables, baseline, deltas):
    walk,solo = tables['Walk'],tables['Solo']
    need(walk.keys()==solo.keys(),'entry file list')
    delta = {k:v for k,v in solo.items() if walk[k]!=v}
    need(len(delta)==25 and delta.keys()==baseline.keys(),'entry boundary changed')
    need(all(delta[k]==baseline[k] for k in delta.keys()-deltas.keys()),'unrelated entry delta')
    return delta


def rollback(layer,target):
    before = manifest(TOWN/layer.name/'candidate.sha256',PINS[layer.name])
    changes = manifest(layer/'delta.sha256')
    after = before | changes
    need(ready.checked(layer,sha(listing(after)))==after,'candidate drift before restore')
    backed = manifest(layer/'before.sha256')
    need(backed=={k:before[k] for k in changes.keys() & before.keys()},'restore scope')
    originals={k:read(layer/'before'/k,v) for k,v in backed.items()}
    ready.materialize(target/'Project',layer/'Project',before,originals)
    need(ready.checked(target,PINS[layer.name])==before,'restore drift')
    print(layer.name,'restored',len(before),PINS[layer.name],flush=True)


def hud_source(case,sources,reader,skin):
    gate = skin[skin.index('        bool UsesSwordHud =>'):skin.index('        void DrawSwordHud()')]
    reader = once(reader,'public sealed partial class M4Game\n    {','internal sealed partial class HudProbe\n    {\n'+gate)
    write(case/'FightReader.cs',reader.encode())
    sources.extend([case/'FightReader.cs',HERE/'Probe.cs',P4/'solo/Win15Ready/Solo.cs'])


def hud_probe(project,case,sources):
    hud_source(case,sources,read(project/ADV/'FightRead.cs').decode(),read(project/ADV/'FightHudSkin.cs').decode())


def verify(layer,qa,changes):
    qa.mkdir(parents=True)
    project=layer/'Project'
    groups=ready.tools['compile_groups'](qa,project)
    prior=json.loads(read(TOWN/'groups.json'))
    prior['DnfPixel.Campaign']['files'] += sum(k.endswith('.cs') for k in ADDED)
    need(groups==prior,groups)
    warnings=re.findall(rb'CS\d{4}',read(qa/'offline/compiler.log'))
    need(warnings==[b'CS0169']*4,warnings)
    write(qa/'groups.json',json.dumps(groups,indent=2).encode())
    if layer.name=='Solo':
        sys.path.insert(0,str(P4/'solo/TwinBuild'))
        import twin
        ready.WORK=WORK  # Win15Walk's import sets the shared helper's default output directory.
        twin.entry_gate(project,True)
        art=twin.verify_solo.resources(project,qa)
        expected=json.loads(read(P4/'solo/Win15Walk/resources.json','83e9d1094a7e2bf59784816a6f6f01496814dc078d2041b5d96053d328a7e148'))
        expected['guids'] += 6+sum(k.endswith('.meta') for k in changes)
        need(art==expected,'resource drift')
        write(qa/'resources.json',json.dumps(art,ensure_ascii=False,indent=2).encode())
        ready.tools['compile_project'](project,qa/'probe',hud_probe)
        result=ready.tools['run'](qa/'probe','run','Game.dll')
        need(b'PASS isolated' in result and b'PASS HUD:' in result,'entry or HUD probe failed')
        twin.walk.verify(layer,qa,'finale')
    print(layer.name,'compiled four assemblies; CS0169 x4',flush=True)


def stage(source,run,approved):
    base=parents(source)
    sword,incoming=sword_inputs(approved)
    entry=manifest(TOWN/'entry.sha256',ENTRY_PIN)
    need(entry_delta(base,entry,{})==entry,'TwinTown entry drift')
    need(sword.keys()<=base['Walk'].keys(),'sword parent paths no longer common')
    result={}
    for name,old in base.items():
        project=source/name/'Project'
        changed=overlay(project,old,sword,incoming)
        before={k:old[k] for k in changed.keys() & old.keys()}
        delta={k:sha(v) for k,v in changed.items()}
        after=result[name]=old | delta
        layer=run/name
        write(layer/'before.sha256',listing(before))
        write(layer/'delta.sha256',listing(delta))
        patch=[]
        for k in sorted(changed):
            prior=read(project/k,before[k]) if k in before else b''
            if k in before: write(layer/'before'/k,prior)
            patch.extend(difflib.diff_bytes(difflib.unified_diff,prior.splitlines(keepends=True),
                changed[k].splitlines(keepends=True),b'a/'+k.encode(),b'b/'+k.encode()))
        write(layer/'changes.diff',b''.join(patch))
        ready.materialize(layer/'Project',project,after,changed)
        print(name,'candidate',len(after),sha(listing(after)),flush=True)
    write(run/'entry.sha256',listing(entry_delta(result,entry,incoming)))
    for name in PINS: verify(run/name,run/'qa'/name,incoming)
    for name in PINS:
        rollback(run/name,run/name/'rollback')
        need(ready.checked(source/name,PINS[name])==base[name],name)
    need(sword_inputs(approved)==(sword,incoming),'sword parent or overlay changed')
    print('PASS: two entry variants, four assemblies per entry, byte-for-byte rollback',flush=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--approved',help='approved SHA-256 of BattleJoin/SHA256SUMS')
    mode.add_argument('--undo',type=Path,help='prior stage to restore into a fresh location')
    ap.add_argument('--source',type=Path,default=DEFAULT,help='alternate location for the pinned TwinTown entries')
    args=ap.parse_args()
    need(WORK.resolve()==WORK,WORK)
    WORK.mkdir(exist_ok=True)
    ready.WORK=WORK
    run=Path(tempfile.mkdtemp(dir=WORK,prefix='undo-' if args.undo else 'merge-'))
    print(run,flush=True)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',
        **{k:str(run) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    if args.undo:
        origin=args.undo.absolute()
        need(origin.parent==WORK and origin.resolve(strict=True)==origin and origin.name.startswith('merge-'),origin)
        for name in PINS: rollback(origin/name,run/name)
    else:
        need(re.fullmatch('[0-9a-f]{64}',args.approved), 'explicit pin required')
        stage(args.source.absolute(),run,args.approved)


if __name__=='__main__': main()
