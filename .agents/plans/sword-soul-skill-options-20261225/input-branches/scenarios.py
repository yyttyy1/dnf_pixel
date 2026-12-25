"""Semantic scripts. 'at' is a local active-time position; 'wait' is fixture wall time."""

DERIVED = {'B03', 'B04', 'B06'}
GESTURES = {'A03': 'hold', 'A04': 'dashAttack', 'A06': 'attack', 'A07': 'plant',
            'A12': 'counter', 'B01': 'attack', 'B02': 'stance', 'B03': 'stab', 'B04': 'leap', 'B06': 'rise'}
MOVEMENT = {'A04': 'dash', 'A05': 'air', 'A06': 'air', 'A12': 'backstep'}
FOLLOW = {'A06': ['slash1', 'slash2'], 'A10': ['step1', 'step2', 'step3'],
          'A14': ['side', 'arc'], 'B01': ['slash1', 'slash2', 'slash3']}
NO_ATTACK = {'A03': '防御姿态，无攻击；只挡持守段正面来招，无精挡或回蓝。',
             'A07': '领域只附加占位状态，无攻击、被格挡或破招判定。',
             'B02': '架势只授予派生资格；攻击结果归派生动作。'}
BC = {
    'B01': '地面普攻语义进入独立剑术连段；第二、三刀各需一次新普攻。',
    'B02': '地面进入架势；仅 stance 段可换刺、跃、升，退出即失效。',
    'B03': '流心架势内选择刺，朝起手方向突刺。',
    'B04': '流心架势内选择跃；起跳、下落和收招连续执行，途中不重入。',
    'B05': '地面按下突进升龙，连续执行冲、挑、落。',
    'B06': '流心架势内选择升，蓄力后上挑、落回。',
    'B07': '地面按下拔刀，自动走完入鞘、出刀、弧斩。',
    'B08': '地面按下猛龙，两段突进连续执行，无追按。',
    'C01': '地面按下斩龙，依序肩撞、挑起、落击。',
    'C02': '地面按下剑舞，五次连斩接终斩，不依赖连按。',
    'C03': '地面按下流星落，本体维持落刃与着地；腾空表现不免伤。',
    'C04': '地面按下大拔刀，静候段自动推进，同刻提交发波与近身判定。',
    'C05': '地面按下破空斩，自动聚势单次释放，无吸附。',
    'C06': '地面按下瞬斩，突进中单次判定，残影不补判。',
    'C07': '仅显式跨版本演练允许，地面按下无形斩，交叉两斩再合击。',
}


def spec_for(item, intent):
    code = item['number']
    phases = {p['id']: p['startMs'] for p in item['phases']}
    cuts = [phases[name] for name in FOLLOW.get(code, [])]
    tail = item['phases'][-1]
    return dict(id=item['id'], intent=intent, gesture=GESTURES.get(code, 'cast'),
                movement=MOVEMENT.get(code, 'ground'), crossClass=item['crossClass'],
                aboveCap=item['scope'] == 'above_cap', requiresStance=code in DERIVED,
                phases=phases, total=item['totalMs'], cancel=tail['cancelWindowMs'],
                recovery=tail['durationMs'], follow=[list(p) for p in zip(cuts, cuts[1:])])


