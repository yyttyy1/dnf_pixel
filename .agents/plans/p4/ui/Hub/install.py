"""Assemble the complete J34 sword UI and town styles in a fresh private directory."""
import argparse
import os
from pathlib import Path
import re
import runpy
import types
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
UI, P4 = HERE.parent, HERE.parents[1]
sys.path[:0] = [str(HERE), str(P4/'prep/P31')]
from wire import wire
from isolated import TMP, ROOTS, compile_offline, command, digest, json_bytes, local, manifest, need, plain, sha, tree

WORK = TMP/'p4-ui-hub'
BASE = TMP/'p4-j34'
PIN = 'a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78'
ENTRY = P4/'solo/WinSword/Entry'
RT = Path('Assets/Campaign/Runtime')
MARKET = RT/'Features/Market'
CORE = ('Route','Journal','Result','Items','Character')
BUSINESS = ('Economy','Ledger','Mail','Auction')
MARKET_UI = ('Shop','Salvage','AuctionView','Trade')
ALL = CORE + BUSINESS + MARKET_UI
STYLES = ('Spring','Harbor','Snow','Lantern')
TOWN_FILES = ['TownSwitch/install.py','TownSwitch/guide.txt','TownSwitch/Runtime/TownStyle.cs',
              'TownSwitch/Runtime/TownStyleHud.cs'] + ['Town'+style+'/town_base.png' for style in STYLES]
PAGES = {'Character':'Character','Items':'Items','Shop':'Shop','Salvage':'Salvage',
         'AuctionView':'Auction','Mail':'Mail','Trade':'Trade'}


def missing():
    required = TOWN_FILES + [name+'/'+name+'.patch' for name in ('Route','Journal','Result','Ledger')]
    for name in ALL + ('Hub',):
        if not list((UI/name/'Runtime').glob('*.cs')):
            required.append(name+'/Runtime/*.cs')
    absent = [path for path in required if not (UI/path).is_file() or (UI/path).stat().st_size == 0]
    for name,page in PAGES.items():
        code = '\n'.join(f.read_text('utf-8-sig') for f in (UI/name/'Runtime').glob('*.cs'))
        for method in ('Draw'+page,'Close'+page,page+'Keys'):
            if not re.search(r'\bvoid\s+'+method+r'\s*\(',code):
                absent.append(name+': '+method)
    return absent


def compile_groups(run, project):
    # The localized Unity compiler may otherwise emit GBK warnings to a UTF-8 capture pipe.
    def utf8(folder, *args):
        return command(folder,*args,'-utf8output')
    compile_ui = types.FunctionType(compile_offline.__code__,dict(compile_offline.__globals__,command=utf8))
    return compile_ui(run,project)


def packages(names):
    chosen = set(names)
    need(chosen <= set(ALL), f'Unknown packages: {chosen-set(ALL)}')
    if 'Character' in chosen:
        chosen.add('Items')
    if chosen.intersection(BUSINESS + MARKET_UI):
        chosen.update(BUSINESS)
    return [n for n in ALL if n in chosen] + ['Hub']


def snapshot(project, dest, index):
    for name, expected in index.items():
        target = dest/name
        target.parent.mkdir(exist_ok=True, parents=True)
        data = plain(project/name).read_bytes()
        need(sha(data) == expected, 'Drift: '+name)
        with target.open('xb') as handle:
            handle.write(data)


def patch(project, path):
    data = path.read_bytes()
    targets = re.findall(r'^(?:--- a/|\+\+\+ b/)(.*)$',data.decode('utf8'),re.M)
    need(targets and targets[::2] == targets[1::2], 'Expected existing file delta: '+path.name)
    for name in targets[::2]:
        file = (project/name).resolve(strict=True)
        need(file.is_relative_to(project/RT) and file.suffix == '.cs' and file.stat().st_nlink == 1, name)
    for check in (['--check'], []):
        subprocess.run(['git','apply','--no-index','--whitespace=error',*check,'-'], input=data, cwd=project,
                       env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(project.parent)),check=True)


def add_meta(project, path):
    rel = path.relative_to(project).as_posix()
    guid = sha(('DnfPixel/UI/'+rel).encode())[:32]
    with Path(str(path)+'.meta').open('xb') as handle:
        handle.write(f'fileFormatVersion: 2\nguid: {guid}\n'.encode())
        if path.is_dir():
            handle.write(b'folderAsset: yes\n')


def inputs(enabled, complete):
    files = [HERE/'install.py',HERE/'wire.py',ENTRY/'entry.py',ENTRY/'Entry.patch']
    if complete:
        files.extend(UI/path for path in TOWN_FILES)
    for name in enabled:
        if name in ('Route','Journal','Result','Ledger'):
            files.append(UI/name/(name+'.patch'))
        cs = sorted((UI/name/'Runtime').glob('*.cs'))
        need(cs or name in ('Route','Journal'), 'Missing Runtime: '+name)
        files.extend(f for f in cs if f.name != 'BagMarketLinks.cs' or 'Ledger' in enabled)
    return {f.relative_to(P4).as_posix(): digest(plain(f)) for f in files}


def install(project, enabled, files):
    folder = project/MARKET
    folder.mkdir()
    add_meta(project, folder)
    for key in files:
        f = P4/key
        if not f.is_relative_to(UI) or f.is_relative_to(UI/'TownSwitch'):
            continue
        if f.suffix == '.patch':
            patch(project, f)
        elif f.suffix == '.cs':
            dest = folder/f.name
            data = f.read_bytes()
            if f.name == 'TownHub.cs':
                defines = ''.join('#define HUB_'+n.upper()+'\n' for n in enabled if n != 'Hub')
                data = defines.encode() + data
            with dest.open('xb') as output:
                output.write(data)
            add_meta(project, dest)
    wire(project/RT, enabled)


