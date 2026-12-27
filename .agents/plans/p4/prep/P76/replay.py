"""Single-machine checks only. Never fill, sign, or launch a human test."""
import json
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
import capture as c

J30 = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
P74 = '4bc4904a07df0f29fe99d92048d0040ada0b80965ccbf9e54763e15301bf1048'
ZERO = '0' * 64


def require(value, description):
    if not value:
        raise AssertionError(description)


def rejected(call, message='', kind=ValueError):
    try:
        call()
    except kind as e:
        require(message in str(e), f'Expected {message}, got {e}')
        return
    raise AssertionError('Expected rejection: ' + message)


def validate_blanks(folder, candidate, forms):
    rows = list(c.records(folder, candidate, forms))
    require(len(rows) == 68, 'Expected 6/28/4/30 rows')
    for group, row, mandatory in rows:
        fixed = ('Id', 'Area', 'Action', 'Expected', '指定房主', '候选锁', '本行必填')
        require(all(not x for k, x in row.items() if k not in fixed), 'Nonblank evidence')
        rejected(lambda: c.observations(group, row, mandatory, ZERO), '待填')
    rejected(lambda: c.check(folder, candidate, forms), '预演')
    print(f'{candidate["count"]} source files verified, 68 blank rows, 68 pending, preview refused')


def damaged_tables(folder, candidate, forms):
    def read():
        return list(c.records(folder, candidate, forms))

    path = folder / 'J18.csv'
    raw = path.read_bytes()
    lines = raw.splitlines(keepends=True)
    changed = [
        (b''.join(lines[:-1]), '缺项'),
        (b''.join(lines[:-1] + lines[1:2]), '行或候选'),
        (raw.replace(candidate['pin'].encode(), ZERO.encode(), 1), '行或候选'),
        (raw.replace('实际计时秒'.encode(), b'other', 1), '表头'),
    ]
    for edit, code in changed:
        try:
            path.write_bytes(edit)
            rejected(read, code)
        finally:
            path.write_bytes(raw)
        require(len(read()) == 68, 'Restore failed')
    print('Missing row, duplicate, cross-pin and missing column refused; four restores verified')


def offline_vectors():
    c.times(dict(Id='switch', 实际计时秒='17', 专注秒='10', 放松秒='7'))
    c.times(dict(Id='journey', 实际计时秒='61', 主线秒='61', 可选秒='0', 回响秒='0'))
    rejected(lambda: c.times(dict(Id='switch', 实际计时秒='60', 专注秒='10', 放松秒='7')), '分时')
    rejected(lambda: c.times(dict(Id='plain-default', 实际计时秒='9', 空转秒='10')), '空转')
    rejected(lambda: c.same_player(dict(指定房主='', 玩家清单A=ZERO), J30), 'A 端')
    rejected(lambda: c.same_player(dict(指定房主='A', 玩家清单A=J30, 玩家清单B=P74), J30), 'B 端')
    # Partial topology vectors only; no gameplay, signature, outcome or evidence files.
    pair = dict(实测性质='实体双机', 实测链路='fixture', 地址A='192.168.2.3', 地址B='192.168.2.4',
                设备代号A='x', 设备代号B='y', 签名代号A='x1', 签名代号B='y1', 附件摘要A='a', 附件摘要B='b',
                实际房主设备='x', 指定房主='A')
    prior = c.lan_pair(pair, None)
    reverse = dict(pair, 指定房主='B', 实际房主设备='y')
    require(c.lan_pair(reverse, prior) == prior, 'Physical-device ID order')
    variants = [dict(地址B=v) for v in ('127.0.0.1', '127.9.10.11', 'localhost', '::1',
                                      '::ffff:127.0.0.1', '192.168.2.3', '0.0.0.0')]
    variants += [dict(设备代号B='X'), dict(实测链路='本机双端'), dict(实测性质='自动'),
                 dict(实际房主设备='x'), dict(设备代号A='z'), dict(附件摘要B='a')]
    for change in variants:
        rejected(lambda: c.lan_pair({**reverse, **change}, prior))
    print(f'Timing vectors 4, observed version rejects 2, offline address/identity rejects {len(variants)}')


def preflight_fixture(run):
    import release as r
    root = run / 'no-executable'
    files = r.base.startup('Campaign.exe', 'mono') | set(r.REQUIRED + r.CURRENT)
    for name in files:
        dest = root / 'Player' / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(b'static placeholder, no executable')
    meta = dict(build='synthetic-P76', source=J30, rules=ZERO, save='fixture', protocol='fixture')
    audit = r.freeze(root, None, meta)
    require(audit['ok'], audit.get('errors'))
    lock = run / 'release.json'
    pin = audit['pin']
    lock.write_bytes((json.dumps(audit['target'], sort_keys=True, indent=2) + '\n').encode())
    manifest = run / 'Player.sha256'
    raw = r.manifest(r.collect(root / 'Player')[0])
    manifest.write_bytes(raw)
    rejected(lambda: c.player(root, lock, ZERO), 'LOCK_HASH')
    manifest.write_bytes(raw + b'\n')
    rejected(lambda: c.player(root, lock, pin), 'MANIFEST_HASH')
    manifest.write_bytes(raw)
    exe = root / 'Player/Campaign.exe'
    before = exe.read_bytes()
    exe.write_bytes(b'changed')
    rejected(lambda: c.player(root, lock, pin), 'P20')
    exe.write_bytes(before)
    rejected(lambda: c.player(root, lock, pin), '合成包')
    print('P20: wrong lock, wrong manifest, changed bytes and synthetic package refused')


def main():
    forms = c.inputs()
    sys.path.insert(0, str(c.HERE.parent / 'P20'))
    if c.WORK.resolve() != c.WORK:
        raise ValueError('P76 scratch redirected')
    c.WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='auto-', dir=c.WORK))
    print('Single-machine scratch:', run)
    source = c.WORK.parent / 'p4-j30/Project'
    rejected(lambda: c.source(source, ZERO), 'manifest')
    from30 = c.source(source, J30)
    from74 = c.source(c.WORK.parent / 'p4-prep-p74/export/prepared/Project', P74)
    for tag, candidate in [('J30', from30), ('P74', from74)]:
        folder = run.with_name(run.name + '-' + tag)
        c.generate(folder, candidate, forms)
        rejected(lambda: c.generate(folder, candidate, forms), kind=FileExistsError)
        validate_blanks(folder, candidate, forms)
    rejected(lambda: list(c.records(folder, from30, forms)), '候选')
    damaged_tables(folder, from74, forms)
    offline_vectors()
    preflight_fixture(run)
    print('Offline checks complete; no human or dual-machine result recorded.')


if __name__ == '__main__':
    main()