def scripts(code, spec, hit_ms, mp):
    cases = {}
    prep = []
    if spec['crossClass']:
        prep.append('qualify')
    if spec['aboveCap']:
        prep.append('version95')
    if spec['requiresStance']:
        prep += ['press B02 stance', 'at 90']
    if spec['movement'] != 'ground':
        prep.append('move ' + spec['movement'])
    gesture = spec['gesture']
    press = f'press {code} {gesture}'
    start = prep + [press]
    follow = f'follow {code} {gesture}'
    # New input is accepted only in the immediately preceding phase. Use its last
    # active millisecond in the full script, including when hitstop stretches wall time.
    chain = [[f'at {end-1}', follow] for _, end in spec['follow']]
    full = start + sum(chain, [])
    if code in ('A05', 'A06', 'A09'):
        full += ['at ' + {'A05': '290', 'A06': '280', 'A09': '290'}[code], 'land']
    finish = ['finish'] + (['wave A11 1'] if code == 'A11' else [])
    paid = 0 if code in ('B01', 'B02') else mp
    hits = len(hit_ms) or int(code == 'A11')

    def add(name, steps, *, remain=None, spend=paid, balance=mp, unbound=False, **expect):
        if name in cases:
            raise ValueError('Duplicate scenario ' + name)
        trial = dict(key=code + ':' + name, steps=steps, mp=balance, unbound=code if unbound else None)
        cases[name] = (trial, dict(current=remain, mp=balance-spend, counts=expect))

    def reject(name, steps, reason, **kwargs):
        add(name, steps, spend=0, ActionStarted=0, Delivery=0, **{'Rejected:' + reason: 1}, **kwargs)

    add('release', full + finish, ActionStarted=1, SkillEnded=1, Hit=hits, SkillCancelled=0, Rejected=0)
    reject('unequipped', prep + ['unequip', press], 'UNEQUIPPED', remain='B02' if code in DERIVED else None)
    reject('wrong-action', prep + [f'press {code} wrong'], 'GESTURE', remain='B02' if code in DERIVED else None)
    wrong = 'move air' if spec['movement'] == 'ground' else 'move ground'
    reject('wrong-state', prep + [wrong, press], 'MOVEMENT', remain='B02' if code in DERIVED else None)
    reject('already-hurt', prep + ['incoming 1', press], 'HURT')
    reject('unbound', start, 'UNBOUND', unbound=True, remain='B02' if code in DERIVED else None)
    if paid:
        reject('low-mp', start, 'INSUFFICIENT_MP', balance=mp-1, remain='B02' if code in DERIVED else None)
    add('hurt', start + ['incoming -1', 'wait 1600'], PlayerHurt=1, SkillCancelled=1, SkillEnded=0, Delivery=0)
    add('abort', start + ['abort', 'wait 1600'], SkillCancelled=1, SkillEnded=0, Delivery=0)
    add('disable', start + ['disable ' + code, press, 'wait 1600'], **{'SkillCancelled:disabled': 1,
        'Rejected:DISABLED': 1, 'Delivery': 0, 'SkillEnded': 0})
    add('pause', start + ['pause', 'wait 1600', press, 'resume', 'finish'],
        **{'Rejected:PAUSED': 1, 'Pause': 1, 'Resume': 1, 'ActionStarted': 1, 'SkillEnded': 1})
    add('retry', start + ['at 1', 'retry', 'wait 1600'], spend=0, SkillCancelled=1, SkillEnded=0, Hit=0)
    peer = 'A02' if code == 'A01' else 'A01'
    add('independent', [f'disable {code}', f'press {peer} cast', 'finish', 'retry', press],
        spend=0, **{'Rejected:DISABLED': 1, 'ActionStarted': 0})
    add('switch', start + ['move ground', f'press {peer} cast', 'abort', f'press {peer} cast', 'finish'],
        spend=paid+mp, balance=mp*2, SkillCancelled=1, Hit=0, Delivery=0)
    left = spec['total'] - spec['cancel']
    # Use all-hit route so the cancellation boundary also exercises hitstop.
    window = full + [f'at {left-1}', 'cancel']
    if spec['cancel']:
        add('window', window + [f'at {left}', 'cancel', 'wait 1000'],
            **{'CancelDenied': 1, 'SkillCancelled:window': 1, 'SkillEnded': 0})
    else:
        add('window', window + ['finish'], CancelDenied=1, SkillCancelled=0, SkillEnded=1)
    if hits:
        for mode, result in [('miss', 'Miss'), ('block', 'Blocked'), ('perfect', 'PerfectBlocked'),
                             ('windup', 'Interrupted'), ('armored', 'BreakFailed')]:
            prefix = ['breakProbe'] if mode in ('windup', 'armored') else []
            add(mode, prefix + ['target ' + mode] + full + finish, **{result: hits,
                'Hit': hits if mode == 'windup' else 0, 'SkillEnded': 1, 'SkillCancelled': 0,
                'Burst': int(mode == 'windup' and code == 'A15'), 'Rotate': int(mode == 'windup' and code == 'A08')})
        add('no-break-grant', ['target windup'] + full + finish, Hit=hits, Interrupted=0, BreakFailed=0)
    if len(hit_ms) > 1:
        add('dedup', ['target repeat'] + full + finish, Hit=hits*2, DuplicateIgnored=hits, SkillEnded=1)
        add('interrupt-chain', start + [f'at {int(hit_ms[0])+1}', 'incoming 1', 'wait 1600'],
            Hit=1, PlayerHurt=1, SkillCancelled=1, SkillEnded=0)
    if spec['follow']:
        for i, (begin, end) in enumerate(spec['follow']):
            before = start + sum(chain[:i], [])
            add(f'skip-{i+2}', before + [f'at {end}', follow, 'finish'], Hit=i+1, FollowRejected=1,
                FollowConsumed=i, SkillEnded=1, **{'Recovery:missed-follow': 1})
        add('repeat-press', start + chain[0] + [follow, 'finish'], FollowRejected=1, FollowConsumed=1, Hit=2)
        add('clear-buffer', start + chain[0] + ['pause', follow, 'resume', 'finish'], FollowRejected=1, Hit=1)
        if spec['follow'][0][0]:
            add('early-follow', start + [follow, 'finish'], FollowRejected=1, Hit=1)
    if code in DERIVED:
        reject('direct', [press], 'STANCE')
        for t in (89, 310):
            reject(f'stance-{t}', ['press B02 stance', f'at {t}', press], 'STANCE', remain='B02')
        add('stance-309', ['press B02 stance', 'at 309', press, press, 'finish'],
            ActionStarted=1, Hit=1, Rejected=1, SkillEnded=1)
        reject('lost-stance', prep + ['disable B02', press], 'STANCE')
        reject('after-reset', prep + ['retry', press], 'STANCE')
        add('stance-cooldown', full + finish + start, remain='B02', balance=mp*2,
            ActionStarted=1, **{'Rejected:COOLDOWN': 1})
        add('stance-recovery', ['press B02 stance', 'at 89', press, 'at 90', press, 'finish'],
            ActionStarted=1, Hit=1, **{'Rejected:STANCE': 1})
    if code in ('A15', 'C07'):
        reject('qualification', [press], 'CROSS_CLASS' if code == 'A15' else 'ABOVE_CAP')
    if code in ('A08', 'A15'):
        add('immune', ['target immune'] + full + finish, Hit=0, GrabImmune=1, Rotate=0, Burst=0,
            Grabbed=0, **{'Recovery:no-grab': 1})
        add('lost-grab', start + ['at 170', 'incoming 1', 'wait 1000'], Grabbed=1, PlayerHurt=1,
            SkillCancelled=1, Rotate=0, Burst=0)
    if code in ('A02', 'A09'):
        effect = 'Launch' if code == 'A02' else 'Push'
        add('resist', ['target stable'] + full + finish, Hit=1, **{effect: 0, effect+'Resisted': 1})
    if code in ('A05', 'A09'):
        add('no-land', start + ['finish'], Suppressed=2, Hit=0, SkillEnded=1)
        add('early-land', start + ['land', 'finish'], Hit=0, SkillEnded=1, **{'Recovery:early-land': 1})
        add('late-land', start + ['at 305', 'land', 'finish'], Suppressed=2, Hit=0)
        add('pre-impact-hurt', full + ['incoming 1', 'wait 600'], Hit=0, PlayerHurt=1, SkillCancelled=1)
    if code == 'A06':
        add('land-first', start + ['land', 'finish'], Hit=0, **{'Recovery:land': 1})
        add('land-between', start + chain[0] + ['land', follow, 'finish'], Hit=1,
            FollowRejected=1, FollowConsumed=0, **{'Recovery:land': 1})
    if code == 'A12':
        add('turn-after-start', ['facing -1'] + start + ['facing 1', 'finish'], Hit=1)
    if code == 'B01':
        add('restart', full + finish + start + ['finish'], ActionStarted=2, SkillEnded=2, Hit=4)
    if code == 'B02':
        for derived in sorted(DERIVED):
            add('derive-' + derived, start + ['at 90', f'press {derived} {GESTURES[derived]}', 'finish'],
                spend=mp, **{'StanceTaken:'+derived: 1, 'SkillCancelled:derive': 1, 'Hit': 0})
    if code == 'A03':
        for name, left, incoming in [('front', 1, 1), ('front-left', -1, -1), ('back', 1, -1), ('back-left', -1, 1)]:
            guard = int(left == incoming)
            add(name, [f'facing {left}'] + start + ['at 60', f'incoming {incoming}', 'finish'],
                Blocked=guard, PlayerHurt=1-guard, SkillCancelled=1-guard, SkillEnded=guard, PerfectBlocked=0)
        for name, steps in [('raise', ['at 59']), ('lower', ['at 400']), ('let-go', ['at 100', 'release']),
                            ('lost-hold', ['at 100', 'pause', 'resume'])]:
            add(name, start + steps + ['incoming 1'], Blocked=0, PlayerHurt=1, SkillCancelled=1)
        add('hold-end', start + ['at 399', 'incoming 1', 'finish'], Blocked=1, PlayerHurt=0)
    if code == 'A07':
        active = start + ['at 207', 'enter 1 one', 'at 208', 'enter 1 one', 'enter 1 one', 'enter 1 two']
        add('membership', active + ['leave 1 one', 'leave 1 one', 'finish'],
            FieldPlaced=1, StaleField=1, StatusAdded=2, StatusRemoved=1, Unchanged=2)
        for name, ops in [('timeout', ['finish', 'expire 1']), ('disabled', ['disable A07']), ('retry', ['retry'])]:
            add('field-'+name, active + ops + ['enter 1 one'], spend=0 if name == 'retry' else paid,
                StaleField=2, **{'FieldCleared:'+name: 1})
        add('replace', active + ['finish', 'wait 8000'] + start + ['at 208', 'expire 1', 'enter 2 one', 'finish'],
            spend=2*mp, balance=2*mp, FieldPlaced=2, StatusAdded=3, StaleField=2, **{'FieldCleared:replace': 1})
        add('field-interrupted', start + ['at 207', 'incoming 1', 'wait 500', 'enter 1 one'],
            FieldPlaced=0, SkillCancelled=1, StaleField=1)
    if code in ('A11', 'C04'):
        fire = 178 if code == 'A11' else 829
        wave = f'wave {code} 1'
        add('before-wave', start + [f'at {fire-1}', 'incoming 1', wave], WaveRequested=0, StaleWave=1, Hit=0)
        launched = ['target miss'] + start + [f'at {fire}', 'target open']
        add('remote', launched + ['incoming 1', wave, wave], WaveRequested=1, Hit=1, DuplicateIgnored=1)
        add('wave-retry', launched + ['retry', wave], spend=0, StaleWave=1, Hit=0)
        other = 'A11' if code == 'C04' else 'C04'
        add('wrong-wave', launched + [f'wave {other} 1', f'wave {code} 2', wave, 'finish'], StaleWave=1, Hit=1)
    return cases
