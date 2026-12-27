"""Check integrated interfaces, allowed package files and asset references without importing Unity."""
import csv
import io
import json
from pathlib import Path
import re
import zipfile
import hashlib
from PIL import Image
from audit import HERE, OLD, NEW, J07, J16, WORK, PACKS, log, sha, pins, require, text

RT=NEW/'Assets/Campaign/Runtime'
RES=NEW/'Assets/Resources'
PACKAGES='J02B J09 J10 J11 J12 J13 J14 J15 G03 G04 G05'.split()
CONFIG=json.loads(text(NEW/'Assets/Data/Campaign.json'))

def installed(old,new):
    require(old.keys() <= new.keys(),'candidate dropped a J07 file')
    archive=NEW.parent/'rollback-j07.zip'
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist())==len(old) and all(hashlib.sha256(z.read(p)).hexdigest()==h for p,h in old.items()),archive)
    log('PASS rollback-j07.zip',len(old),sha(archive))
    added=new.keys()-old.keys()
    allowed=set()
    for name in PACKAGES+['J09/WithJ10']:
        package=PACKS/name
        for src in (package/'Assets').rglob('*'):
            if not src.is_file(): continue
            rel=src.relative_to(package).as_posix()
            if not rel.endswith('.meta'):
                require(new.get(rel)==sha(src),'missing or changed '+rel)
                allowed.add(rel)
    extra=sorted(a for a in added if not a.endswith('.meta') and a not in allowed)
    require(not extra,('unaccounted additions',extra))
    require(all(a.startswith('Assets/') for a in added), 'unexpected root additions')
    changed={k for k in old if new[k]!=old[k]}
    require(all((a.startswith('Assets/Campaign/Runtime/') and a.endswith('.cs')) or a in
        {'Assets/Data/Campaign.json','Config/Animation.csv','Config/Campaign/ChapterSpawns.csv'} for a in changed),sorted(changed))
    log('PASS exact package payloads',len(allowed),'new files incl. metadata',len(added),'changed',len(changed),'no extra fixtures')
    # Added patch lines can interleave in the shared source, so check each in source order.
    # Scripts in G04/5 are covered by payload, runtime and hook checks, not unified diffs.
    for name in PACKAGES:
        for patch in sorted((PACKS/name).glob('*.patch')):
            source=None
            total=0
            for row in text(patch).splitlines():
                if row.startswith('+++ b/'):
                    source=NEW/row[6:]
                    lines=iter(text(source).splitlines())
                elif row.startswith('+') and row[1:].strip() and source:
                    line=row[1:].strip()
                    # G05 extends J15's pending expression in place; both guards are required.
                    if name=='J15' and line.startswith('internal bool Pending => EndingRetry || First.'):
                        line=line.replace('EndingRetry || First.', 'EndingRetry || EchoPending || First.')
                    require(any(current.strip()==line for current in lines),(patch.name,source,line))
                    total+=1
            require(total>0,patch)
            log('PASS additions',name+'/'+patch.name,total)

def registration():
    ids={}
    assets=NEW/'Assets'
    for p in assets.rglob('*'):
        if p.suffix!='.meta':
            require(Path(str(p)+'.meta').is_file(),('missing meta',p))
            continue
        require(p.with_suffix('').exists(),('orphan meta',p))
        guids=re.findall(r'^guid: ([a-f0-9]{32})$',text(p),re.M)
        require(len(guids)==1 and guids[0] not in ids,('bad GUID',p,guids))
        ids[guids[0]]=p.with_suffix('')
    scene=text(assets/'Scenes/Campaign.unity')
    refs={name:guid for name,guid in re.findall(r'(\w+): \{fileID: \d+, guid: (\w+)',scene) if not guid.startswith('0000000000000000')}
    require(all(guid in ids for guid in refs.values()),refs)
    require(ids[refs['m_Script']]==RT/'Adventure/M4Game.cs' and ids[refs['combatConfig']]==assets/'Data/Campaign.json','scene bindings')
    log('PASS .meta pairs, unique GUIDs',len(ids),'campaign scene references',len(refs))
    index={}
    for p in assets.rglob('*'):
        if not p.is_file() or p.suffix=='.meta' or 'Resources' not in p.parts: continue
        key='/'.join(p.with_suffix('').parts[p.parts.index('Resources')+1:])
        require(key.casefold() not in index,('ambiguous resource',key))
        index[key.casefold()]=key
    literal=set()
    for f in RT.rglob('*.cs'):
        literal.update(re.findall(r'Resources\.Load(?:<\w+>)?\(\s*"([^"]+)"\s*\)',text(f)))
    dyn=set('P4/story/'+k for k in re.findall(r'Add\(\d, "([^"]+)"',text(RT/'Features/story/StoryBook.cs')))
    bank=text(RT/'Adventure/SoundBank.cs')
    sounds=set(re.findall(r'^\s*"(\w+)" => \(\d,',bank,re.M))
    alerts=re.findall(r'\("Warning", "(\w+)"\) => "(\w+)"',bank)
    signals={r['id'] for r in CONFIG['enemyAttacks']}
    for fn,cue in [('MineEncounter.cs','mine_vent'),('CourtEncounter.cs','court_echo')]:
        require('"'+cue+'"' in text(RT/'Combat'/fn),fn)
        signals.add(cue)
    require(signals=={k for k,v in alerts} and all(v in sounds for k,v in alerts),alerts)
    dyn.update('CampaignSounds/'+k for k in sounds)
    bosses=re.search(r'EchoBossIds = \{ (.*?) \}',text(RT/'Adventure/EchoHuntHud.cs'))[1]
    dyn.update('P4/beast'+str(n)+'/'+k for n,k in enumerate(re.findall('"(\\w+)"',bosses),1))
    for key in sorted(literal|dyn): require(index.get(key.casefold())==key,key)
    log('PASS Resources keys',len(index),'direct literals',len(literal),'story/sound/echo dynamic',len(dyn),'warnings',len(alerts))

