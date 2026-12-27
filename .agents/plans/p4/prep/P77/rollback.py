"""Exercise P20 with inert files and P37's own migration trees. Never run an old executable."""
import json
import shutil
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from rehearse import need, release as p, sha


def reject(code, action):
    try:
        action()
    except ValueError as exc:
        if str(exc) == code:
            return code
        raise
    raise AssertionError('accepted ' + code)


def synthetic(folder, version):
    # P20 audit mode only. Produce local synthetic lock bytes without routing P20 writes elsewhere.
    tag = 'fixture-' + str(version)
    names = p.base.startup('Campaign.exe', 'mono') | set(p.REQUIRED + p.CURRENT)
    data = {k: b'inert test data' for k in names}
    data.update({'版本.txt': tag.encode(), tag+'.txt': b'synthetic'})
    stage = folder / tag
    index = p.manifest({k:p.sha(v) for k,v in data.items()})
    archive = folder / (tag+'.zip')
    with ZipFile(archive, 'x') as z:
        for name, raw in sorted(data.items()):
            path = stage/'Player'/name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(raw)
            z.writestr(ZipInfo('Player/'+name, (2026,12,26,0,0,0)), raw, compress_type=ZIP_DEFLATED)
    archive.with_suffix('.sha256').write_bytes(p.manifest({archive.name:sha(archive)}))
    meta = dict(build=tag, save=str(version), protocol='fixture', rules=p.sha(b'fixture'), source=p.sha(tag.encode()))
    audit = p.freeze(stage, None, meta, p.sha(index))
    need(audit['ok'], audit)
    lock = folder / ('locks-'+tag) / 'release.json'
    lock.parent.mkdir()
    lock.write_bytes((json.dumps(audit['target'], ensure_ascii=False, sort_keys=True, indent=2)+'\n').encode())
    (lock.parent/'Player.sha256').write_bytes(index)
    args = (lock, audit['pin'])
    need(p.verify(stage,*args)['ok'] and p.verify(archive,*args)['ok'], 'synthetic P20 check failed')
    return archive, args


def tree(root):
    need(root.resolve(strict=True) == root and root.is_dir(), 'unsafe tree')
    files = {}
    for f in root.rglob('*'):
        need(f.resolve(strict=True) == f and not p.base.special(f.lstat()), 'special file')
        if f.is_file():
            files[f.relative_to(root).as_posix()] = sha(f)
    return files


def snapshot(folder, version):
    row = json.loads((folder/'save.json').read_bytes())
    need(row['version'] == version and row['format'] == 'dnf_pixel_save', 'WRONG_SAVE')
    need(row['checksum'] == p.sha(row['payload'].encode()), 'invalid payload')
    return tree(folder)


def isolate(old, current, dest):
    # Only the authenticated pre-migration directory may become the rehearsal's old program input.
    prior = snapshot(old, 5)
    live = snapshot(current, 6)
    need(set(prior) == {'save.json'} and set(live) == {'save.json','save.json.bak','save.json.v5.original'}
         and prior['save.json'] == live['save.json.v5.original'], 'WRONG_BACKUP')
    need(not dest.exists() and all(not dest.is_relative_to(path) for path in (current, old)), 'UNSAFE_DEST')
    shutil.copytree(current, dest/'preserve-v6')
    need(tree(dest/'preserve-v6') == live, 'preserved copy incomplete')
    shutil.copytree(old, dest/'isolated-v5')
    need(tree(dest/'isolated-v5') == prior == tree(old) and tree(current) == live, 'rollback damaged saves')


def verify(run):
    folder = run/'P20'
    folder.mkdir()
    archive, old = synthetic(folder, 5)
    current, new = synthetic(folder, 6)
    result = p.verify(archive, *old, *new)
    need(result['ok'], result)
    delta = result['rollback_preview']
    need(delta['from_build']=='fixture-6' and delta['restore_build']=='fixture-5' and
         delta['restore']==['fixture-5.txt'] and delta['new_only']==['fixture-6.txt'] and
         delta['replace']==['版本.txt'] and delta['changed']['save']==['6','5'] and not delta['applied'], delta)
    wrong = p.verify(current, *old)
    need(not wrong['ok'] and any(e['code']=='FILE_HASH' for e in wrong['errors']), 'wrong ZIP accepted')
    denied = ['FILE_HASH', reject('LOCK_HASH', lambda: p.verify(archive, old[0], new[1])),
              reject('SAME_BUILD', lambda: p.verify(archive,*old,*old))]
    work = run/'p4-prep-p37/j26-controls/work'
    fixtures = sorted(work.glob('swordsman-*/C?-upgrade'))
    need(len(fixtures)==12, 'missing migration tests')
    for f in fixtures:
        before = f/'安装/CampaignProfile'
        live = f/'用户/CampaignProfile'
        backup, = (f/'用户').glob('CampaignProfile.backup-*')
        need(tree(before)==tree(backup), 'install and migration backup differ')
        isolate(backup, live, folder/f.parent.name/f.name)
    denied += [reject('WRONG_SAVE', lambda: isolate(live, live, folder/'denied')),
               reject('UNSAFE_DEST', lambda: isolate(backup, live, live)),
               reject('WRONG_BACKUP', lambda: isolate(fixtures[0]/'安装/CampaignProfile',live,folder/'denied'))]
    return dict(synthetic=True, previous=old[1], current=new[1], preview=delta,
                isolated=len(fixtures), denied=denied)
