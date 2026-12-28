"""Prepare a verified Win64 twin-class project. No Editor or Player in the default mode."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'Win15Walk'))
import prepare as walk
from prepare import ready, verify_solo, read, write, sha, listing, need, manifest, P4, TMP, tools
from entry import audio, RT, ADV, FEATURES, PRODUCT

OUT=TMP/'p4-twinbuild'
ECHO=P4/'game/EchoJoin/Solo/candidate.sha256'
SOURCE=TMP/'p4-game-echojoin/merge-w5n0bz4i/Solo'
PIN='986ced499d90ae36a9f04369e3b904988d4051d0c9f243b342fc519e554cdbc4'
CACHE=TMP/'p4-j07/Project/Library/PackageCache'
DEPS='a4f67e8ff17a7c7940f5ab0819058b5f97aef6fb4d2d208e6921570a9bf5c4f1'
LOCK='Packages/packages-lock.json'
PACKAGE='Packages/manifest.json'
ASSETS='Assets/Resources/'
ROOTS={'Assets','Config','Tools','ProjectSettings','Packages'}
THEMES=('铜铃青釉','纸墨游记','绯红战徽')


def save(path,data):
    write(path,(json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())


def tree(root,dirs=None):
    """Never follow links. Project input scans exclude Unity's generated siblings after build."""
    need(root.resolve(strict=True)==root,root)
    files=[]
    for path in [root/k for k in dirs] if dirs else [root]:
        need(path.resolve(strict=True)==path and path.is_dir(),path)
        for f in path.rglob('*'):
            need(not f.is_symlink() and not f.is_junction(),f)
            if f.is_file(): files.append(f)
    def row(f):
        import hashlib
        with f.open('rb') as src: digest=hashlib.file_digest(src,'sha256').hexdigest()
        return f.relative_to(root).as_posix(),digest
    with ThreadPoolExecutor(6) as pool: return dict(pool.map(row,files))


def check_delta(files,pin):
    base=manifest(ECHO,PIN)
    need(len(base)==2065 and base.keys()<=files.keys() and sha(listing(files))==pin,'wrong source or missing files')
    changed={k:h for k,h in files.items() if base.get(k)!=h}
    if pin==PIN:
        need(not changed,'changed EchoJoin')
        return changed
    # Only a separately approved UI port may supersede EchoJoin; never overlay the sword files here.
    allowed=manifest(HERE.parent/'TownJoin/SHA256SUMS','795a805ccebb4fd02402fce50e4b30187adea2e5ff831142d6186ad46b0c6b73')
    allowed={n.removeprefix('overlay/') for n in allowed}
    need(changed.keys()<=allowed and files.keys()-base.keys()==allowed-base.keys(),'unexpected UI delta')
    return changed


def edits(project,files,offline):
    pins=json.loads(offline)['dependencies']
    lock=json.loads(read(project/LOCK,files[LOCK]))['dependencies']
    revised={k:dict(version=v,depth=0,source='local' if v.startswith('file:') else 'builtin',
                    dependencies=lock[k]['dependencies']) for k,v in pins.items()}
    # Unity serializes local dependency maps in package.json order, not registry order.
    for name,v in revised.items():
        if v['source']=='local':
            local=json.loads(read(CACHE/Path(v['version']).name/'package.json')).get('dependencies',{})
            need(local==v['dependencies'],name)
            v['dependencies']=local
    converted={PACKAGE:offline,LOCK:(json.dumps({'dependencies':revised},indent=2)+'\n').encode()}
    need(sha(converted[LOCK])=='ab4416d17628cd983e48ac65ddae2f95cc01b719fff1ee6328641c5e5537772d','lock drift')
    for n in files:
        if n.startswith(ASSETS) and n.endswith('.png'):
            key=n+'.meta'
            raw=read(project/key,files[key])
            need(raw.count(b'textureShape: 2')==1 and raw.count(b'textureShape:')==1,key)
            converted[key]=raw.replace(b'textureShape: 2',b'textureShape: 1')
    return converted


def copy(src,dest,expected,changes=None):
    need(dest.is_relative_to(OUT) and dest.resolve()==dest and not dest.exists(),dest)
    changes=changes or {}
    def one(k):
        data=changes[k] if k in changes else read(src/k,expected[k])
        write(dest/k,data)
    with ThreadPoolExecutor(6) as pool: list(pool.map(one,expected))
    need(tree(dest)==expected,dest)


