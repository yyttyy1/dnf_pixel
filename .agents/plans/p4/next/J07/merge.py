"""Build a fresh, independent J07 candidate. Never apply patches to the live project."""
import argparse
import csv
import hashlib
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKS = HERE.parent
ROOT = HERE.parents[4]
TEMP = ROOT / '.agents/tmp/p4-j07'
SOURCE = ('Assets', 'Config', 'Packages', 'ProjectSettings', 'Tools')
RUNTIME = Path('Assets/Campaign/Runtime')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest(root, folders=SOURCE):
    records = {}
    for name in folders:
        directory = root / name
        require(directory.is_dir(), directory)
        for path in directory.rglob('*'):
            require(not path.is_symlink() and not path.is_junction(), f'Redirected input: {path}')
            if path.is_file():
                records[path.relative_to(root).as_posix()] = sha(path.read_bytes())
    return records


def store(records, path):
    data = ''.join(f'{records[name]}  {name}\n' for name in sorted(records)).encode()
    with path.open('xb') as stream:
        stream.write(data)
    print(f'{path.name}: {len(records)} files, {sha(data)}', flush=True)
    return sha(data)


def freeze(work):
    source = load(work/'source.sha256')
    with zipfile.ZipFile(work/'source.zip', 'x') as archive:
        for name, digest in source.items():
            data = (ROOT/name).read_bytes()
            require(sha(data) == digest, 'Source moved: '+name)
            archive.writestr(name, data)


def snapshot(work, frozen=False):
    project = work / 'Project'
    work.mkdir(parents=True, exist_ok=True)
    require(work == work.resolve(), 'Redirected work area')
    project.mkdir()
    if frozen:
        base = load(TEMP/'source.sha256')
        with zipfile.ZipFile(TEMP/'source.zip') as archive:
            for name, digest in base.items():
                target = project / name
                require(target.resolve().is_relative_to(project), name)
                target.parent.mkdir(parents=True, exist_ok=True)
                data = archive.read(name)
                require(sha(data) == digest, name)
                with target.open('xb') as stream:
                    stream.write(data)
        require(base == manifest(project), 'Incorrect restore')
        store(base, work/'source.sha256')
        return project
    base = manifest(ROOT)
    store(base, work/'source.sha256')
    for name in SOURCE:
        shutil.copytree(ROOT / name, project / name)
    require(base == manifest(project) == manifest(ROOT), 'Input changed during copy')
    return project


def run(cwd, *args):
    subprocess.run(args, cwd=cwd, check=True)


def patch(project, pack, exclude=None):
    # All paths in these diffs start with a/Assets and b/Assets. Use explicit
    # --directory from the repository root so nested git working dirs cannot skip files.
    args = ['git', 'apply', '--no-index', '--directory=' + project.relative_to(ROOT).as_posix()]
    if exclude:
        args.append('--exclude=**/' + exclude)
    run(ROOT, *args, '--check', PACKS/pack)
    run(ROOT, *args, PACKS/pack)


def copy_pack(project):
    for name in ('G02', 'G01', 'J03'):
        run(project, sys.executable, '-B', PACKS/name/'apply.py', project)
    for pack in ('J04/J04.patch', 'J05/short-tap.patch', 'J02/bell.patch', 'J02/tempo.patch'):
        patch(project, pack)
    patch(project, 'J01/integration.patch', 'CampaignHud.cs')
    shutil.copytree(PACKS/'J01/Runtime', project/RUNTIME/'Features/j01')
    shutil.copytree(PACKS/'J01/Resources/P4/j01', project/'Assets/Resources/P4/j01')


def edit(path, pairs):
    data = path.read_bytes()
    for old, new in pairs:
        require(data.count(old.encode()) == 1, f'{path}: absent or ambiguous anchor: {old}')
        data = data.replace(old.encode(), new.encode())
    path.write_bytes(data)


