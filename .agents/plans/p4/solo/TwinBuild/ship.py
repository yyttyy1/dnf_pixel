"""Opt-in Win64 stages for a separately approved twin-class UI candidate. Never run a Player."""
import argparse
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile
import zipfile

sys.dont_write_bytecode=True
from twin import (OUT, TMP, P4, HERE, PIN, PRODUCT, THEMES, read, write, save, tree, manifest,
                  listing, sha, need, entry_gate, resource_list, verify_inputs)


def module(path):
    spec=importlib.util.spec_from_file_location(path.stem,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


worker=module(HERE.parent/'Player/run.py')
scanner=module(HERE.parent/'Player/Atlas/scan.py')
full=module(HERE.parent/'WinSword/Build/full.py')
release=module(P4/'prep/P20/release.py')
digest=worker.digest
PLAYER=Path('Project/Builds/Campaign')
BUILDS=TMP.parents[1]/'Builds'
DATA='Campaign_Data/'
DLL=DATA+'Managed/DnfPixel.Campaign.dll'


def preflight(case,pin,qa,approved):
    need(pin!=PIN,'EchoJoin alone is preflight only. Await the approved UI candidate.')
    need(re.fullmatch('qa-[a-z0-9_]+',qa),qa)
    test=case/qa
    need(test.resolve(strict=True)==test and test.parent==case,test)
    report=json.loads(read(test/'preflight.json',approved))
    inputs,changes=verify_inputs(case,pin)
    need(report['candidate']==report['rollback']==pin and report['project']==sha(listing(inputs)) and
         report['ui_changes']==len(changes)>0 and report['product']==PRODUCT,'wrong QA source')
    for file,h in report['results'].items():
        need((test/file).resolve(strict=True).is_relative_to(test) and digest(test/file)==h,file)
    entry_gate(case/'Project',True)
    inventory=resource_list(case/'Project',inputs)
    need(inventory==json.loads(read(test/'resources.json')),'inventory changed')
    return inventory


def imports(log,resources):
    expected={(Path(v['path']).stem,v['channels'],v['frames'],v['rate'])
              for v in resources.values() if v['kind']==83}
    rows=re.findall(r'(?m)^M4 imported: (\w+) (\d+) (\d+) (\d+)\r?$',log)
    got={(name,int(c),int(f),int(rate)) for name,c,f,rate in rows}
    need(expected and len(rows)==len(expected)==log.count('M4 imported:') and got==expected,
         ('bad audio imports',len(rows),list(expected-got)[:4],list(got-expected)[:4]))


def binary_resources(data,inventory):
    pngs={k:tuple(v['size']) for k,v in inventory.items() if v['kind']==28}
    need(not scanner.scan(data,pngs,False),'texture dimensions or importer mismatch')
    ids=scanner.resource_map(scanner.objects(data/'globalgamemanagers'))
    payloads=scanner.objects(data/'resources.assets')
    need(ids.keys()==inventory.keys() and set(ids.values())==payloads.keys(),'missing or extra resources')
    # Compare TextAsset bytes directly (all five towns, scripts, wardrobe layers and atlases).
    # Check every actor page as actual RGBA as well as class, extent and format in scanner.scan.
    from PIL import Image
    pages=0
    with (data/'resources.assets.resS').open('rb') as stream:
        for key,spec in inventory.items():
            kind,body=payloads[ids[key]]
            name,i=scanner.text(body,0)
            need(kind==spec['kind'] and name==Path(spec['path']).stem,key)
            if kind==49:
                size=scanner.u32(body,i)
                value=body[i+4:i+4+size]
                need(len(value)==size and sha(value)==spec['sha'],key)
            elif kind==83:
                channels,rate,bits,duration=struct.unpack_from('<iiif',body,i+4)
                need((channels,rate)==(spec['channels'],spec['rate']) and bits>0 and
                     abs(duration*rate-spec['frames'])<=max(1,spec['frames']*1e-6),key)
            elif re.fullmatch(r'p4/j\d+/[^/]+/page\d+',key):
                pages+=1
                offset,size=struct.unpack_from('<QI',body,i+96)
                stream.seek(offset)
                fmt=scanner.u32(body,i+24)
                with Image.open(data.parents[2]/spec['path']) as img:
                    need(fmt==4 and img.mode=='RGBA' and list(img.size)==spec['size'] and
                         img.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()==stream.read(size),key)
    books=[spec for k,spec in inventory.items() if k.startswith('p4/j') and k.endswith('/index')]
    need(books and pages==sum(len(json.loads(read(data.parents[2]/b['path']))['pages']) for b in books),'actor pages')
    return pages


def binary_code(data):
    app=read(data/'app.info').decode('utf-8-sig').splitlines()
    need(app==['DuskBell',PRODUCT] and read(data/'globalgamemanagers').count(PRODUCT.encode())==1,'wrong product')
    dll=read(data/'Managed/DnfPixel.Campaign.dll')
    for name in [*full.PAGES.values(),*full.SUPPORT,'DrawRoster','OfferRange','StartSoloTrial','RegisterMist','RegisterLantern']:
        need(name.encode()+b'\0' in dll,name)
    for name in (*THEMES,'新建角色','召唤师 · 伙伴','剑士 · 近战','单机版不建立网络连接。','单机报价'):
        need(name.encode('utf-16le') in dll,name)
    for name in ('P4_SOLO_TEST','SoloDriver','TestHeld','TestDown','CheckTextures','DrawGm','DrawWardrobeLab','MCPForUnity'):
        need(all(name.encode(enc) not in dll for enc in ('utf8','utf-16le')),name)


def compile_player(case):
    p=case/'Project'
    need({item.name for item in p.iterdir()}=={'Assets','ProjectSettings','Tools','Config','Packages'},'clean project required')
    need(not any((case/k).exists() for k in ('offline.log','raw.sha256','validated.json','compiled.json')),'build exists')
    worker.process(p,worker.UNITY,['-quit','-disable-assembly-updater','-projectPath',p,'-executeMethod',
             'BuildCampaign.Build','-disablePackageManagerTraces','-noanalytics','-disableManagedDebugger',
             '-disableUnityConnect','-disableUpdateCheck','-silent-crashes'],case/'offline.log',3600)
    save(case/'compiled.json',dict(exit=0,log=digest(case/'offline.log'),project=digest(case/'inputs.sha256')))


def verify_player(case,inventory,approved):
    out=case/PLAYER
    need(not (case/'Project/Temp/UnityLockfile').exists() and out.resolve(strict=True)==out,'active or missing build')
    need(json.loads(read(case/'compiled.json'))==dict(exit=0,log=digest(case/'offline.log'),project=digest(case/'inputs.sha256')),'build result')
    log=read(case/'offline.log').decode('utf8',errors='replace')
    need('Build Finished, Result: Success.' in log and ('M4 player ready: '+str(out/'Campaign.exe')).replace('\\','/')
         in log.replace('\\','/'),'successful build required')
    imports(log,inventory)
    binary_code(out/DATA)
    pages=binary_resources(out/DATA,inventory)
    raw=tree(out)
    need({'Campaign.exe','UnityPlayer.dll',DLL,DATA+'Managed/DnfPixel.Characters.dll',DATA+'Managed/Assembly-CSharp.dll'}<=raw.keys(),'missing files')
    ship={n:h for n,h in raw.items() if 'DoNotShip' not in n}
    need(all(not release.residual(n) for n in ship),'development or profile residue')
    file=case/'raw.sha256'
    if file.exists(): need(read(file)==listing(raw),'modified build')
    else: write(file,listing(raw))
    evidence=dict(raw=digest(file),source=digest(case/'inputs.sha256'),candidate=digest(case/'candidate.sha256'),
                  preflight=approved,log=digest(case/'offline.log'),dll=raw[DLL],actor_pages=pages,resources=len(inventory))
    validated=case/'validated.json'
    if validated.exists(): need(json.loads(read(validated))==evidence,'changed validation evidence')
    else: save(validated,evidence)
    print('Validated for QA',evidence,flush=True)
    return ship,evidence


def native_gate(case,files,evidence,folder,pin):
    """The caller pins a human-reviewed native report separately from the build input."""
    need(folder.is_relative_to(TMP) and folder.resolve(strict=True)==folder and not folder.is_relative_to(case),folder)
    report=json.loads(read(folder/'native.json',pin))
    need(all(report[k]==evidence[k] for k in ('raw','candidate','dll')) and report['reviewed'] is True,'wrong build or no review')
    identity=report['identity']
    need(re.fullmatch('QA[0-9a-f]{11}',identity) and len(identity)==len(PRODUCT),'test identity')
    actual=tree(folder/'Player')
    expected=files.copy()
    for n in (DATA+'app.info',DATA+'globalgamemanagers'):
        original=read(case/PLAYER/n,files[n])
        need(original.count(PRODUCT.encode())==1,n)
        expected[n]=sha(original.replace(PRODUCT.encode(),identity.encode()))
    need(actual==expected,'QA Player differs beyond isolated identity')
    def proof(name):
        f=folder/name
        need(f.resolve(strict=True)==f and f.is_relative_to(folder) and not f.is_relative_to(folder/'Player'),name)
        return read(f,report['files'][name])
    for n in report['files']: need(proof(n),n)
    classes={'swordsman','summoner'}
    need({(item['class'],item['stage']) for item in report['runs']}>=
         {(c,s) for c in classes for s in ('first','reopen')},'missing class or reopen run')
    need(len({v['log'] for v in report['runs']})==len(report['runs']),'reused run log')
    for run in report['runs']:
        log=proof(run['log']).decode('utf8',errors='replace')
        need(run['exit']==0 and all(token in log for token in ('Direct3D 11','M4 campaign ready:','Town v02 ready:'))
             and not re.search(r'Exception|\bERROR\b',log),run['log'])
    gates={'roster','closedNetwork','oldSavesUnchanged','allMenus','fiveViews','mist','lantern',
           'swordFinale','summonFinale','swordReopen','summonReopen','townA','townB','townC'}
    need(gates<=report['checks'].keys(),'incomplete native QA')
    for key in gates:
        item=report['checks'][key]
        need(item['pass'] is True and item['evidence'],key)
        for n in item['evidence']: proof(n)
    thumbs=[]
    for key in ('roster','townA','townB','townC'):
        shots=[proof(n) for n in report['checks'][key]['evidence'] if n.lower().endswith('.png')]
        need(shots and all(s.startswith(b'\x89PNG\r\n\x1a\n') for s in shots),key)
        thumbs.append(sha(shots[0]))
    need(len(set(thumbs))==len(thumbs),'duplicate screenshots')


def handout(folder):
    path=r'%USERPROFILE%\AppData\LocalLow\DuskBell\TwinJourney15\CampaignProfile'
    docs={
        '玩法说明.txt':'暮铃镇 · 双职业单机预览 / Windows 64 位\n完整解压到新目录，在 Player 中双击 Campaign.exe。保留同目录所有文件。',
        '开始游戏.txt':('首次进入暮铃镇会使用剑士。按 F2 或打开冒险册 → 角色名册 → 新建角色，选择「召唤师 · 伙伴」。\n'
                        '切换角色后重开会记住出战者。方向键移动，Z 互动，X 普攻，C 跳跃，J 查任务，Esc 返回。改键以设置页为准。\n'
                        '在街道打开城镇风格，可分别比较五套城景和铜铃青釉、纸墨游记、绯红战徽三套界面。\n存档位置：'+path),
        '已知限制.txt':('双职业单机版仅提供本地报价预览，未开放组队、大厅、联机交割与双影演武。\n'
                        '本版存档独立，首次进入不导入旧剑士包。保留旧版目录；如需回退，先退出新版本再单独启动旧版本。\n'
                        '勿同时打开两个游戏窗口。换版前请先备份整个存档目录：'+path)}
    for name,body in docs.items(): write(folder/name,(body+'\n').encode('utf-8-sig'))
    return set(docs)


def publish(case,files,evidence,folder,pin):
    native_gate(case,files,evidence,folder,pin)
    stamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y%m%d-%H%M%S')
    label='暮铃镇-双职单机版-'+stamp+'-界面三案预览'
    stage=Path(tempfile.mkdtemp(dir=case,prefix='pack-'))
    root=stage/'stage/Player'
    for n,h in files.items():
        dst=root/n
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(case/PLAYER/n,dst)
        need(digest(dst)==h,n)
    docs=handout(root)
    package,errors=release.collect(root)
    need(not errors and package==files|{n:digest(root/n) for n in docs},errors or 'package mismatch')
    write(stage/'Player.sha256',release.manifest(package))
    lock=dict(format='P20-Win64-Mono-1',build=label,source=evidence['source'],rules=digest(case/'Project/Assets/Data/Campaign.json'),
              save='DuskBell/'+PRODUCT+'/CampaignProfile',protocol='single-player',manifest_sha256=digest(stage/'Player.sha256'))
    release.validate(lock)
    record=stage/'release.json'
    save(record,lock)
    lockpin=digest(record)
    path=stage/(label+'.zip')
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for n in sorted(package): z.write(root/n,'Player/'+n)
    audits={}
    def audit(target):
        report=release.verify(target,record,lockpin)
        need(report['ok'] and report['verified']==len(package),report['errors'])
        audits[target.name]=report
    audit(root.parent)
    audit(path)
    unpacked=stage/label
    with zipfile.ZipFile(path) as z: z.extractall(unpacked)
    audit(unpacked)
    side=stage/(label+'.sha256')
    checksum=digest(path)
    write(side,(checksum+'  '+path.name+'\n').encode())
    save(stage/'verification.json',dict(**evidence,qa=pin,lock=lockpin,zip=checksum,audits=audits))
    need(BUILDS.resolve(strict=True)==BUILDS and stage.resolve(strict=True)==stage and stage.parent==case,BUILDS)
    targets=[unpacked,path,side]
    for src in targets:
        dest=BUILDS/src.name
        need(src.resolve(strict=True)==src and src.parent==stage and dest.parent==BUILDS and dest.resolve()==dest and not dest.exists(),dest)
    for src in targets: src.rename(BUILDS/src.name)  # same-volume, non-replacing on Windows
    need(digest(BUILDS/path.name)==checksum and tree(BUILDS/label/'Player')==package,'published readback')
    print('Published',BUILDS/path.name,checksum,stage,flush=True)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('build','verify','publish'))
    cli.add_argument('run')
    cli.add_argument('qa')
    cli.add_argument('--pin',required=True,help='approved merged candidate.sha256 hash')
    cli.add_argument('--approved',required=True,help='reviewed preflight.json hash')
    cli.add_argument('--native',type=Path,help='separate isolated QA folder containing native.json and Player')
    cli.add_argument('--reviewed',help='approved SHA-256 of native.json')
    args=cli.parse_args()
    need(re.fullmatch('run-[a-z0-9_]+',args.run),args.run)
    need((bool(args.native),bool(args.reviewed))==(args.action=='publish',)*2,'both native evidence and its review required only for publish')
    case=OUT/args.run
    inventory=preflight(case,args.pin,args.qa,args.approved)
    if args.action=='build':
        compile_player(case)
        verify_inputs(case,args.pin)
    files,evidence=verify_player(case,inventory,args.approved)
    if args.action=='publish': publish(case,files,evidence,args.native.absolute(),args.reviewed)


if __name__=='__main__': main()
