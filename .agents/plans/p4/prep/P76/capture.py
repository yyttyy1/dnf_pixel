"""Generate empty P76 forms or inspect a separately supplied J34 evidence set, offline."""
import argparse
import csv
import hashlib
import ipaddress
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from forms import layout, make_forms

HERE = Path(__file__).resolve().parent
PLANS = HERE.parents[2]
WORK = PLANS.parent / 'tmp' / 'p4-prep-p76'
M4 = 'm4/m4-human-acceptance/acceptance-matrix.csv'
J31 = 'p4/next/J31/evidence/matrix.csv'
PINS = {
    M4: 'bace6e50a83f8d0bae7f87ebf82ee5156d2e357bb656028db6c94f061ef756cb',
    J31: 'ec6b90f806563e0346934dcc1cbaffc6018b281f0cba1b8d5bc911bfbbda000a',
    'p4/prep/P20/release.py': '9126855ed92396c2181f3868bafc31f13a84c8fd29abe81a995e44c90638ee33',
    'p4/prep/P20/projects.py': '730dcca8c319fe67966d148d1fb6776905be4404c3cb8264628177a7defc5218',
    'v1/distribution-check/check.py': '15f5ceadf708f1be819c907b549e4f4ceed30b6a895a895f093814e7f643eba9',
}


def inputs():
    raw = {name: (PLANS / name).read_bytes() for name in PINS}
    for name, content in raw.items():
        if hashlib.sha256(content).hexdigest() != PINS[name]:
            raise ValueError('输入变更，须复核：' + name)
    return make_forms(raw[M4], raw[J31])


def source(project, pin):
    import projects
    table = projects.pinned(project.parent / 'candidate.sha256', pin)
    actual, _ = projects.inventory(project)
    if actual != table:
        raise ValueError('工程与候选清单不一致')
    return dict(mode='SOURCE_PREVIEW_ONLY', pin=pin, count=len(table),
                rules=table['Assets/Data/Campaign.json'])


def player(package, lock, pin):
    from release import verify
    result = verify(package, lock, pin)
    if not result['ok']:
        raise ValueError('P20 拒绝玩家包：' + str(result['errors'][:3]))
    meta = result['target']
    if re.search(r'synthetic|preview|fixture|development|回环|合成|预演', meta['build'], re.I):
        raise ValueError('开发/合成包不得用于正式取证')
    return dict(mode='PLAYER', pin=pin, count=result['verified'], **meta)


def descriptor(candidate, forms):
    return dict(format='P76-1', candidate=candidate, inputs=PINS,
                rows={k: len(v) for k, v in forms.items()})


def generate(folder, candidate, forms):
    if folder.resolve().parent != WORK or WORK.resolve() != WORK:
        raise ValueError('仅可在 P76 临时区新建直属目录')
    folder.mkdir(parents=True, exist_ok=False)
    (folder / '附件').mkdir()
    for group, cases in forms.items():
        fields, rows = layout(cases, candidate['pin'])
        with (folder / f'{group}.csv').open('x', encoding='utf-8-sig', newline='') as out:
            writer = csv.DictWriter(out, fields)
            writer.writeheader()
            writer.writerows(fixed for fixed, _ in rows)
    with (folder / 'candidate.json').open('x', encoding='utf8') as out:
        json.dump(descriptor(candidate, forms), out, ensure_ascii=False, indent=2)


def records(folder, candidate, forms):
    if json.loads((folder / 'candidate.json').read_bytes()) != descriptor(candidate, forms):
        raise ValueError('候选、版本或表结构不符')
    for group, cases in forms.items():
        fields, spec = layout(cases, candidate['pin'])
        with (folder / f'{group}.csv').open(encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f, strict=True)
            rows = list(reader)
            if reader.fieldnames != fields or len(rows) != len(spec):
                raise ValueError(f'{group} 缺项、增项或表头不符')
        for row, (fixed, required) in zip(rows, spec):
            if None in row or None in row.values() or any(row[k] != v for k, v in fixed.items()):
                raise ValueError(f'{group}/{fixed["Id"]} 行或候选不符')
            yield group, row, required