def verify_pkgs(case):
    p=case/'Project/Packages'
    deps=json.loads(read(p/'manifest.json'))['dependencies']
    lock=json.loads(read(p/'packages-lock.json'))['dependencies']
    need(deps=={k:v['version'] for k,v in lock.items()} and len(lock)==19,'offline graph')
    versions={k:v.rsplit('@',1)[-1] for k,v in deps.items()}
    local=[]
    for name,v in lock.items():
        need(v['depth']==0 and all(versions[k]==h for k,h in v['dependencies'].items()),name)
        if v['source']=='builtin':
            need(v['version']=='1.0.0',name)
            continue
        folder=name+'@'+versions[name]
        need(v['source']=='local' and v['version']=='file:../../pkgs/'+folder,name)
        dst=(p/v['version'][5:]).resolve(strict=True)
        need(dst==case/'pkgs'/folder and dst.parent==case/'pkgs',folder)
        info=json.loads(read(dst/'package.json'))
        need(info['name']==name and info['version']==versions[name] and info.get('dependencies',{})==v['dependencies'],name)
        local.append(folder)
    need(len(local)==5 and tree(case/'pkgs')==manifest(case/'cache.sha256',DEPS),'cache mismatch')


def rollback(case,dest):
    origin=manifest(case/'candidate.sha256')
    pin=sha(listing(origin))
    check_delta(origin,pin)
    edited=tree(case/'before')
    need(edited=={k:origin[k] for k in edited},'changed recovery data')
    copy(case/'Project',dest/'Project',origin,{k:read(case/'before'/k,h) for k,h in edited.items()})
    write(dest/'candidate.sha256',listing(origin))
    need(edits(dest/'Project',origin,read(case/'offline-manifest.json')).keys()==edited.keys(),'incomplete recovery set')
    return pin


def stage(src,pin):
    need(OUT.resolve()==OUT,OUT)
    OUT.mkdir(exist_ok=True)
    files=ready.checked(src,pin)
    changed=check_delta(files,pin)
    case=Path(tempfile.mkdtemp(prefix='run-',dir=OUT))
    print('Run:',case,flush=True)
    write(case/'candidate.sha256',listing(files))
    write(case/'ui.sha256',listing(changed))
    deps=verify_solo.packages(src/'Project',case)
    need(deps['manifest']==DEPS,'cache hash')
    offline=read(case/'offline-manifest.json','4ae3237cb8fc3eae212735d273a1aaec92c3c99fdc79b9846db0d3185664b849')
    converted=edits(src/'Project',files,offline)
    diff={k:sha(v) for k,v in converted.items()}
    need(all(files[k]!=v for k,v in diff.items()),'unexpected unchanged edits')
    for k in converted: write(case/'before'/k,read(src/'Project'/k,files[k]))
    copy(src/'Project',case/'Project',files|diff,converted)
    write(case/'inputs.sha256',listing(files|diff))
    write(case/'delta.sha256',listing(diff))
    copy(CACHE,case/'pkgs',manifest(case/'cache.sha256',DEPS))
    verify_pkgs(case)
    need(rollback(case,case/'rollback')==pin and ready.checked(src,pin)==files,'recovery mismatch')
    print('Stage and rollback:',len(files),len(diff),'edits;',len(changed),'UI changes',flush=True)
    return case


def verify_inputs(case,pin):
    need(case.parent==OUT and re.fullmatch('run-[a-z0-9_]+',case.name) and case.resolve(strict=True)==case,case)
    files=manifest(case/'candidate.sha256',pin)
    changes=check_delta(files,pin)
    need(read(case/'ui.sha256')==listing(changes),'UI inventory drift')
    original=case/'rollback/Project'
    need(tree(original)==files and read(case/'rollback/candidate.sha256',pin)==listing(files),'recovery drift')
    new=edits(original,files,read(case/'offline-manifest.json','4ae3237cb8fc3eae212735d273a1aaec92c3c99fdc79b9846db0d3185664b849'))
    need(tree(case/'before')=={k:files[k] for k in new},'backup drift')
    delta={k:sha(data) for k,data in new.items()}
    expected=files|delta
    need(read(case/'delta.sha256')==listing(delta) and read(case/'inputs.sha256')==listing(expected) and
         tree(case/'Project',ROOTS)==expected,'input drift')
    verify_pkgs(case)
    return expected,changes


