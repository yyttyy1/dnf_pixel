"""Managed controls and source/resource gates; never invoke Unity.exe or a player."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import gzip, hashlib, json, re, runpy, struct, zlib
from entry import RT, ADV, FEATURES, PRODUCT, audio, once, span, need

HERE=Path(__file__).resolve().parent
P4=HERE.parents[1]
TMP=HERE.parents[3]/'tmp'


def packages(p,qa):
    # Same dependency selection as the previous WinSword production run. Never edit the source manifest.
    cache=TMP/'p4-j07/Project/Library/PackageCache'
    need(cache.resolve(strict=True)==cache,cache)
    deps=json.loads((p/'Packages/packages-lock.json').read_bytes())['dependencies']
    pins={}
    local=[]
    for k,row in deps.items():
        if k.startswith('com.unity.2d.') or k in {'com.unity.feature.2d','com.unity.collections',
                'com.unity.burst','com.unity.mathematics','com.unity.modules.tilemap'}: continue
        version=row['version']
        if row['source']=='builtin':
            pins[k]=version
            continue
        name=k+'@'+version
        src=cache/name
        need(row['source']=='registry' and k.startswith('com.unity.') and src.parent==cache and src.resolve(strict=True)==src,name)
        meta=json.loads((src/'package.json').read_bytes())
        need(meta['name']==k and meta['version']==version,name)
        pins[k]='file:../../pkgs/'+name
        local.append(name)
    need(len(pins)==19 and len(local)==5 and all(set(deps[k]['dependencies'])<=pins.keys() for k in pins),'offline dependencies')
    files=[]
    for name in sorted(local):
        for f in sorted((cache/name).rglob('*')):
            need(not f.is_symlink() and not f.is_junction(),f)
            if f.is_file(): files.append(f)
    def row(f):
        with f.open('rb') as src: digest=hashlib.file_digest(src,'sha256').hexdigest()
        return digest+'  '+f.relative_to(cache).as_posix()+'\n'
    with ThreadPoolExecutor(6) as pool: inventory=list(pool.map(row,files))
    need(len(inventory)==6443,'J07 cache size')
    table=''.join(inventory).encode()
    (qa/'cache.sha256').write_bytes(table)
    (qa/'offline-manifest.json').write_bytes(json.dumps({'dependencies':pins},indent=2).encode())
    return dict(local=local,builtin=len(pins)-len(local),files=len(inventory),manifest=hashlib.sha256(table).hexdigest())


def png(raw):
    need(raw.startswith(b'\x89PNG\r\n\x1a\n') and raw[12:16]==b'IHDR','PNG header')
    pos=8
    while pos<len(raw):
        size=struct.unpack_from('>I',raw,pos)[0]
        chunk=raw[pos+4:pos+8+size]
        need(zlib.crc32(chunk)==struct.unpack_from('>I',raw,pos+8+size)[0],'PNG CRC')
        pos+=size+12
    need(chunk==b'IEND','PNG end')
    return struct.unpack_from('>II',raw,16)


def atlases(art,images):
    counts=dict(atlases=0,pages=0,cells=0,frames=0,clothing=0)
    for path in sorted(art.glob('j*/*/index.json')):
        obj=json.loads(path.read_bytes())
        cells=obj['cells']
        need(obj['actor'] in ('swordsman','summoner') and len(obj['tones'])==6,path)
        counts['atlases']+=1
        counts['cells']+=len(cells)
        for i,page in enumerate(obj['pages']):
            need(images[path.parent/f'page{i}.png']==(page['w'],page['h']),path)
            counts['pages']+=1
        for c in cells:
            page=obj['pages'][c['page']]
            need(c['page']>=0 and 0<=c['x']<c['x']+c['w']<=page['w'] and 0<=c['y']<c['y']+c['h']<=page['h'],path)
        for clip in obj['clips']:
            for slot,frame in enumerate(clip['frames']):
                # TownMotion reserves 44..63. PaintWalker reads slots 38..43 from the idle book.
                if not frame:
                    need(path.parent.name=='town' and clip['id']=='town' and 38<=slot<64,(path,slot))
                    continue
                counts['frames']+=1
                # WornBook.Valid treats -1 as transparent; cells are one-based, pages zero-based.
                for field in ('body','hands','weapon','front','back'):
                    need(all(n==-1 or 1<=n<=len(cells) for n in frame[field]),(path,field))
    for path in sorted(art.glob('cloth-*-index.bytes')):
        header=path.read_bytes()
        raw=gzip.decompress(path.with_name(path.name.replace('-index','')).read_bytes())
        need(re.fullmatch(rb'[a-f0-9]{64}',header[:64]),path)
        pos=0
        for *families,w,h,start,n in struct.iter_unpack('<8HiH',header[64:]):
            need(start==pos and 0<w<=256 and 0<h<=192,path)
            pos+=5*n
            need(pos<=8388608 and all(idx<w*h for idx, in struct.iter_unpack('<H3x',raw[start:pos])),path)
        need(pos==len(raw),path)
        counts['clothing']+=1
    need(counts['atlases']==counts['clothing']==7,counts)
    return counts


def resources(p,qa):
    def text(k): return (p/k).read_text('utf-8-sig')
    full=runpy.run_path(str(HERE.parent/'WinSword/Build/full.py'))
    dll=(qa/'offline/DnfPixel.Campaign.dll').read_bytes()
    for symbol in [*full['PAGES'].values(),*full['SUPPORT'],'DrawRoster','OfferRange','StartSoloTrial','RegisterMist','RegisterLantern']:
        need(symbol.encode()+b'\0' in dll,symbol)
    for symbol in ['P4_SOLO_TEST','SoloDriver','TestHeld','TestDown','CheckTextures','DrawGm','DrawWardrobeLab','MCPForUnity']:
        need(symbol.encode() not in dll,symbol)
    flags=(qa/'offline/DnfPixel.Campaign.rsp').read_text('utf-8-sig')
    need('-define:UNITY_STANDALONE_WIN' in flags and '-define:NET_STANDARD_2_1' in flags, 'target')
    forbidden=r'(?:P\d+_|J\d+_|.*(?:GM|MIRROR|TALISMAN|RUNE|DEVELOPMENT_BUILD|UNITY_EDITOR|UNITY_INCLUDE_TESTS))'
    need(not re.search('(?m)^-define:'+forbidden,flags),'unexpected release symbol')
    sources='\n'.join(f.read_text('utf-8-sig') for f in (p/RT).rglob('*.cs'))
    need(not re.search('(?m)^#define '+forbidden,sources) and '护石' not in sources and 'new Socket(' not in sources,'gated feature')
    settings=text('ProjectSettings/ProjectSettings.asset')
    for key in ['productName: '+PRODUCT,'companyName: DuskBell','scriptingDefineSymbols: {}','Standalone: com.duskbell.twinjourney15']:
        need(key in settings,key)
    for k,required,forbidden in [
        (ADV+'FerryHud.cs',['try { RegisterMist();','try { RegisterLantern();'],['try { RegisterMirror();','game.TryLesson =']),
        (ADV+'M4Game.cs',['canvas.LoadStyle(DataFolder)','AttachTravel();','ResidentModView.Bind(LocalClothesRoot)','canvas.LoadScenery(LocalClothesRoot)','UpgradeAdventures(DataFolder, config, 15)'],['ConfigureExpedition(','PairFrame(','ExpeditionKeys(']),
        (ADV+'CampaignTown.cs',['OfferRange();','OfferLantern();'],['OfferMirrorLesson(', 'PickMirrorLesson(']),
        (ADV+'CampaignHud.cs',['DrawLanternNotice();','城镇风格','试衣镜','镇景 Mod'],['DrawPair();']),
        (ADV+'QuayHud.cs',['SoloDoor('],['RingLobby(','演武']),
        (FEATURES+'roster/RosterHud.cs',['新建角色','剑士 · 近战','召唤师 · 伙伴','roster.CreateCampaign(rosterDraft, rosterClass, config);'],['UseSwordSeat']),
        (FEATURES+'wardrobe/GameMirror.cs',['Path.GetDirectoryName(DataFolder), "local-appearance"'],[]),
        (FEATURES+'Market/M4Game.Trade.cs',['单机报价'],['联机寄售','ExchangePage'])]:
        src=text(k)
        need(all(x in src for x in required) and not any(x in src for x in forbidden),k)
    editor=text('Assets/Editor/BuildCampaign.cs')
    need('scenes = new[] { "Assets/Scenes/Campaign.unity" }' in editor and
         'BuildTarget.StandaloneWindows64, options = BuildOptions.None' in editor,'BuildCampaign')
    sounds=audio(p)
    need(all(f'Audio("{name}", {c}, {n});' in editor for name,(c,n) in sounds.items()),'audio gate')
    ids={}
    for f in (p/'Assets').rglob('*.meta'):
        guid=re.search(r'(?m)^guid: ([a-f0-9]{32})$',f.read_text('utf-8-sig'))[1]
        asset=f.with_suffix('')
        need(guid not in ids and asset.exists(),f)
        ids[guid]=asset.relative_to(p).as_posix()
    scene=text('Assets/Scenes/Campaign.unity')
    refs={k:ids[g] for k,g in re.findall(r'(\w+): \{fileID: \d+, guid: (\w+)',scene) if not g.startswith('0000000000000000')}
    need(refs['m_Script']==ADV+'M4Game.cs' and refs['combatConfig']=='Assets/Data/Campaign.json' and
         {'heroPrefab','enemySprite','battleMountain','battleTower'}<=refs.keys(),refs)
    root=p/'Assets/Resources'
    images={f:png(f.read_bytes()) for f in root.rglob('*.png')}
    textures=len(images)
    town=root/'TownV02'
    for f in town.rglob('*.bytes'):
        raw=f.read_bytes()
        if f.stem in ('broken','repaired','mist-east','mist-west','bell_quay_walkmask'):
            need(len(raw)==(1536*864 if f.stem in ('broken','repaired') else 640*360) and set(raw)=={0,255},f)
        elif f.stem=='bell_quay_objects': need(json.loads(raw)['mapId']=='bell_quay',f)
        else: images[f]=png(raw)
    styles={}
    for name in full['STYLES']:
        f=town/(name+'.bytes')
        need(images[f]==(1536,864),name)
        styles[name]=hashlib.sha256(f.read_bytes()).hexdigest()
    need(len(set(styles.values()))==5 and textures>=199,'styles or textures')
    for f in root.rglob('*'):
        if f.is_file() and f.suffix!='.meta': need(f.with_name(f.name+'.meta').is_file(),f)
    return dict(guids=len(ids),scene=refs,styles=styles,interfaces=full['PAGES'],textures=textures,
                binaryPNG=len(images)-textures,audio=len(sounds),actors=atlases(root/'P4',images))


def pages(tools,p,case,sources):
    tools['hub'](p,case,sources)
    original=P4/'game/HubJoin/Recorder.cs'
    rec=original.read_text('utf8')
    rec=once(rec,'openKeys,openingExpedition;', 'openKeys;')
    rec=once(rec,'static void Main(){ foreach','static void Main(){ Solo.CheckEntry(); foreach')
    rec=once(rec,'void DrawEchoHunt() {}','void DrawLanternNotice()=>throw new Exception("unexpected lantern notice"); void DrawEchoHunt() {}')
    rec=once(rec,'void CloseWardrobe() {}','''void CloseWardrobe() {}
        bool ModLocked=>world.Party!=null;
        void CloseResidentMods() {}
        void OpenTownMods()=>SetAtlas(AtlasPage.TownMods);
        void OpenFittingRoom()=>SetAtlas(AtlasPage.Wardrobe);
        void DrawTownMods()=>GUI.Labels.Add("town preview");''')
    rec=once(rec,'internal sealed partial class PreviewCanvas\n    {','''internal sealed partial class PreviewCanvas
    {
        internal sealed class Scratch { internal void Dispose() {} }
        internal readonly Scratch Sample=new Scratch();''')
    rec=span(rec,'            Check(atlas==AtlasPage.Guide && GUI.Tabs.Count', '            foreach(var item in HubTabs.Where', '''            Check(atlas==AtlasPage.Guide && GUI.Tabs.Count==17,"solo tab count");
            foreach (var forbidden in new[]{"双人大厅","召唤试炼","剑技道场","联机寄售","旧档继承","演武","护石"})
                Check(!summary.Contains(forbidden),forbidden);
            foreach (var page in new[]{AtlasPage.Saves,AtlasPage.Sword,AtlasPage.Summon,AtlasPage.Lobby,(AtlasPage)187})
            {
                SetAtlas(page); Check(atlas==AtlasPage.Guide && !HubAllowed(page),"not closed: "+page);
            }
''')
    rec=span(rec,'            Draw("双人大厅");','            Draw("技能");','')
    rec=span(rec,'            KeyPress(InputKey.F3); Check(atlas==AtlasPage.Lobby', '        }\n        void Play()', '''            Check(!KeyPress(InputKey.F3),"lobby shortcut"); Street();
''')
    rec=span(rec,'            Check(!KeyPress(InputKey.F3) && KeyPress(InputKey.F7)', '            KeyPress(InputKey.P); Draw();', '''            Check(!KeyPress(InputKey.F3) && !KeyPress(InputKey.F7),"fallback lobby"); Street();
            keys.RestoreDefaults();
''')
    rec=once(rec,'Draw("交易"); Draw(); Check(tradeDesk', 'Draw("交易"); Check(!Draw().Contains("联机寄售"),"exchange"); Check(tradeDesk')
    (case/'Recorder.cs').write_bytes(rec.encode())
    sources[sources.index(original)]=case/'Recorder.cs'
    sources.append(HERE/'Solo.cs')


def verify(tools,qa,p):
    case=qa/'menu'
    tools['compile_project'](p,case,lambda p,c,s:pages(tools,p,c,s))
    log=tools['run'](case,'run','Game.dll').decode()
    need('PASS isolated' in log and all(job+': ' in log for job in ('swordsman','summoner')),log)
    return dict(menu=log.splitlines(),resources=resources(p,qa),offline=packages(p,qa))
