"""Collect this completed run's existing evidence without launching a second Player."""
from build import *

folder=clean(WORK/'startup-1798211631075488000')
manifest=HERE/'Player.sha256'
check(digest(manifest)=='29ee3d571ca32e307a6cde56203e18e66a98806d92bc16733247fb6e17b56d5f','Inventory drift')
inventory={line[66:]:line[:64] for line in manifest.read_text('utf8').splitlines()}
check(index(PLAYER)==inventory and not os.path.lexists(PLAYER/'CampaignProfile'),'Delivery changed')
check(all(digest(folder/k)==v for k,v in inventory.items()),'Smoke and candidate mismatch')
evidence={}
for key in ('first','muted','malformed'):
    log=clean(folder/(key+'.log')).read_text('utf8')
    bindings=json.loads(clean(folder/(key+'-bindings.json')).read_bytes())
    check(bindings==dict(tcp=0,udp=0) and 'Exception' not in log and all(k in log for k in
        ('Direct3D 11','Town v02 ready: 8 layers, 2 masks, H11, gate','M4 campaign ready: C1-01','· Lv.1','FMOD failed to initialize any audio devices')),key)
    evidence[key]=dict(sockets=bindings,log=digest(folder/(key+'.log')),noDevice=True)
for key in ('mute','reload','invalid'):
    msg=clean(folder/('preferences-'+key+'.log')).read_bytes().decode('gbk').strip()
    check('PASS actual DLL '+key in msg and ('使用安全默认值' if key=='invalid' else 'musicGain=0 sfxGain=0') in msg,key)
    evidence[key]=msg
profile=clean(folder/'CampaignProfile')
hero=json.loads(clean(profile/'save.json').read_text('utf-8-sig'))
check(hero['version']==3 and json.loads(hero['payload'])['level']==1,'Save')
check(clean(profile/'preferences.json').read_bytes()==b'{"version":1,"audio":','Invalid fixture changed')
evidence['filesAfterSmoke']=index(profile)
evidence['validFixture']=digest(folder/'valid-fixture.json')
evidence['playerManifest']=digest(manifest)
result=clean(folder/'results.json')
raw=json.dumps(evidence,ensure_ascii=False,indent=2).encode()
if result.exists(): check(result.read_bytes()==raw,'Evidence changed')
else: save(result,raw)
print(raw.decode('utf8'))