def resource_list(project,inputs):
    sounds=audio(project)
    editor=read(project/'Assets/Editor/BuildCampaign.cs').decode()
    calls=re.findall(r'Audio\("(\w+)", (\d+), (\d+)\);',editor)
    need(len(calls)==len(sounds) and {k:(int(c),int(f)) for k,c,f in calls}==sounds,'editor audio names')
    items={}
    for n,h in inputs.items():
        if not n.startswith(ASSETS) or n.endswith('.meta'): continue
        f=Path(n)
        key=n[len(ASSETS):-len(f.suffix)].lower()
        need(key not in items and n+'.meta' in inputs,n)
        spec=dict(path=n,sha=h,kind={'.png':28,'.wav':83,'.bytes':49,'.json':49}[f.suffix])
        if spec['kind']==83:
            c,s=sounds[f.stem]
            spec.update(channels=c,frames=s,rate=48000)
        if spec['kind']==28:
            dims=verify_solo.png(read(project/n,h))
            meta=read(project/(n+'.meta')).decode()
            need(max(dims)<=4096 and all(x in meta for x in ('textureShape: 1','enableMipMap: 0',
                 'filterMode: 0','wrapU: 1','wrapV: 1','wrapW: 1','nPOTScale: 0')) and
                 set(re.findall(r'textureCompression: (\d+)',meta))=={'0'},n)
            spec.update(size=list(dims))
        items[key]=spec
    return items


def entry_gate(p,merged):
    def text(n): return read(p/n).decode('utf-8-sig')
    settings=text('ProjectSettings/ProjectSettings.asset')
    for line in ['productGUID: 4bc0d2225537488e84cfaa2320a4ed58','productName: TwinJourney15',
                 'companyName: DuskBell','bundleVersion: 1.5.0','Standalone: com.duskbell.twinjourney15',
                 'scriptingDefineSymbols: {}','overrideDefaultApplicationIdentifier: 1']:
        need(sum(s.strip()==line for s in settings.splitlines())==1,line)
    need('m_EditorVersion: 2022.3.62f3' in text('ProjectSettings/ProjectVersion.txt'),'editor drift')
    main=text(ADV+'M4Game.cs')
    atlas=text(ADV+'TownAtlas.cs')
    hub=text(FEATURES+'Market/TownHub.cs')
    sources='\n'.join(src.read_text('utf-8-sig') for src in (p/RT).rglob('*.cs'))
    need(not re.search(r'\b(?:ConfigureExpedition|PumpExpedition|ExpeditionKeys|PairFrame)\s*\(',main),'expedition gate')
    need(not re.search(r'\b(?:TcpListener|TcpClient|UdpClient|HttpClient|WebClient|WebRequest|UnityWebRequest|Dns)\b|new\s+(?:\w+\.)*Socket\s*\(',sources),'network gate')
    # The keyboard editing guard still names the legacy page, but never opens it.
    routes=hub+atlas.replace('bool editing = atlas == AtlasPage.Roster || atlas == AtlasPage.Saves;', '')
    need(not any(x in routes for x in ('AtlasPage.Lobby','ExchangePage','AtlasPage.Summon','AtlasPage.Sword','AtlasPage.Saves')),'atlas')
    need('case AtlasPage.Roster:' in atlas and 'DrawRoster(' in atlas and 'InputKey.F2' in sources,'roster')
    need(hub.count('new HubTab(')==17 and set(re.findall('(?m)^#if (HUB_\\w+)',hub))<=set(re.findall('(?m)^#define (HUB_\\w+)',hub)),'hub tabs')
    for method in ('DrawCharacter','DrawItems','DrawShop','DrawSalvage','DrawAuction','DrawTrade','DrawMail',
                   'DrawJournalBoard','RouteStreet','DrawResult','DrawRoster','DrawTownStyle','ApplyTownStyle'):
        need(len(re.findall(r'\b'+method+r'\b',sources))>=2,method)
    if merged: need(all(t in sources for t in THEMES),'town themes')