def merge_hud(project):
    adv = project/RUNTIME/'Adventure'
    edit(adv/'CampaignHud.cs', [
        ('if (!game.InRoom) canvas.Draw(world);',
         'if (game.Trail.Active) DrawTrailWorld();\n                else if (!game.InRoom) canvas.Draw(world);'),
        ('if (atlas != AtlasPage.Closed) { DrawAtlas(); return; }',
         'if (game.Trail.Active) { DrawTrailHud(); return; }\n                if (atlas != AtlasPage.Closed) { DrawAtlas(); return; }'),
        ('Panel(18,y,1244,84);', 'if (game.GateLead) DrawGateLead();\n                Panel(18,y,1244,84);'),
        ('Label(40,y+3,692,game.Objective,body,36);',
         'Label(40,y+3,692,game.GateLead ? "去山道入口   /   南门路牌" : game.Objective,body,36);'),
        ('Label(40,y+37,702,game.Message,small,44);', 'Label(40,y+37,702,GateAdvice(),small,44);'),
    ])
    edit(adv/'TownAtlas.cs', [
        ('if (next == atlas) return;',
         'if (next == atlas || (next != AtlasPage.Closed && !game.Walking)) return;'),
        ('if (atlas == AtlasPage.Closed) return false;',
         'if (atlas == AtlasPage.Closed) return false;\n            if (!game.Walking) { SetAtlas(AtlasPage.Closed); return false; }'),
    ])
    edit(adv/'Campaign.cs', [('原有技能与跳跃 · 额外技能槽待审', '仅可用普攻、追斩、破势、回风守和跳跃')])


def route_sites(project):
    adv = project/RUNTIME/'Adventure'
    # Reuse the current offer index (including ChapterGate checks), never make a second claim.
    edit(adv/'Campaign.cs', [
        ('var step = Routes.Single(r => r.Route == way && r.RewardId == next.RewardId);',
         '''var step = Routes.Single(r => r.Route == way && r.RewardId == next.RewardId);
            if ((way == "bridge" || way == "clock") && (step.Trigger == "claim:route_survey" ||
                step.Trigger == "claim:tower_briefing" || step.Trigger == "clear:C1-04")) MarkSiteOffer(way);'''),
        ('哨塔侧路直达守门人', '侧路勘察后挑战守门人'),
    ])
    edit(adv/'CampaignTown.cs', [
        ('    return P.world.landmarkChoice == row.outcomeValue ? "查看已修通地标与路线" : "查看本局已封锁的另一处修复选择";',
         '''{
                if (P.world.landmarkChoice != row.outcomeValue) return "查看本局已封锁的另一处修复选择";
                if (!siteOffers.Any(offer => offer.site == id)) return "查看已修通地标与路线";
                return id == "bridge" ? "哨塔侧路 · 查看出发选项" : "钟楼旧门 · 查看出发选项";
            }'''),
        ('case "bridge":\n                    foreach (var offer in siteOffers)',
         '''case "bridge":
                    if (P.world.landmarkChoice == row.outcomeValue)
                    {
                        Message = row.successText;
                        dialog.Add(("返回街上", Message, -1, 0));
                        foreach (var offer in siteOffers)
                            if (offer.site == id) AddSiteOption(offer.index);
                        break;
                    }
                    foreach (var offer in siteOffers)'''),
        ('                    if (P.world.landmarkChoice == row.outcomeValue) Message = row.successText;\n', ''),
    ])


def export(project):
    retained = {'prompt': '查看十二个装备槽、背包和预设',
                'description': '对比装备并切换三套预设。不同预设可以共用同一件装备。'}
    with (PACKS/'J06/copy.csv').open(encoding='utf8', newline='') as stream:
        for change in csv.DictReader(stream):
            path = project/'Config/Campaign'/(change['table']+'.csv')
            key = 'NodeId' if change['table'] == 'Hints' else 'id'
            with path.open(encoding='utf8', newline='') as source:
                values = [row[change['column']] for row in csv.DictReader(source) if row[key] == change['id']]
            if change['id'] == 'storage':
                require(values == [retained[change['column']]], change)
            else:
                require(values == [change['before']], change)
                edit(path, [(change['before'], change['after'])])
    for args in [(), ('--tables',)]:
        run(project, 'node', 'Tools/export-campaign.mjs', *args)
    for args in [(), ('--tables',)]:
        run(project, 'node', 'Tools/export-campaign.mjs', *args, '--verify')
    run(project, 'node', 'Tools/export-config.mjs', '--check')


