from run import *
import re

published=index(PLAYER)
old={r.split('  ')[1] for r in (M4/'play-build-next/Player.sha256').read_text('utf-8').splitlines()}
assert set(published)==old | {'Campaign_Data/resources.assets'}
assert not (PLAYER/'CampaignProfile').exists()
assert not any(s.endswith(('.cs','.pdb','.log','.tmp','.bak','save.json','input.json')) for s in published)
assert digest((HERE/'玩法说明.txt').read_bytes())==published['玩法说明.txt']
assert (PLAYER/'Campaign_Data/app.info').read_text('utf-8').splitlines()==['CampaignPlay','DuskTownWorldJoin']
assembly='Campaign_Data/Managed/Assembly-CSharp.dll'
runtime=(PLAYER/assembly).read_bytes()
assert not any(n.encode() in runtime for n in ('BattlePilot','CampaignProbe','TrialInputs','TownProbe','TrialCueProbe','RescueProbe','TabProbe'))
assert all(n.encode() in runtime for n in ('MineCues','RiftCues','CourtCues','TrialCues','TrialFailureMenu','TownCanvas','WorldDriver','CampaignControls','TownMotion','TownWalkV02'))
resources=(PLAYER/'Campaign_Data/resources.assets').read_bytes()
asset_paths=[p for p in (PROJECT/'Assets/Resources/TownV02').rglob('*.bytes')]
assert len(asset_paths)==30
for path in asset_paths: assert path.read_bytes() in resources,path
scene=PROJECT/'Assets/Scenes/Campaign.unity'
meta=[p.read_text('utf-8-sig') for p in (PROJECT/'Assets').rglob('*.meta')]
refs={g for g in re.findall(r'guid: ([a-f0-9]{32})',scene.read_text('utf-8-sig')) if not g.startswith('0000000000')}
for g in refs: assert sum(('guid: '+g) in m for m in meta)==1,g
print('PASS included 30 byte-identical resources, scene refs:',len(refs))
base=json.loads((WORK/'stage.json').read_bytes())['baseline']
assert all(digest((BASE/'Project'/k).read_bytes())==v for k,v in base.items())
assert all(digest((PROJECT/k).read_bytes())==v for k,v in base.items() if k.endswith('.meta') or k.endswith('.unity'))
summary=''.join(f'{v}  {k}\n' for k,v in sorted(published.items())).encode('utf-8')
manifest=HERE/'Player.sha256'
if manifest.exists(): assert manifest.read_bytes()==summary
else:
    with manifest.open('xb') as output: output.write(summary)
print('files',len(published),'bytes',sum((PLAYER/p).stat().st_size for p in published))
print('manifest',digest(summary))
for k in ('Campaign.exe',assembly,'Campaign_Data/resources.assets','玩法说明.txt'): print(k,published[k])
try: fresh()
except RuntimeError: print('PASS existing Player guard')
else: raise RuntimeError('expected refusal')