def solo_probe(p,case,sources):
    # Exercise the entry logic of the exact successor, without stubbing or transplanting its new UI.
    sources.append(HERE.parent/'Win15Ready/Solo.cs')
    write(case/'Entry.cs',b'class EntryProbe { static void Main() { Solo.CheckEntry(); } }\n')
    sources.append(case/'Entry.cs')


def inspect(case,pin):
    inputs,changes=verify_inputs(case,pin)
    qa=Path(tempfile.mkdtemp(prefix='qa-',dir=case))
    print('QA:',qa,flush=True)
    p=case/'Project'
    entry_gate(p,bool(changes))
    resources=resource_list(p,inputs)
    save(qa/'resources.json',resources)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',
                      **{k:str(qa) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    groups=tools['compile_groups'](qa,p)
    expected=json.loads(read(HERE.parent/'Win15Walk/groups.json','c6f74b9deb76eb419c0b32f600ed6da14f423e1369aab6579a09d3612d0904bd'))
    base=manifest(ECHO,PIN)
    expected['DnfPixel.Campaign']['files']+=sum(n.endswith('.cs') for n in inputs.keys()-base.keys())
    need(groups==expected,groups)
    warnings=re.findall(rb'CS\d{4}',read(qa/'offline/compiler.log'))
    need(warnings==[b'CS0169']*4,warnings)
    art=verify_solo.resources(p,qa)
    ref=json.loads(read(HERE.parent/'Win15Walk/resources.json','83e9d1094a7e2bf59784816a6f6f01496814dc078d2041b5d96053d328a7e148'))
    ref['guids']+=sum(n.endswith('.meta') for n in inputs.keys()-base.keys())
    need(art==ref,art)
    print('Managed groups, source guard, resources:',len(resources),flush=True)
    if not changes:
        walk.verify(case,qa,'menu')
        need(read(qa/'menu/run.log')==read(HERE.parent/'Win15Walk/menu.txt'),'menu log drift')
    else:
        tools['compile_project'](p,qa/'menu',solo_probe)
        need(b'PASS isolated' in tools['run'](qa/'menu','run','Game.dll'),'entry gate')
    walk.verify(case,qa,'finale')
    need(tree(p)==inputs,'source changed during preflight')
    results={k:sha(read(qa/k)) for k in ['resources.json','menu/run.log','finale/run.log','finale/matrix.csv','finale/hud.txt']}
    report=dict(candidate=pin,rollback=pin,project=sha(listing(inputs)),files=len(inputs),ui_changes=len(changes),
                company='DuskBell',product=PRODUCT,groups=groups,existing_CS0169=len(warnings),assets=art,
                resource_count=len(resources),dependencies=DEPS,offline_files=len(manifest(case/'cache.sha256')),
                menus='entry + 274 checks per class' if not changes else 'entry only; full UI QA mandatory',
                editor=False,player=False,release=False,results=results)
    save(qa/'preflight.json',report)
    print('PASS preflight',qa.name,report['project'],flush=True)
    return qa


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--source',type=Path,help='approved UI layer with candidate.sha256 and Project')
    cli.add_argument('--pin',help='SHA256 of candidate.sha256; required for every successor')
    cli.add_argument('--check',help='rerun in a fresh qa directory under a private run')
    cli.add_argument('--undo',help='restore into a new private sibling; never replace existing files')
    args=cli.parse_args()
    need(sum(bool(x) for x in (args.source,args.check,args.undo))<=1,'choose one operation')
    need(not args.source or args.pin,'missing approved candidate hash')
    pin=args.pin or PIN
    if args.undo or args.check:
        name=args.undo or args.check
        need(re.fullmatch('run-[a-z0-9_]+',name),name)
        case=OUT/name
        if args.undo:
            verify_inputs(case,pin)
            dest=Path(tempfile.mkdtemp(prefix='restore-',dir=OUT))
            need(rollback(case,dest)==pin,'restore mismatch')
            print('PASS recovered',dest,pin)
            return
    else:
        case=stage(args.source.absolute() if args.source else SOURCE,pin)
    inspect(case,pin)


if __name__=='__main__': main()
