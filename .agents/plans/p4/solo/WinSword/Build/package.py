"""Stage a fresh portable folder and ZIP. Keep QA copies, saved games and development files out."""
import argparse
import datetime
import json
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

from build import HERE, SWORD, TMP, PLAYER, COMPANY, PRODUCT, output, check, digest, load
from smoke import private_case
import full


RELEASE = load(HERE.parents[2]/'prep/P20/release.py')
BUILDS = TMP.parents[1]/'Builds'


def handout(folder, label):
    source = SWORD/'Guide/Full/开始游戏.txt'
    text = source.read_text(encoding='utf-8-sig')
    check(text.count('@SAVE@') == 1 and all(t in text for t in ('新建剑士','城镇风格','拍卖行','玩家交易','邮箱','追踪此项')), source)
    folder_name = rf'%USERPROFILE%\AppData\LocalLow\{COMPANY}\{PRODUCT}\CampaignProfile'
    text = text.replace('@SAVE@',folder_name)
    (folder/'开始游戏.txt').write_text(text,encoding='utf-8-sig')
    (folder/'玩法说明.txt').write_text(
        f'{label}  |  Windows 64 位\n\n完整解压到新目录，进入 Player，双击 Campaign.exe。\n'
        '请将 Campaign_Data、MonoBleedingEdge 等文件与程序放在一起。\n'
        '建角、操作、首战、存档与单人终局的指引见同目录《开始游戏.txt》。\n',encoding='utf-8-sig')
    (folder/'已知限制.txt').write_text(
        f'{label}\n\n此试玩版开放单人剑士旅程。玩家交易可准备报价；实际联机与交割暂未开放。\n'
        '首次运行建议直接使用初行剑士。不同版本共用本机存档，换版本前请先退出游戏，备份整个存档目录。\n'
        f'存档位置：{folder_name}\n'
        '旧版存档兼容性尚未全面验证，建议保留旧包及其存档副本，避免在两个窗口同时游玩。\n',encoding='utf-8-sig')


def pack(case, suffix, publish):
    full.player(case,load(PLAYER/'Atlas/scan.py'))
    smoke = json.loads((case/'smoke.json').read_bytes())
    check(smoke['raw'] == digest(case/'raw.sha256') and smoke['sha'] == digest(case/smoke['log']), 'Smoke evidence drift')
    check(re.fullmatch('[a-zA-Z0-9一-鿿-]+', suffix), suffix)
    stamp = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y%m%d-%H%M%S')
    label = f'暮铃镇-剑士单机版-{stamp}-{suffix}'
    stage = Path(tempfile.mkdtemp(prefix='pack-',dir=case))
    print(stage,flush=True)
    tree = stage/'stage'
    folder = tree/'Player'
    folder.mkdir(parents=True)
    original = {n:s for s,n in (line.split('  ',1) for line in (case/'raw.sha256').read_text(encoding='utf8').splitlines())}
    for name,sha in original.items():
        if 'DoNotShip' in name:
            continue
        src, dest = output(case)/name, folder/name
        check(not RELEASE.residual(name) and src.resolve() == src and src.is_relative_to(output(case)), name)
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,dest)
        check(digest(dest) == sha,name)
    handout(folder,label)
    # Reuse P20's read-only checks, keeping trial evidence in this build's private folder.
    files, errors = RELEASE.collect(folder)
    check(not errors,errors)
    shipped = {name:sha for name,sha in original.items() if 'DoNotShip' not in name}
    docs = {'开始游戏.txt','玩法说明.txt','已知限制.txt'}
    check(files.keys()-shipped.keys() == docs and all(files.get(name) == sha for name,sha in shipped.items()),
          'Package must contain exactly the original player plus three guides')
    raw = RELEASE.manifest(files)
    checklist = stage/'Player.sha256'
    checklist.write_bytes(raw)
    lock = dict(format='P20-Win64-Mono-1',build=label,source=digest(case/'inputs.sha256'),
                rules=digest(case/'Project/Assets/Data/Campaign.json'),save=f'{COMPANY}/{PRODUCT}/CampaignProfile',
                protocol='single-player',manifest_sha256=RELEASE.sha(raw))
    RELEASE.validate(lock)
    record = stage/'release.json'
    record.write_text(json.dumps(lock,ensure_ascii=False,indent=2),encoding='utf8')
    pin = digest(record)
    path = stage/(label+'.zip')
    side = stage/(label+'.sha256')
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name in sorted(files):
            z.write(folder/name,'Player/'+name)
    side.write_text(f'{digest(path)}  {path.name}\n',encoding='utf8',newline='\n')
    audits = {}
    for target in (path,tree):
        report = RELEASE.verify(target,record,pin)
        check(report['ok'], report['errors'])
        audits[target.name] = report
        print('P20 PASS',target.name,report['verified'],report['bytes'],flush=True)
    print('ZIP',path.stat().st_size, digest(path), 'lock',pin,flush=True)
    if publish:
        check(BUILDS.is_dir() and BUILDS.resolve() == BUILDS,BUILDS)
        out = BUILDS/label
        check(not any(f.exists() for f in (out, BUILDS/path.name, BUILDS/side.name)), out)
        # File renames are same-volume and non-replacing on Windows. Directory is extracted anew.
        with zipfile.ZipFile(path,'r') as z:
            out.mkdir()
            z.extractall(out)
        report = RELEASE.verify(out,record,pin)
        check(report['ok'],report['errors'])
        audits[out.name] = report
        for src in (path,side):
            src.rename(BUILDS/src.name)
        check((BUILDS/side.name).read_text(encoding='utf8') == f'{digest(BUILDS/path.name)}  {path.name}\n',
              'ZIP checksum mismatch')
        print('P20 extracted',report['verified'],out/'Player/Campaign.exe',flush=True)
    (stage/'verification.json').write_text(json.dumps(dict(raw=digest(case/'raw.sha256'),
        candidate=digest(case/'hub-candidate.sha256'),lock=pin,zip=digest((BUILDS if publish else stage)/path.name),
        audits=audits),ensure_ascii=False,indent=2),encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--suffix',default='五景')
    parser.add_argument('--publish-local',action='store_true',help='Place the verified ZIP and fresh extraction into Builds')
    args = parser.parse_args()
    pack(private_case(args.run),args.suffix,args.publish_local)