LAN = tuple(map(ipaddress.ip_network, ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', 'fc00::/7')))


def lan_pair(row, previous):
    if row['实测性质'] != '实体双机' or re.search(
            r'回环|环回|本机双|同机|单机|虚拟机|localhost|loopback|\b127\.|(?<![a-f0-9])::1\b',
            row['实测链路'], re.I):
        raise ValueError('仅收实体双机链路')
    ips = [ipaddress.ip_address(row['地址' + s]) for s in 'AB']
    if (ips[0] == ips[1] or ips[0].version != ips[1].version or
            any('%' in str(ip) or not any(ip in net for net in LAN) for ip in ips)):
        raise ValueError('需两个不同的局域网地址')
    devices = tuple(row['设备代号' + s].casefold() for s in 'AB')
    if (devices[0] == devices[1] or row['签名代号A'].casefold() == row['签名代号B'].casefold()
            or row['附件摘要A'] == row['附件摘要B']):
        raise ValueError('两端设备、操作者与附件必须独立')
    if row['实际房主设备'] != row['设备代号' + row['指定房主']]:
        raise ValueError('未按计划互换房主')
    if previous and previous != devices:
        raise ValueError('互换房主时不得更换设备或交换 A/B 标签')
    return devices


def attachment(folder, name, digest):
    from release import base
    if not re.fullmatch(r'[\w -]+\.[a-zA-Z0-9]+', name):
        raise ValueError('附件仅收文件名')
    path = folder / '附件' / name
    if (base.special(path.parent.lstat()) or base.special(path.lstat())
            or not path.is_file() or path.stat().st_size == 0):
        raise ValueError('附件空白或路径无效')
    with path.open('rb') as f:
        if base.digest(f) != digest:
            raise ValueError('附件摘要不符')


def times(row):
    elapsed = int(row['实际计时秒'])
    if elapsed == 0 or int(row.get('空转秒', '0') or 0) > elapsed:
        raise ValueError('实际计时缺失或空转超出实测时长')
    for key, parts in [('journey', ['主线秒', '可选秒', '回响秒']), ('switch', ['专注秒', '放松秒'])]:
        if row['Id'] == key and (sum(int(row[k]) for k in parts) != elapsed or
                                 row[parts[0]] == '0' or (key == 'switch' and row['放松秒'] == '0')):
            raise ValueError('分时与实际计时不符或缺体验')


def same_player(row, manifest):
    for side in ('AB' if row['指定房主'] else 'A'):
        if row['玩家清单' + side] != manifest:
            raise ValueError(f'{side} 端玩家清单跨版')


def observations(group, row, required, manifest):
    missing = [k for k in required if row[k].strip().lower() in
               ('', '-', 'pending', 'n/a', '待验', '未验', '待填', '未测')]
    if missing:
        raise ValueError('待填：' + '、'.join(missing))
    if any(row[k] != row[k].strip() for k in required):
        raise ValueError('请去掉必填栏首尾空格')
    if row['结果'] != '通过':
        raise ValueError('未通过，须在问题编号与备注中留复现和复验')
    if not row['指定房主'] and row['实测性质'] != '真人单机':
        raise ValueError('仅收真人单机')
    same_player(row, manifest)
    for k in required:
        if k.endswith(('秒', '数', '次')) and not re.fullmatch(r'0|[1-9][0-9]*', row[k]):
            raise ValueError(k + ' 须为非负整数')
    times(row)
    for key in ('阻断数', '坏档数', '重领数', '战役写入次数', '错奖数'):
        if key in required and row[key] != '0':
            raise ValueError(key + ' 非零')
    if group == 'J31-R':
        _, mode, _ = row['Id'].split('-')
        count = '3' if mode == 'returns' else '1'
        if (row['共享扣次'] != '1' or row['胜局数'] != count or row['返厅数'] != count or
                (mode == 'drop' and int(row['恢复次数']) < 3)):
            raise ValueError('共享扣次、胜局、返厅或恢复不符')


def check(folder, candidate, forms):
    if candidate['mode'] != 'PLAYER':
        raise ValueError('工程预演不可用于正式取证')
    pairs, rooms, encounters = {}, set(), set()
    errors = {}
    for group, row, required in records(folder, candidate, forms):
        key = row['Id']
        try:
            observations(group, row, required, candidate['manifest_sha256'])
            if row['指定房主']:
                pair = group, key.rsplit('-', 1)[0]
                pairs[pair] = lan_pair(row, pairs.get(pair))
                if group == 'J31-R':
                    room = row['房间号'].casefold()
                    if room in rooms:
                        raise ValueError('复用旧房间号')
                    rooms.add(room)
            if key.startswith('build_'):
                encounters.add(row['对照遭遇'])
                if len(encounters) > 1:
                    raise ValueError('三构筑须比较同一遭遇')
            for side in ('AB' if row['指定房主'] else 'A'):
                attachment(folder, row['附件' + side], row['附件摘要' + side])
        except (ValueError, OSError) as exc:
            errors[f'{group}/{key}'] = str(exc)
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('preview', 'new', 'check'))
    parser.add_argument('folder', type=Path, help='指定表单目录；生成仅限 P76 临时区直属新目录')
    parser.add_argument('--pin', required=True, help='独立记录的工程清单或 P20 release.json SHA-256')
    parser.add_argument('--project', type=Path, help='预演工程，父目录须有 candidate.sha256')
    parser.add_argument('--package', type=Path, help='含 Player/ 的根目录或 ZIP')
    parser.add_argument('--lock', type=Path, help='P20 release.json，同级须有 Player.sha256')
    args = parser.parse_args()
    preview = args.action == 'preview'
    if not re.fullmatch('[0-9a-f]{64}', args.pin):
        parser.error('pin 须为 64 位小写 SHA-256')
    if preview and (not args.project or args.lock or args.package):
        parser.error('preview 只接 --project 与 --pin')
    if not preview and (args.project or not args.package or not args.lock):
        parser.error('new/check 只接 --package、--lock 与 --pin')
    forms = inputs()
    sys.path.insert(0, str(HERE.parent / 'P20'))
    candidate = (source(args.project, args.pin) if preview else
                 player(args.package, args.lock, args.pin))
    if args.action == 'check':
        errors = check(args.folder, candidate, forms)
        if errors:
            print(json.dumps({'status': '待验', 'errors': errors}, ensure_ascii=False, indent=2))
            return 1
        print('资料结构齐备，待人工复核内容、实机、G12/J34/P22 及签名；未签出 J35。')
    else:
        generate(args.folder, candidate, forms)
        rows = descriptor(candidate, forms)['rows']
        print(f'{candidate["mode"]} {candidate["count"]} 项；仅生成待验空表 {rows}：{args.folder}')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, csv.Error) as e:
        sys.exit(f'停止：{e}')