def undo(run, current):
    """Create a clean Entry copy beside the candidate. Never overwrite an edited file."""
    original = {k:v for v,k in (line.split('  ',1) for line in (run/'entry.sha256').read_text('utf8').splitlines())}
    need(sha(manifest(original)) == digest(run/'entry.sha256'), 'Invalid entry index')
    dest = Path(tempfile.mkdtemp(prefix='undo-',dir=run))
    snapshot(run/'Project', dest/'Project', {k:v for k,v in original.items() if current.get(k)==v})
    snapshot(run/'before', dest/'Project', {k:v for k,v in original.items() if current.get(k)!=v})
    need(tree(dest/'Project') == original, 'Entry rollback failure')
    (dest/'candidate.sha256').write_bytes(manifest(original))
    return dest


def guide(enabled):
    lines = ['在暮铃镇街上点「冒险册」查看各页；点「任务」或按 J 打开冒险手记。',
             '快捷键仅在自由行走时生效。已改作其他用途的键以个人设置为准，请用鼠标打开对应页。']
    for name,text in [('Character','P 打开角色面板，选中装备后可查看背包内的原件。'),
                      ('Items','I 打开背包。上下选择物品，左右翻阅详情，交互键切换装备和材料。'),
                      ('Shop','B 打开商店，也可在居民页找桂婆婆。'),('Salvage','V 打开分解机。'),
                      ('Trade','T 打开玩家交易，摆放、修改或撤回自己的报价。单机不能交割，离页清空报价。'),
                      ('AuctionView','O 打开拍卖行，查看本轮供货和自己的寄售。'),
                      ('Mail','L 打开邮箱。冒险册按钮上的数字为待领取邮件数。')]:
        if name in enabled:
            lines.append(text)
    if 'Ledger' in enabled:
        lines.append('待确认交易按暂停键（默认 Esc）取消；再按返回街上。')
    return '\r\n'.join(lines)+'\r\n'


def build(enabled, complete):
    files = inputs(enabled,complete)
    WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='sword-' if complete else 'preview-',dir=local(WORK)))
    project = run/'Project'
    print('Hub:',run,enabled,flush=True)
    src = local(BASE/'Project')
    original = tree(src, ROOTS)
    need(sha(manifest(original)) == PIN == digest(BASE/'candidate.sha256'), 'J34 drift')
    snapshot(src, project, original)
    patched = runpy.run_path(str(ENTRY/'entry.py'))['apply'](project)
    entry_data = {key:(project/key).read_bytes() for key in patched}
    entry = tree(project)
    (run/'entry.sha256').write_bytes(manifest(entry))
    install(project, enabled, files)
    if complete:
        runpy.run_path(str(UI/'TownSwitch/install.py'))['apply'](project)
    current = tree(project)
    need(set(entry) <= set(current), 'Missing source')
    guids = set()
    for key in current:
        if key.endswith('.meta'):
            guid = re.search(r'^guid: ([a-f0-9]{32})$',(project/key).read_text('utf-8-sig'),re.M)
            need(guid and guid[1] not in guids, 'GUID collision: '+key)
            guids.add(guid[1])
    for key,v in entry.items():
        if current[key] != v:
            if key in entry_data:
                target = run/'before'/key
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(entry_data[key])
            else:
                snapshot(src,run/'before',{key:v})
    report = dict(source=PIN,entry=sha(manifest(entry)),packages=enabled,player='NOT_RUN',
                  complete=complete,missing=missing(),styles=list(STYLES) if complete else [])
    report['offline'] = compile_groups(run,project)
    report['rollback'] = undo(run,current).name
    need(tree(project)==current and inputs(enabled,complete)==files,'UI inputs changed during composition')
    (run/'inputs.sha256').write_bytes(manifest(files))
    (run/'delta.sha256').write_bytes(manifest({k:v for k,v in current.items() if original.get(k)!=v}))
    if complete:
        need(not report['missing'],'Incomplete UI')
        (run/'candidate.sha256').write_bytes(manifest(current))
    report.update(candidate=sha(manifest(current)),files=len(current),guids=len(guids))
    (run/'report.json').write_bytes(json_bytes(report))
    text = guide(enabled)
    if complete:
        text += '\r\n'+(UI/'TownSwitch/guide.txt').read_text('utf-8-sig').replace('\n','\r\n')
    (run/'guide.txt').write_bytes(text.encode())
    print('PASS',report,flush=True)
    return run


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--preview',nargs='+',choices=ALL,help='Offline development only. Cannot emit a candidate.')
    options.add_argument('--full',action='store_true',help='Require all pages and styles (default)')
    options.add_argument('--check',action='store_true',help='List every missing input before starting')
    options.add_argument('--undo',type=Path,help='Reconstruct the precise pre-UI source under the run')
    args = parser.parse_args()
    if args.undo:
        run = local(args.undo)
        need(run.parent==WORK,'Expected Hub run')
        current = tree(run/'Project')
        need(manifest(current)==(run/'candidate.sha256').read_bytes(),'Modified candidate')
        print('Restored Entry to',undo(run,current))
    elif args.preview:
        build(packages(args.preview),False)
    else:
        absent = missing()
        print('MISSING:' if absent else 'All required sources present',*absent,sep='\n')
        if absent:
            sys.exit(1)
        if not args.check:
            build(packages(ALL),True)
