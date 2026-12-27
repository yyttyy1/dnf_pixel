"""Read only. Join the J/G plan, future gates and prep handoffs; never mark work done."""
import argparse
import csv
from graphlib import TopologicalSorter
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
JOURNEY = HERE.parent
PREP = JOURNEY.parent / 'prep' / 'future.md'
PARALLEL = PREP.with_name('parallel.md')
FIELDS = '节点,新增版本,附加前置,预制输入,交付接口,放行证据'.split(',')
# Each release has three parallel owners, a serial build and independent verification.
RELEASES = {
    'v1.2': ('Order', 'Book', 'Range'),
    'v1.3': ('Map', 'Crew', 'Pilot'),
    'v1.4': ('Town', 'Route', 'Mask'),
    'v1.5': ('Mirror', 'Pair', 'Trace'),
}
MODS = {
    'M-SKIN': ('v1.0.x', {'C1'}),
    'M-NPC': ('v1.3', {'M-SKIN', 'V13'}),
    'M-TOWN': ('v1.4', {'M-NPC', 'V14'}),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rows(path, header=None):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        data = csv.DictReader(handle)
        require(not header or header == data.fieldnames, f'{path.name}: 表头不匹配')
        for row in data:
            require(None not in row and all(v is not None and v == v.strip() for v in row.values()),
                    f'{path.name}:{data.line_num}: 列数或空白异常')
            yield row


def parts(text):
    result = text.split('|') if text else []
    require(all(result) and len(set(result)) == len(result), f'空项或重复项: {text}')
    return result


def index_by(records, field):
    out = {}
    for row in records:
        key = row[field]
        require(key and key not in out, f'{field} 缺失或重复: {key}')
        out[key] = row
    return out


def check_prep(nodes, text):
    # Only read the last column, never interpret ID examples in assignment prose as edges.
    expected = {}
    for line in text.splitlines():
        match = re.match(r'^\|\s*(P\d+)\s+`', line)
        if match:
            prep = match[1]
            require(prep not in expected, f'{prep}: 预制单重复')
            expected[prep] = set(re.findall(r'[JGC]\d+(?:-\d+)?|M-SKIN', line.rstrip(' |').rsplit('|', 1)[-1]))
    actual = {}
    for key, node in nodes.items():
        for prep in node['prep']:
            actual.setdefault(prep, set()).add(key)
    for prep in sorted(set(actual) | set(expected) | {f'P{i}' for i in range(13, 36)}):
        require(prep in actual and actual[prep] == expected.get(prep),
                f'{prep}: 接收方 {actual.get(prep)} 与预制单 {expected.get(prep)} 不符')


def add_parallel(nodes, text):
    # The new table names exactly one initial integration owner per package.
    owners = {}
    for line in text.splitlines():
        if not line.startswith('| P'):
            continue
        cells = [cell.strip() for cell in line.strip('|').split('|')]
        require(len(cells) == 3 and all(cells), f'预制分工缺列: {line}')
        prep, owner, _ = cells
        require(owner in nodes and prep not in owners, f'接收方未知或重复分工: {line}')
        owners[prep] = owner
    planned = {f'P{i}' for i in range(36, 110)}
    require(owners.keys() == planned, f'并行包编号缺失或越界: {planned ^ owners.keys()}')
    assigned = {prep for node in nodes.values() for prep in node['prep']}
    require(assigned.isdisjoint(planned), '两张预制单重复派工')
    for prep, owner in owners.items():
        nodes[owner]['prep'].append(prep)


def build(source, links, prep_text):
    tasks = index_by(source, 'ID')
    overlay = index_by(links, '节点')
    require('J26' in tasks, '缺双职基线 J26')
    base = {key for key, t in tasks.items() if t['版本'] in ('v0.9', 'v1.0', 'v2.0')}
    require(base <= overlay.keys(), f'原表缺少接收行: {sorted(base - overlay.keys())}')
    nodes = {}
    for key, row in overlay.items():
        original = tasks.get(key)
        require(row['交付接口'] and row['放行证据'], f'{key}: 缺交接或证据')
        if original:
            require(key in base and not row['新增版本'], f'{key}: 版本应沿用原表')
            version = original['版本']
            deps = parts(original['依赖'])
        else:
            version = row['新增版本']
            require(re.fullmatch(r'[A-Z][A-Za-z0-9-]*', key) and version in ('v1.0', 'v1.0.x', 'v1.1', *RELEASES, 'v2.0'),
                    f'{key}: 非法新增节点或版本')
            deps = []
        deps += parts(row['附加前置'])
        require(deps and len(deps) == len(set(deps)), f'{key}: 前置缺失或重复')
        require(set(deps) <= overlay.keys() | {'J26'}, f'{key}: 未知前置 {deps}')
        nodes[key] = dict(version=version, requires=deps, prep=parts(row['预制输入']), optional=key in MODS,
                          scope=original['独占写区'] if original else f'.agents/plans/p4/next/{key}/',
                          interface=row['交付接口'], evidence=row['放行证据'])
    check_prep(nodes, prep_text)
    add_parallel(nodes, PARALLEL.read_text(encoding='utf-8-sig'))
    check_releases(nodes)
    return order(nodes)


def check_releases(nodes):
    previous = 'V11'
    for version, packages in RELEASES.items():
        gate = version.upper().replace('.', '')
        join = gate + '-Join'
        branches = {f'{gate}-{name}' for name in packages}
        steps = {key: {previous} for key in branches}
        steps.update({join: branches, gate: {join}})
        actual = {key for key, task in nodes.items() if task['version'] == version and key not in MODS}
        require(actual == steps.keys(), f'{version}: 节点遗漏或错版 {actual ^ steps.keys()}')
        for key, parents in steps.items():
            require(set(nodes[key]['requires']) == parents, f'{key}: 应直接接收 {sorted(parents)}')
        previous = gate
    require({'V11', previous, 'J36', 'G13'} <= set(nodes['D1-Check']['requires']),
            f'D1-Check: 需保留 V11、J36、G13 并加入 {previous} 同版复验')
    for key in ('J36', 'G13'):
        require(nodes[key]['requires'] == ['J35'], f'{key}: 仍须从 J35 独立起步')
    for key, (version, parents) in MODS.items():
        require(nodes[key]['version'] == version and set(nodes[key]['requires']) == parents,
                f'{key}: 可选分支应在 {version} 接收 {sorted(parents)}')
        inputs = {'M-SKIN': {'P33', 'P34', 'P35'}, 'M-NPC': {'P51', 'P65'},
                  'M-TOWN': {'P52', 'P66', 'P91'}}[key]
        require(set(nodes[key]['prep']) == inputs, f'{key}: Mod 预制来源不符')
    for key, task in nodes.items():
        if key not in MODS:
            require(MODS.keys().isdisjoint(task['requires']), f'{key}: 主线不可依赖可选 Mod')


def order(nodes):
    graph = {key: item['requires'] for key, item in nodes.items()}
    ancestors = {'J26': set()}
    ordered = {}
    for key in TopologicalSorter(graph).static_order():
        if key == 'J26':
            continue
        ancestors[key] = set(graph[key]).union(*(ancestors[p] for p in graph[key]))
        ordered[key] = nodes[key]
    for key, parents in {
        'J35': 'J08 J18 J34 G12 J24-R J31-R', 'J24-R': 'J34', 'J31-R': 'J24-R',
        'C1': 'C1-S C1-N C1-U', 'C3': 'C3-1 C3-2 C3-3 C3-4', 'V11': 'C2 C3',
        'D1-Check': 'J36 G13 V11', 'J37': 'D1-Check',
    }.items():
        require(set(parents.split()) <= ancestors[key], f'{key}: 缺强制门槛 {parents}')
    gates = {'v0.9': 'J26', 'v1.0': 'J33', 'v1.0.x': 'J35', 'v1.1': 'C1', 'v2.0': 'J35'}
    for key, item in ordered.items():
        gate = gates.get(item['version'])
        if gate:
            require(gate in ancestors[key], f'{key}: 绕过 {gate}')
    missing = set(nodes) - ancestors['J37'] - {'J37'} - MODS.keys()
    require(not missing, f'无下游合流: {sorted(missing)}')
    return ordered


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    lookup = cli.add_mutually_exclusive_group()
    lookup.add_argument('--node', help='只看某一节点，如 C3 或 J37')
    lookup.add_argument('--version', help='展开某一版本的全部工作包，如 v1.3')
    cli.add_argument('--json', action='store_true', help='按依赖顺序输出展开的 JSON')
    args = cli.parse_args()
    source = (row for name in ('next.csv', 'next-growth.csv') for row in rows(JOURNEY / name))
    nodes = build(source, rows(HERE / 'links.csv', FIELDS), PREP.read_text(encoding='utf-8-sig'))
    if args.node:
        require(args.node in nodes, f'未知节点: {args.node}')
        nodes = {args.node: nodes[args.node]}
    if args.version:
        nodes = {key: node for key, node in nodes.items() if node['version'] == args.version}
        require(nodes, f'未知版本: {args.version}')
    if args.json or args.node or args.version:
        print(json.dumps(nodes, ensure_ascii=False, indent=2))
    else:
        prep = set().union(*(node['prep'] for node in nodes.values()))
        print(f'{len(nodes)} nodes ({len(nodes)-len(MODS)} main + {len(MODS)} optional Mods), '
              f'{len(prep)} prep packages. Plan only; no acceptance inferred.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, csv.Error) as error:
        raise SystemExit(f'ERROR: {error}') from None