def metas(project):
    guids = set()
    assets = project/'Assets'
    for path in sorted(assets.rglob('*')):
        if path.name.endswith('.meta'):
            continue
        meta = path.with_name(path.name + '.meta')
        if not meta.exists():
            name = path.relative_to(project).as_posix()
            guid = sha(('dnf_pixel:v0.71:J07:' + name).encode())[:32]
            text = f'fileFormatVersion: 2\nguid: {guid}\n'
            if path.is_dir():
                text += 'folderAsset: yes\n'
            elif name == 'Assets/Resources/P4/j01/markers.png':
                template = assets/'Resources/P4/monsters/field.png.meta'
                text = re.sub(r'(?m)^guid: [0-9a-f]{32}$', 'guid: '+guid, template.read_text(encoding='utf8'))
            else:
                require(path.suffix == '.cs', name)
            meta.write_bytes(text.encode())
            print('meta', name, flush=True)
        matches = re.findall(rb'(?m)^guid: ([0-9a-f]{32})\r?$', meta.read_bytes())
        require(len(matches) == 1 and matches[0] not in guids, f'Invalid or duplicate GUID in {meta}')
        guids.add(matches[0])
    print(f'Checked {len(guids)} asset GUIDs', flush=True)


def stage(work, frozen=False):
    project = snapshot(work, frozen)
    copy_pack(project)
    merge_hud(project)
    route_sites(project)
    export(project)
    metas(project)
    store(manifest(project), work/'candidate.sha256')


def load(path):
    return {name: digest for digest, name in (line.split('  ', 1) for line in path.read_text(encoding='utf8').splitlines())}


def record(work):
    project = work / 'Project'
    before = load(work/'candidate.sha256')
    after = manifest(project)
    for key in sorted(before.keys() | after.keys()):
        if before.get(key) != after.get(key):
            print('Changed by Unity:', key)
    store(after, work/'built-input.sha256')
    output = project/'Builds/Campaign'
    require((output/'Campaign.exe').is_file() and not (output/'CampaignProfile').exists(), output)
    log = (work/'build.log').read_text(encoding='utf8', errors='replace')
    require('M4 player ready:' in log, 'No success marker in build.log')
    store(manifest(output, ('.',)), work/'player.sha256')


def build(work, unity):
    project = work / 'Project'
    require(not (project/'Builds').exists() and not (work/'build.log').exists(), 'Refusing to overwrite build')
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE
    subprocess.run([unity, '-batchmode', '-nographics', '-quit', '-projectPath', project,
                    '-executeMethod', 'BuildCampaign.Build', '-logFile', work/'build.log'],
                   cwd=project, check=True, startupinfo=si, creationflags=subprocess.CREATE_NO_WINDOW)
    record(work)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', help='Fresh run name below .agents/tmp/p4-j07; omit for the initial Project')
    parser.add_argument('--build', action='store_true', help='Run the Windows player build after staging')
    parser.add_argument('--frozen', action='store_true', help='Reuse the original local J07 source.zip and source.sha256')
    parser.add_argument('--unity', type=Path, default=Path('D:/Unity/2022.3.62f3/Editor/Unity.exe'))
    options = parser.parse_args()
    work = TEMP
    if options.run is not None:
        require(re.fullmatch('[a-zA-Z0-9_-]{1,60}', options.run), 'Invalid run name')
        require(options.run.lower() != 'project', 'Reserved run name')
        work /= options.run
    stage(work, options.frozen)
    if options.build:
        build(work, options.unity)