def hooks():
    required={
        'Adventure/Campaign.cs':['EndingRetry || EchoPending || First.RewardBlocked || route.PendingNode != null','ShowHomecoming?.Invoke(first)','ShowSummit()','OfferEcho()'],
        'Adventure/M4Game.cs':['game.ShowEchoBoard = () => OpenEchoHunt()','game.ShowSummit = OpenSummit','game.ShowHomecoming = OpenHomecoming','TickHomecoming() || TickAtlas()'],
        'Adventure/CampaignHud.cs':['Panel(22,634,1236,36)','i < Campaign.Slots.Length','Key(slot)','Key(BasicAttack)','Key(Chase)','Key(Break)','Key(Guard)','OutfitBook();','ForgeTile(item.itemId,x,256,32)','CombatBuildFactory.AppendItem(p,catalog,def,effects)','反面 · ','ThreatStrip(b,']+['ShowBoss%d(game.Battle)'%i for i in range(1,5)],
        'Features/forge/ForgePage.cs':['ItemIcons.Tile(id)','DrawRefining()','OpenEchoHunt();','TrailOpen(false)'],
        'Features/forge/ForgeTrailHud.cs':['DrawForgeRoute(fromCraft)'],
        'Features/j09/LandmarkHud.cs':['world.Close(); SyncPanel(); ShowRailCopper();'],
        'Features/hero/BattleHeroArt.cs':['UnlockedFrame('],
        'Combat/BattleSimulation.cs':['enemy == bellKeeper ? 240 : 900','StepBoss1(','ResetBoss1('],
        'Progression/CombatBuildFactory.cs':['ReverseItem(profile, profile.activePresetId','AddRefining(profile, preset.id, effects);'],
        'Progression/ProfileCodec.cs':['CurrentVersion = 5;','RequiredEcho(root)','DecodeSeals(profile, root)']}
    for f,markers in required.items():
        data=text(RT/f)
        for marker in markers: require(marker in data,(f,marker))
    log('PASS interface checks',sum(map(len,required.values())),'plus integrated package files')
    spawns={(s['nodeId'],s['instanceId'],s['enemyId'],int(s['x']),int(s['y'])) for s in csv.DictReader(io.StringIO(text(NEW/'Config/Campaign/ChapterSpawns.csv')))}
    require(spawns=={(room['nodeId'],s['instanceId'],s['enemyId'],s['x'],s['y']) for room in CONFIG['chapterRooms'] for s in room['spawns']},'exported spawns')
    log('PASS CSV vs Campaign.json spawns',len(spawns))

def images():
    def valid(name,size):
        f=RES/name
        with Image.open(f) as image:
            image.verify()
            require(image.size==size,(name,image.size))
    for key in 'shift shift_lit ferry ferry_rope ferry_lit well well_lit copper gate'.split():
        require('"'+key+'"' in text(RT/'Features/j09/LandmarkHud.cs'),key)
        valid('TownV02/Rumors/'+key+'.bytes',(128,96))
    valid('P4/beast3/rift-surge.png',(576,480))
    valid('P4/beast4/court-verdict.png',(1536,576))
    valid('P4/forge/items.png',(192,96))
    ids=re.findall(r'"(\w+)"',text(RT/'Features/j14/ItemIcons.cs'))
    require(len(ids)==len(set(ids))==31 and set(ids)=={i['id'] for i in CONFIG['items']},'icon mapping')
    variants=re.search(r'Looks = \{ (.*?) \}',text(RT/'Features/hero/BattleHeroArt.cs'))[1]
    for name in re.findall('"(\\w+)"',variants): valid('P4/j14/'+name+'.png',(336*6,186*11))
    clips=json.loads(text(RES/'P4/j14/motions.json'))['clips']
    segments={(s['id'],m['id']) for s in CONFIG['skills'] for m in s['segments']}
    frames=[]
    for row in clips:
        require((row['skill'],row['segment']) in segments and row['ms']==sorted(set(row['ms'])) and row['ms'][-1]<row['duration'],row)
        frames.extend(range(row['start'],row['start']+len(row['ms'])))
    require(frames==list(range(63)) and len(clips)==12,'motion frame map')
    log('PASS 9 town overlays / 2 boss atlases / 31 item IDs / 4 skill atlases, 12 segments, 63 frames each')

if __name__=='__main__':
    log('work',WORK)
    old=pins(OLD,'built-input.sha256',J07)
    new=pins(NEW,'candidate.sha256',J16)
    installed(old,new)
    registration()
    hooks()
    images()
    pins(NEW,'candidate.sha256',J16)
