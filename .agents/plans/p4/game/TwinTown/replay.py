"""Create fresh projects, compile offline, restore independently and verify both entry boundaries."""
import argparse, difflib, json, os, re, tempfile
from pathlib import Path
from port import HERE, P4, PINS, BASE, ART, overlay
import ready
from ready import TMP, need, read, write, sha, manifest, listing, tools

WORK = TMP/'p4-game-twintown'
ready.WORK = WORK
DEFAULT = TMP/'p4-game-echojoin/merge-w5n0bz4i'


def entries(trees):
    walk, solo = trees['Walk'], trees['Solo']
    need(walk.keys()==solo.keys(),'file list mismatch')
    delta = {k:v for k,v in solo.items() if walk[k]!=v}
    entry = manifest(P4/'solo/Win15Walk/delta.sha256','7536171a6be48207fcfcab3d775891b036d9559aa5a03e708bc437b3090bc743')
    need(len(delta)==25 and delta.keys()==entry.keys() and all(delta[k]==entry[k] for k in entry.keys()-ART.keys()),'changed entry boundary')
    return delta


def check_code(d, name):
    data = {Path(k).name:v.decode() for k,v in d.items()}
    for key, checks in {
        'CampaignHud.cs':['DrawPaperStreet();','DrawCrestStreet();','DrawTownStreet();','DrawLanternNotice();','DrawHuntGuide();','试衣镜','镇景 Mod','城镇风格','技能学习与装配','RangeHud(game.Range)','DrawFerryMenu();','SoloTrialBar(181)'],
        'TownStyleHud.cs':['DrawLookPicker()', 'TownStyleCaption'],
        'TownHub.cs':['InputKey.K','InputKey.J','HubSkills','HubTrade','HubJournal','HubMailLabel(item.Name)'],
        'JournalBoard.cs':['JournalGroup.Leisure','JournalGroup.Challenge','journalOutings[g]?.Length','DrawOuting();'],
        'RosterHud.cs':['roster.CreateCampaign(rosterDraft, rosterClass, config);','CharacterClassCatalog.Summoner','DrawKeepsakeName();'],
        'M4Game.cs':['TownFrames.Dispose();','TownGlyphs.Dispose();','DisposeCrest();','world?.Ferries.Close();','ReleaseSkinMods();']
    }.items():
        for word in checks: need(word in data[key],(name,key,word))
    for key, words in {'M4Game.cs':['ConfigureExpedition(','PairFrame(','ExpeditionKeys('],
            'CampaignHud.cs':['DrawPair();','ExpeditionPanel();'], 'TownAtlas.cs':['DrawLobby(area);','ExchangeTick('],
            'TownHub.cs':['双人大厅','联机寄售'], 'M4Game.Trade.cs':['联机寄售']}.items():
        for word in words: need((word in data[key])==(name=='Walk'),(name,key,word))
    need('UseSwordSeat' not in data['RosterHud.cs'],name)
    for key in ('TownStreetHud.cs','TownPaperHud.cs','TownCrestHud.cs'):
        need('CharacterClassCatalog.Summoner' in data[key] and 'SetAtlas(TownStylePage)' in data[key],key)


def compile_at(layer,qa):
    qa.mkdir(parents=True)
    groups = tools['compile_groups'](qa,layer/'Project')
    expected = json.loads(read(HERE.parent/'EchoJoin/groups.json'))
    expected['DnfPixel.Campaign']['files'] += 6
    need(groups==expected,groups)
    warnings = re.findall(rb'CS\d{4}',read(qa/'offline/compiler.log'))
    need(warnings==[b'CS0169']*4,warnings)
    write(qa/'groups.json',json.dumps(groups,indent=2).encode())
    print(layer.name,'compiled four groups; CS0169 x4',flush=True)


def stage(root,run):
    parents,children = {},{}
    for name,pin in PINS.items():
        parents[name] = ready.checked(root/name,pin)
        need(parents[name]==manifest(HERE.parent/'EchoJoin'/name/'candidate.sha256',pin),name)
    entries(parents)
    for name,before in parents.items():
        project = root/name/'Project'
        layer = run/name
        delta = overlay(project,before,name)
        check_code(delta,name)
        changed = {k:sha(v) for k,v in delta.items()}
        after = children[name] = before | changed
        need(len(after)==2077 and len(changed)==29,name)
        for file,table in [('before.sha256',{k:before[k] for k in BASE}),('delta.sha256',changed),('candidate.sha256',after)]:
            if (HERE/name/file).exists(): need(read(HERE/name/file)==listing(table),file)
            if file!='candidate.sha256': write(layer/file,listing(table))
        for k in BASE: write(layer/'before'/k,read(project/k,before[k]))
        patch = []
        for k in sorted(delta):
            old = read(layer/'before'/k).decode().splitlines(True) if k in BASE else []
            patch.extend(difflib.unified_diff(old,delta[k].decode().splitlines(True),'a/'+k,'b/'+k))
        write(layer/'changes.diff',''.join(patch).encode())
        ready.materialize(layer/'Project',project,after,delta)
        print(name,'candidate',len(after),sha(listing(after)),flush=True)
    write(run/'entry.sha256',listing(entries(children)))


def restore(layer,dest):
    name = layer.name
    base = manifest(HERE.parent/'EchoJoin'/name/'candidate.sha256',PINS[name])
    rollback = {k:read(layer/'before'/k,base[k]) for k in BASE}
    need(manifest(layer/'before.sha256')=={k:base[k] for k in rollback},'undo inventory')
    applied = manifest(layer/'delta.sha256')
    need(applied.keys()==ART.keys(),'overlay mismatch')
    expected = base | applied
    need(ready.checked(layer,sha(listing(expected)))==expected,'candidate drift')
    ready.materialize(dest/'Project',layer/'Project',base,rollback)
    need(ready.checked(dest,PINS[name])==base,'rollback drift')
    print(name,'restored',len(base),PINS[name],flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--source',type=Path,help='alternative EchoJoin root containing both frozen entries')
    mode.add_argument('--undo',type=Path,help='previous merge directory; restore both entries into a new location')
    args = ap.parse_args()
    need(WORK.resolve()==WORK,WORK)
    WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=WORK,prefix='undo-' if args.undo else 'merge-'))
    print(run,flush=True)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',
        **{k:str(run) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    if args.undo:
        origin = args.undo.absolute()
        need(origin.parent==WORK and origin.resolve(strict=True)==origin and origin.name.startswith('merge-'),origin)
        for name in PINS: restore(origin/name,run/name)
        return
    source = (args.source or DEFAULT).absolute()
    stage(source,run)
    for name in PINS: compile_at(run/name,run/'qa'/name)
    for name,pin in PINS.items():
        restore(run/name,run/name/'rollback')
        ready.checked(source/name,pin)
    print('PASS: two projects, 25 entry differences, two compilations, two rollbacks',flush=True)


if __name__=='__main__': main()
