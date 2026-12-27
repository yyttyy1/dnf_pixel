"""P76: immutable instructions and blank evidence columns. Never copy test results."""
import csv
import io
from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True)
class Case:
    key: str
    area: str
    action: str
    expected: str
    extra: tuple = ()
    host: str = ''


def human_cases(raw):
    # In the archived matrix each data row has one more empty cell than the header.
    # Use only the four instructional fields. No Result/Evidence is inherited.
    table = csv.reader(io.StringIO(raw.decode('utf-8-sig')))
    if next(table) != 'Id,Area,Action,Expected,Result,Evidence,IssueId,Notes'.split(','):
        raise ValueError('M4 header changed')
    cases = []
    for row in table:
        if not row:
            continue
        if len(row) < 8 or row[4] != 'PENDING' or any(row[5:]):
            raise ValueError('Not a blank M4 matrix')
        cases.append(Case(*row[:4], {
            'M4-02': ('九站记录',), 'M4-17': ('音频设备', '实听观察'),
            'M4-18': ('静音观察',), 'M4-15': ('试用超时还原',),
        }.get(row[0], ())))
    if [c.key for c in cases] != [f'M4-{n:02}' for n in range(1, 21)]:
        raise ValueError('M4 cases changed')
    return cases


def raid_cases(raw):
    # Explicit allow-list: case/team/mode/host only; no simulated RTT, ID or award.
    cases = []
    scripts = {
        'normal': '正常直连', 'rtt120': '约 120 ms 往返，记录实测与施加方式',
        'jitter': '有抖动，记录实测范围与施加方式',
        'drop': '二阶段、出票未写、已写未确认分别短断并恢复',
        'returns': '连续三次南阵→候钟埠→北门开战→回厅',
    }
    for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
        team, mode, side = row['team'], row['mode'], row['host']
        key = f'{team}-{mode}-{side}'
        if row['case'] != key or side not in ('0', '1') or mode not in scripts:
            raise ValueError('Unknown J31 script')
        cases.append(Case(key, team, scripts[mode] + '；战败→双方重试→胜利→回厅',
                          '六阶段输入归席；换图一致；共享只扣一次，败局无票，胜局每席一次，重放零错奖',
                          ('房间号', '阶段输入', '换图复核', '凭据对账', '共享扣次', '错奖数',
                           '胜局数', '返厅数', '恢复次数'), 'AB'[int(side)]))
    expected = {f'{t}-{m}-{s}' for t, m, s in product(('SS', 'SM', 'MM'), scripts, '01')}
    if len(cases) != 30 or {c.key for c in cases} != expected:
        raise ValueError('J31 requires 3 teams × 5 scripts × 2 hosts')
    return cases


def make_forms(m4, j31):
    first = [Case(f'{route}-{keys}', f'{name}线 · {layout}',
                  '新档无讲解；首战前绕路撤回再接战，主动反制；失败回访，普通胜利后补救，重启再出门',
                  '可复述读招和回镇变化，灯景与路线保持；记录首领空转和原因',
                  ('键位', '绕路撤回再接战', '首领读招', '主动反制', '空转秒', '空转观察',
                   '失败回访', '普通胜利后补救', '重启灯景与再出门'))
             for route, name in [('plain', '普通'), ('bridge', '桥'), ('clock', '钟')]
             for keys, layout in [('default', '默认键'), ('custom', '改键')]]
    full = human_cases(m4)
    for key, name in [('a', '追斩'), ('b', '守势'), ('c', '循环')]:
        full.append(Case(f'build_{key}', name, '同一遭遇比较三构筑，主动应对首领',
                         '玩家能解释招式、实战差异、反制窗口与空转原因',
                         ('对照遭遇', '首领读招', '主动反制', '空转秒', '空转观察', '实战差异')))
    full.extend([
        Case('journey', '无档全程', '从空档到四章与单人结局；按实际游玩分别计时',
             '记录主线、可选、回响耗时和回镇变化；未游玩项目如实记 0',
             ('主线秒', '可选秒', '回响秒', '回镇变化')),
        Case('switch', '节奏', '体验专注与放松，来回切换并分别计时',
             '记录两方向的真实体验和中断原因；30+30 仅为目标，不作为时长门槛',
             ('专注秒', '放松秒', '专注转放松', '放松转专注')),
        Case('clean', '干净设备', '中文路径、只读安装，启动存读，另测缺件副本',
             '读写玩家目录成功；缺件有可理解反馈，原档无损'),
        Case('screen', '显示', '窗口/全屏、多屏切换、低帧率下键鼠与预警',
             '记录屏幕、帧率与实际可读性；回退后可操作', ('屏幕与帧率',)),
        Case('settings', '设置', '冲突改键；取消、试用超时和写失败后重启',
             '无串键，取消和写失败不污染原设置，显示可恢复'),
    ])
    practice = [Case(f'{mode}-{host}', '双钟练习', f'{link}；双向救援、破盾、胜负与再战、退厅、断开再重组',
                     '两端结果一致；双方独立档案材料、掉落、权益不变',
                     ('救援与破盾', '退厅与重组', '双方档案前后', '战役写入次数'), host)
                for mode, link in [('normal', '正常直连'), ('jitter', '延迟抖动')] for host in 'AB']
    return {'J08': first, 'J18': full, 'J24-R': practice, 'J31-R': raid_cases(j31)}


COMMON = ('实测性质', '签名代号A', '设备代号A', '玩家清单A', '设备环境', '角色与构筑',
          '实际计时秒', '实际观察', '附件A', '附件摘要A', '阻断数', '坏档数', '重领数', '结果')
PAIR = ('签名代号B', '设备代号B', '玩家清单B', '附件B', '附件摘要B', '地址A', '地址B',
        '实际房主设备', '实测链路', '两端结算')
OPTIONAL = ('问题编号', '备注')


def blank(case, pin):
    required = COMMON + (PAIR if case.host else ()) + case.extra
    return {'Id': case.key, 'Area': case.area, 'Action': case.action, 'Expected': case.expected,
            '指定房主': case.host, '候选锁': pin, '本行必填': '、'.join(required)}, required


def layout(cases, pin):
    rows = [blank(case, pin) for case in cases]
    fields = list(rows[0][0]) + list(dict.fromkeys(k for _, req in rows for k in req)) + list(OPTIONAL)
    return fields, rows
