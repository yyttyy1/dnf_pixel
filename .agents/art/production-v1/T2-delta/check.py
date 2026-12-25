"""Candidate delta only. Never run T2.main(), regenerate art, or write outside this folder."""
import argparse
import csv
import io
import json
import re
import runpy
import sys
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
T2 = runpy.run_path(str(HERE.parent / 'T2' / 'audit.py'))
ROOT, BASE = T2['ROOT'], T2['BASE']
PREFIX = HERE.parent.relative_to(ROOT).as_posix() + '/'
SIZE = [1194, 672]
PACKS = 'I1 I2 E1 E2 E3 S1 S2 F3'.split()


@cache
def names(folder):
    return {p.name for p in folder.iterdir()}


def exact(path):
    p = ROOT
    for segment in path.split('/'):
        if not p.is_dir() or segment not in names(p):
            return False
        p = p / segment
    return p.is_file() and p.resolve().is_relative_to(ROOT)


class Delta(T2['Audit']):
    def __init__(self):
        super().__init__()
        self.inputs = {}
        self.full_bleed = set()
        self.report = {'root': PREFIX, 'inputSha256': self.inputs, 'issues': self.issues}

    def flag(self, code, key, detail=None, level='regression'):
        # A slot frame is the perimeter; transparent scenery layers can reach screen edges.
        if code == 'EDGE' and key in self.full_bleed:
            return
        super().flag(code, key, detail, level)

    def check(self, key, actual, expected, code='MISMATCH'):
        if actual != expected:
            self.flag(code, key, dict(actual=actual, expected=expected))

    def ids(self, key, actual, expected):
        actual = list(actual)
        T2['unique'](actual, self.flag, key)
        self.check(key, sorted(actual), sorted(expected), 'ID_SET')

    def source(self, name):
        p = name if name.startswith('Config/') else PREFIX + name
        if not exact(p):
            raise ValueError('missing or wrong case: ' + p)
        self.inputs[p] = T2['digest'](p)
        return T2['text'](p)

    def load(self, name):
        def unique_keys(pairs):
            T2['unique']([k for k, _ in pairs], self.flag, name)
            return dict(pairs)
        return json.loads(self.source(name + '.json'), object_pairs_hook=unique_keys)

    def rows(self, name):
        return list(csv.DictReader(io.StringIO(self.source(name + '.csv'))))

    def table(self, name):
        rows = self.rows('Config/' + name)
        T2['unique']([r['Id'] for r in rows], self.flag, name)
        return {r['Id']: r for r in rows}

    def png(self, name, size, digest=None, kind='sprite'):
        path = PREFIX + name
        if kind in ('layer', 'frame'):
            self.full_bleed.add(path)
        info = self.image(path, canvas=size, background=kind == 'flat', expected_hash=digest)
        if info and kind == 'frame':
            self.check(name + ':rim', list(info['bbox'] or []), [0, 0, *size])
        return info or {}

    def cross(self, owner, refs):
        stale = []
        for path, digest in refs.items():
            actual = T2['digest'](path) if exact(path) else None
            if actual != digest:
                stale.append(path)
                self.flag('STALE_REVIEW', owner, dict(path=path, recorded=digest, current=actual), 'review')
        self.report.setdefault('crossInputs', {})[owner] = dict(total=len(refs), stale=stale)


def icons(a, old):
    ui = a.load('U1/ui')
    items, skills, routes = (a.table(n) for n in ['Item', 'Skill', 'WorldRoute'])
    a.ids('T2:items', items, BASE['items'])
    idx = a.load('I1/source/index')
    manifest, qa1 = a.rows('I1/manifest'), a.load('I1/checks/report')
    a.cross('I1',qa1['inputs'])
    a.check('I1:contract', qa1['ui'], ui['version'])
    by_id = {row['Id']:row for row in manifest}
    slots = {'empty_' + v['Slot'] for v in items.values() if v['Slot']}
    rims = {'frame_' + v['Rarity'] for v in items.values()}
    icons = {}
    for group, keys, kind in [('items', items.keys() | slots, 'item'), ('frames', rims, 'slotFrame')]:
        size = ui['icons'][kind]
        a.ids('I1:' + group, idx[group]['keys'], keys)
        a.check(group, [idx[group]['size']] * 2, size)
        for key in idx[group]['keys']:
            name = 'I1/png/' + key + '.png'
            r = by_id[key]
            a.check(key, ['I1/'+r['File'], int(r['Size'])], [name, size[0]])
            info = a.png(name, size, r['SHA256'], kind='frame' if group == 'frames' else 'sprite')
            if info:
                a.check(key + ':bounds', list(info['bbox'] or []), [int(x) for x in r['Bounds'].split()])
            icons[key] = dict(file=name, kind='empty' if key in slots else kind,
                              offset=[0, 0] if group == 'frames' else [4, 4])
            if key in items:
                icons[key]['rim'] = 'frame_' + items[key]['Rarity']
                for field in ('Name','Kind','Slot','Rarity'):
                    a.check(key + ':' + field, r[field], items[key][field])
    a.ids('I1:manifest', [r['Id'] for r in manifest], icons)
    a.report['I1'] = icons
    recipes = a.table('Recipe')
    for row in old['items']:
        a.check('recipe:' + row['id'], [k for k, v in recipes.items() if v['OutputItem'] == row['id']], row['outputOf'])
    for r in [*recipes.values(), *a.rows('Config/Enhancement')]:
        for cost in r['MaterialCosts'].split('|'):
            key = cost.split(':')[0]
            a.check('material:' + key, items[key]['Kind'], 'material')
    second, qa = a.load('I2/icons'), a.load('I2/checks/report')
    a.check('I2:contract', qa['contract'], ui['version'])
    a.ids('I2:QA', second, qa['icons'])
    for group, records in [('skill', skills), ('route', routes)]:
        a.ids('I2:' + group, [k for k,v in second.items() if v['kind'] == group], records)
    for key, r in second.items():
        a.check(key, r['file'], 'png/' + key + '.png')
        size = ui['icons'][r['kind']]
        a.check(key, r['sourceSize'], size)
        r['file'] = 'I2/' + r['file']
        a.png(r['file'], size, qa['icons'][key]['sha256'])
    mods, refs = a.table('Modifier'), a.rows('I2/modifiers')
    a.ids('I2:mods', [r['id'] for r in refs], mods)
    ops = dict(RestoreMp='restore_mp', RefundCooldownMs='refund_cooldown',
               EmpowerNextBreakPercent='empower_break', DamageTakenPercent='damage_taken',
               CooldownReductionPercent='cooldown_reduction')
    for r in refs:
        key, item, icon = r['id'], r['item'], r['icon']
        a.check(key + ':item', [k for k,v in items.items() if key in v['EffectIds'].split('|')], [item])
        a.check(key + ':icon', [icon, second[icon]['kind']], [ops[mods[key]['Operation']], 'status'])
        for field in ('Trigger', 'Condition', 'Operation', 'Value', 'Cap'):
            a.check(key + ':' + field, r[field.lower()], mods[key][field])
    drops = {k: 'experience' if v['EntryKind'] == 'xp' else v['Entry'] for k,v in a.table('DropTable').items()}
    for k,v in drops.items():
        a.check(k, v in items or v == 'experience' and second[v]['kind'] == 'resource', True)
    a.report.update(I2=second, modifiers={r['id']: [r['item'], r['icon']] for r in refs},
                    recipeOutputs={k: v['OutputItem'] for k,v in recipes.items()}, drops=drops)
    a.check('I1:outputs', qa1['links']['recipes'], a.report['recipeOutputs'])
    a.check('I1:drops', qa1['links']['drops'], {k:v for k,v in drops.items() if v!='experience'})
    return routes


def phases(row):
    return [int(row[k + 'Ms']) for k in ('Warning', 'Active', 'Recovery')]


def actors(a, enemies, attacks):
    e1, e2, e3 = (a.load(k) for k in ('E1/frames', 'E2/manifest', 'E3/timeline'))
    e3sha = a.load('E3/sha256')
    specs = {'E1': (e1['enemy'], e1['canvas'], e1['root'], e1['facing'], e1['shadow']),
             'E2': (e2['enemy_id'], e2['canvas'], e2['anchor'], e2['master_facing'], 'props/shadow.png'),
             'E3': ('gatekeeper', e3['size'], [128,212], e3['orientation'], e3['shadow'])}
    a.ids('enemy', enemies, BASE['enemies'])
    a.ids('attack', attacks, BASE['attacks'])
    a.ids('bodies', [spec[0] for spec in specs.values()], enemies)
    a.check('E1:attack', e1['attack'], 'watcher_charge')
    a.check('E2:attack', e2['attack_id'], 'thrower_stone')
    a.check('E2:timeline', e2['timeline'], 'timing.csv')
    a.check('E2:pivot', e2['unity_pivot'], [0.5, 0.09375])
    e2rows = a.rows('E2/timing')
    a.ids('E2:poses', [r['pose_id'] for r in e2rows], [Path(k).stem for k in e2['hashes'] if k.startswith('frames/')])
    e2clips = defaultdict(list)
    for r in e2rows:
        e2clips[r['clip']].append(r)
    csv3 = a.rows('E3/anchors')
    a.ids('E3:csv', [r['file'] for r in csv3], e3sha)
    by_file = {r['file']: r for r in csv3}
    result = a.report['actors'] = {}
    for pack, src, clips in [('E1', e1, e1['clips']), ('E2', e2, e2clips), ('E3', e3, e3['clips'])]:
        actor, size, root, facing, shadow = specs[pack]
        boss = pack == 'E3'
        expected_size, expected_root = ([256,224], [128,212]) if boss else ([128,128], [64,116])
        a.check(pack + ':contract', [size, root, facing, src['ppu']], [expected_size, expected_root, 'left' if boss else -1, 32])
        moves = enemies[actor]['Attacks'].split('|')
        a.ids(actor, moves, [k for k,v in attacks.items() if v['EnemyId'] == actor])
        a.png(pack + '/' + shadow, size, src.get('hashes', {}).get(shadow))
        data = result[actor] = dict(pack=pack, size=size, root=root, facing='left', ppu=src['ppu'],
                                    shadow=pack + '/' + shadow, mirror='Facing > 0', attacks=moves, clips={})
        files, layers = [], [shadow]
        if not boss:
            a.ids(pack + ':clips', clips, src['duration_ms'])
        for clip, rows in clips.items():
            times, elapsed, frames = Counter(), 0, []
            for i,r in enumerate(rows):
                hold = int(r['hold_ms'])
                row = {}
                if pack == 'E1':
                    fn, seg, start, pt = r['file'], clip, r['start_ms'], r['root']
                    a.check(fn + ':offset', r['root_offset'], [0,0])
                    a.check(clip, fn, f'frames/{clip}_{i:02}.png')
                    row = {k:r[k] for k in ('hip','front_hand','brow_tip','far_sole','near_sole')}
                elif pack == 'E2':
                    fn, seg, start = r['source_frame'], r['state'], int(r['start_ms'])
                    pt = [int(r['root_x']), int(r['root_y'])]
                    a.check(fn, [fn, r['root_offset'], int(r['end_ms'])],
                            [f'frames/{clip}_{i:02}.png', '0 0', start+hold])
                    a.check(fn + ':pose', r['pose_id'], Path(fn).stem)
                    row['hand'] = [int(r['hand_x']), int(r['hand_y'])]
                    if r['rock_x']:
                        row['rockCenter'] = [int(r['rock_x']), int(r['rock_y'])]
                    if r['thumb']:
                        a.check(fn + ':thumb', r['thumb'], f'thumb/{r["pose_id"]}.png')
                        layers.append(r['thumb'])
                        row['thumb'] = pack + '/' + r['thumb']
                        a.png(row['thumb'], size, src['hashes'][r['thumb']])
                else:
                    fn, seg, start, pt = r['file'], r['segment'], r['clip_ms'], r['origin']
                    a.check(fn, [r['clip'], r['segment_ms'], fn], [clip, times[seg], f'frames/{clip}/{seg}_{r["index"]:02}.png'])
                    for k,v in by_file[fn].items():
                        a.check(fn + ':' + k, v, str(tuple(r[k]) if k == 'bbox' else r[k]), 'CSV_TIMELINE')
                    row = {k:r[k] for k in ('eye','grip','tip','front','rear')}
                a.check(fn + ':root', pt, root)
                for k,xy in row.items():
                    if isinstance(xy, list):
                        a.check(fn + ':' + k, all(0 <= n <= limit for n,limit in zip(xy, size)), True)
                a.check(fn + ':time', [start, hold > 0], [elapsed, True])
                path = pack + '/' + fn
                files.append(fn)
                digest = e3sha[fn] if boss else src['hashes'][fn] if pack == 'E2' else None
                info = a.png(path, size, digest)
                if info and 'bbox' in r:
                    a.check(fn + ':bbox', list(info['bbox'] or []), r['bbox'])
                if info and pack == 'E1':
                    a.check(fn + ':pixels', info['rgba'], r['rgba_sha256'])
                frames.append(dict(file=path, start=start, ms=hold, segment=seg, **row))
                elapsed += hold
                times[seg] += hold
            if not boss:
                a.check(pack + ':' + clip, elapsed, src['duration_ms'][clip])
            data['clips'][clip] = dict(ms=elapsed, segments=dict(times), frames=frames)
        if boss:
            a.ids(pack + ':files', files, e3sha)
        elif pack == 'E2':
            layers += [f'props/stone_{i:02}.png' for i in range(8)]
            a.ids(pack + ':files', files+layers, src['hashes'])
        else:
            T2['unique'](files, a.flag, pack + ':files')
    return actor_links(a, result, attacks, e1, e2, e2clips)


def actor_links(a, result, attacks, e1, e2, e2clips):
    watcher, rock, boss = [result[k]['clips'] for k in ('watcher_guard','stone_thrower','gatekeeper')]
    a.check('E1:sequence', e1['charge'], ['warning','active','recover'])
    a.check('E1:timing', [watcher[k]['ms'] for k in e1['charge']], phases(attacks[e1['attack']]))
    a.check('E2:timing', e2['phases_ms'], phases(attacks[e2['attack_id']]))
    a.check('E2:segments', list(rock['attack']['segments'].items()),
            list(zip(['Warning','Attacking','Recovering'], e2['phases_ms'])))
    a.check('interrupts', [watcher['stagger']['ms'], rock['stagger']['ms'], boss['p2_wall_stun']['ms'],
                           boss['p2_phase']['ms']], [1100,900,1400,900])
    boss_actions = {}
    for phase in (1,2):
        for k in result['gatekeeper']['attacks']:
            if int(attacks[k]['Phase']) <= phase:
                clip = f'p{phase}_{k}'
                boss_actions[clip] = k
                a.check(clip, list(boss[clip]['segments'].items()), list(zip(['warning','active','recovery'], phases(attacks[k]))))
        a.check(f'E3:interrupt p{phase}', [boss[f'p{phase}_{key}']['ms'] for key in ('bell','break')], [1800,900])
    common = [f'p{i}_{k}' for i in (1,2) for k in ['idle','move','hurt','break','bell','death']]
    a.ids('E3:clips', boss, common + list(boss_actions) + ['p2_phase','p2_wall_stun'])
    a.report['actionClips'] = {e1['attack']: e1['charge'], e2['attack_id']: ['attack'],
                               **{key: [k for k,v in boss_actions.items() if v == key] for key in result['gatekeeper']['attacks']}}
    r = e2['rock']
    a.check('stone:props', [r['canvas'],r['pivot'],r['landing_anchor']], [[28,28],[14,14],[14,24]])
    release = [row for row in e2clips['attack'] if row['rock'] == 'release']
    a.check('stone:release', len(release), 1)
    for row in release:
        x,y = r['release_center']
        dx,dy = x-e2['anchor'][0], y-e2['anchor'][1]
        a.check('stone:release-frame', [int(row['start_ms']), [int(row['hand_x']), int(row['hand_y'])],
                [int(row['rock_x']), int(row['rock_y'])]], [r['release_ms'], r['release_hand'], r['release_center']])
        a.check('stone:orientation', [r['release_offset_left'], r['release_offset_right']], [[dx, dy],[-dx, dy]])
    a.check('stone:flight', [r['lock_at_ms'], r['release_ms'], r['land_ms'], r['release_offset_left']],
            [0, 450, e2['phases_ms'][0], [-37,-73]])
    for row in e2clips['attack']:
        a.check(row['pose_id'] + ':grip', bool(row['thumb']), r['grip_start_ms'] <= int(row['start_ms']) < r['release_ms'])
    r['files'] = [f'E2/props/stone_{i:02}.png' for i in range(8)]
    for i,path in enumerate(r['files']):
        pic = a.png(path, r['canvas'], e2['hashes'][path[3:]])
        if i == 0 and pic.get('bbox'):
            a.check(path + ':landing', pic['bbox'][3], r['landing_anchor'][1])
    a.report['stone'] = r
    return r


def geometry(attack, enemy):
    # BattleSimulation.ResolveCharge/ResolveArea: hit shape depends on attack, not just CSV Shape.
    warning, active, recovery = phases(attack)
    radius = int(enemy['Radius'])
    travel = int(attack['Speed']) * active // 1000
    x,y = int(attack['RangeX']) // 2, int(attack['RangeDepth']) // 2
    if attack['Shape'] == 'line':
        shape, x, y = 'sweep', radius, y+12
    elif attack['Id'] == 'thrower_stone':
        shape, x, y = 'rect', x+10, y+8
    else:
        shape, x, y = 'ellipse', x+12, y+10
    return dict(name=attack['Name'], enemy=attack['EnemyId'], phase=int(attack['Phase']),
                warning=warning, active=active, recovery=recovery, breakable=attack['Interruptible']=='1',
                wallStun=attack['WallStun']=='1', radius=radius, travel=travel, shape=shape,
                bounds=[-x,-y,x+travel,y], origin='X, ChargeAxisY' if travel else 'TargetX, TargetY')


def mask(shape, origin, size):
    ox,oy = origin
    l,t,r,b = shape['bounds']
    # Evaluate at each pixel center, not just outer bounds (CSV names both areas 'circle').
    return bytes(255 if l <= x-ox < r and t <= y-oy < b and (shape['shape'] != 'ellipse' or
                 ((x-ox+.5)/r)**2 + ((y-oy+.5)/b)**2 <= 1) else 0 for y in range(size[1]) for x in range(size[0]))


def effects(a, enemies, attacks, stone, tower):
    fx = a.load('F3/manifest')
    a.check('F3:ppu', fx['ppu'], 32)
    a.ids('F3:attacks', fx['attacks'], attacks)
    bell = ', '.join(map(str, tower['bell_anchor'])) + ' · S2'
    extra = {'wall_target': ('wall, ChargeAxisY', int(attacks['gate_wall_charge']['WarningMs'])),
             'wall_crash': ('wall, event.Y', 400), 'bell_source': (bell, 600),
             'bell_break': ('event.X, event.Y', 600), 'armor': ('crest', None),
             'break_window': ('crest', None), 'stone_dust': ('TargetX, TargetY', 300),
             'stone_flight': ('E2 airborne stone center', stone['land_ms']-stone['release_ms'])}
    a.ids('F3:clips', fx['clips'], attacks.keys() | extra.keys())
    a.report['F3'] = fx
    for key,c in fx['clips'].items():
        size = c['size']
        w,h = size
        ox,oy = c['origin']
        a.check(key + ':anchor', 0<=ox<=w and 0<=oy<=h, True)
        expected = None
        if key in attacks:
            g = geometry(attacks[key], enemies[attacks[key]['EnemyId']])
            a.check(key + ':rule', fx['attacks'][key], g)
            a.check(key + ':binding', [c['anchor'], c['ms']], [g['origin'], g['warning']])
            expected = mask(g, c['origin'], size)
            c['marker'] = 'break_window' if g['breakable'] else 'armor'
        else:
            a.check(key + ':binding', (c['anchor'], c['ms']), extra[key])
        if c['anchor'] in ('X, ChargeAxisY', 'wall, event.Y', 'wall, ChargeAxisY', 'E2 airborne stone center'):
            c.update(masterFacing='right', mirror='ChargeDirection < 0', mirroredOrigin=[w-ox,oy])
        else:
            c['masterFacing'] = 'fixed'
        a.check(key, c['image'], f'atlas/{key}.png')
        c['image'] = 'F3/' + c['image']
        count = len(c['frames'])
        cols = min(4, count)
        atlas_size = [cols*w, ((count+cols-1)//cols)*h]
        info = a.png(c['image'], atlas_size)
        if not info:
            continue
        with Image.open(HERE.parent / c['image']) as src:
            alpha = src.convert('RGBA').getchannel('A')
        elapsed = 0
        for j,row in enumerate(c['frames']):
            label = f'{key}:{j}'
            x,y = (j%cols)*w, (j//cols)*h
            a.check(label, row['frame'], dict(x=x,y=y,w=w,h=h))
            cell = alpha.crop((x,y,x+w,y+h))
            bbox = cell.getbbox()
            if not bbox or 0 in bbox[:2] or bbox[2] == w or bbox[3] == h:
                a.flag('ATLAS_EDGE_OR_EMPTY', label, bbox)
            if expected and cell.point(lambda p:255 if p else 0).tobytes() != expected:
                a.flag('WARNING_MASK', label)
            if c['ms'] is None:
                a.check(label, [count,row['start'],row['duration']], [1,None,None])
            else:
                a.check(label + ':clock', [row['start'],row['duration']>0], [elapsed,True])
                elapsed += row['duration']
        a.check(key + ':ms', elapsed, c['ms'] or 0)
    v1 = a.load('F3/audit')['inputSha256']
    if (HERE.parent/'F3/v02/audit.json').is_file():
        updated = a.load('F3/v02/audit')
        refs = updated['inputSha256']
        a.report['supersededF3'] = {k:dict(v01=v,v02=refs.get(k)) for k,v in v1.items() if v!=refs.get(k)}
        a.cross('F3/v02', refs)
        a.cross('F3/v02:outputs', updated['outputSha256'])
        a.check('F3:v01 references retained', sorted(v1.keys()-refs.keys()), [])
        for key,row in updated['sceneRecheck'].items():
            a.check('F3:v02:' + key, [row['layersVerified'],row['opaqueForegroundDifferences']],
                    [len(a.report['scenes'][key]['layers']),0])
        a.report['F3sceneRecheck'] = updated['sceneRecheck']
    else:
        refs = v1
        a.cross('F3', refs)
    for k in a.report['scenes']:
        path = a.report['scenes'][k]['file']
        if path != 'S2/preview/base.png':
            a.check('F3:input ' + path, PREFIX + path in refs, True)
    for key,spec in tower['attacks_from_rules'].items():
        a.check('S2:F3:' + key, spec, {k:fx['attacks'][key][k] for k in ('travel','warning','bounds')})


def scenes(a, routes, old):
    areas, rooms = a.table('WorldArea'), a.table('DungeonRoom')
    s1, s2 = a.load('S1/manifest'), a.load('S2/manifest')
    s1qa = a.load('S1/review/measurements')
    a.cross('S1', s1qa['review_sha256_inputs'])
    a.cross('S2', s2['sha256'])
    for name,s in [('S1',s1), ('S2',s2)]:
        a.check(name, [s['size'],s['ppu'],s['pivot'],s['filter']], [SIZE,32,[.5,.5],'Point'])
    a.check('S1:S2:bounds', s1qa['depth_zone'], s2['player_bounds'])
    a.check('S2:anchor', s2['bell_anchor'], [597,202])
    a.check('S2:route', [s2['route'],s2['area'],s2['backdrop'],s2['room']], ['bell_gate','old_tower','battle_tower','trial_3'])
    a.check('S2:bell', s2['exclusive_by_BellAvailable'], {'true':'14-bell-available','false':'15-bell-used'})
    a.ids('S2:bossAttacks', s2['attacks_from_rules'], a.report['actors']['gatekeeper']['attacks'])
    a.ids('S1:variants', s1['variants'], ['battle_mountain','battle_mountain_pair','battle_mountain_sentry'])
    scene_map = a.report['scenes'] = {}
    layers, previews = {}, {}

    def composite(pack, key, stack, sha, route, room, state=None):
        file = f'{pack}/preview/{key}.png'
        flat = Image.new('RGBA', SIZE)
        paths = [f'{pack}/layers/{layer}.png' for layer in stack]
        T2['unique'](paths, a.flag, key)
        for path in paths:
            if path not in layers:
                info = a.png(path, SIZE, kind='flat' if path.endswith('00_sunset.png') else 'layer')
                if info.get('size') != SIZE:
                    continue
                with Image.open(HERE.parent / path) as src:
                    layers[path] = src.convert('RGBA')
            flat.alpha_composite(layers[path])
        info = a.png(file, SIZE, sha, kind='flat')
        if info:
            with Image.open(HERE.parent / file) as src:
                previews[key] = src.convert('RGBA')
            a.check(file + ':composite', flat.tobytes() == previews[key].tobytes(), True)
        backdrop = 'battle_mountain' if pack == 'S1' else s2['backdrop']
        area = routes[route]['Area']
        a.check(route + ':area', areas[area]['Backdrop'], backdrop)
        if room != 'trial_2':
            a.check(route + ':layer', rooms[room]['Layer'], routes[route]['Layer'])
        scene_map[key] = dict(route=route, area=area, room=room, backdrop=backdrop,
                              file=file, layers=paths, pivot=[.5,.5], bellAvailable=state)

    for key,v in s1['variants'].items():
        route,room,special = {'battle_mountain':('mountain_trial','trial_1','07a_drill'),
            'battle_mountain_pair':('mountain_trial','trial_2','07b_sling'),
            'battle_mountain_sentry':('sentry_route','trial_3','07c_standards')}[key]
        a.check(key + ':props', [k for k in v['layers'] if k.startswith('07')], [special])
        a.check(key + ':bridge', '03_sentry_bridge' in v['layers'], routes[route]['RequiredChoice'] == 'bridge')
        composite('S1', key, v['layers'], v['sha256'], route, room)
    a.check('S2:unlock', [routes[s2['route']][k] for k in ('RequiredChoice','Mode')], ['clock','boss_bell'])
    for key,flag in [('available',True),('used',False),('base',None)]:
        stack = s2['base'] + ([s2['exclusive_by_BellAvailable'][str(flag).lower()]] if flag is not None else [])
        digest = s2['sha256'][PREFIX + f'S2/preview/{key}.png']
        composite('S2', key, stack, digest, s2['route'], s2['room'], flag)
    if {'available','used'} <= previews.keys():
        bbox = ImageChops.difference(previews['available'], previews['used']).convert('RGB').getbbox()
        a.check('S2:state diff', list(bbox or []), s2['bell_diff_bbox'])
    for backdrop in ['battle_mountain','battle_tower']:
        path = T2['MAP'] + '/' + backdrop + '.png'
        a.check('T2:backdrop', path in [v['scene'] for v in old['town']], True)
        a.check(path, T2['digest'](path), old['images'][path]['sha256'], 'LIVE_BACKDROP_CHANGED')
    return s2


def separate_live(a, old):
    # Inherit only the gaps; the original report remains the authority for its audit scope.
    live = dict(items=[v['id'] for v in old['items'] if not v['iconCandidates']],
                enemies=[v['id'] for v in old['enemies'] if not v['bodyCandidates']],
                attacks=[m['id'] for v in old['enemies'] for m in v['attacks'] if not m['candidates']])
    for group,keys in live.items():
        a.ids('T2:' + group, keys, BASE[group])
    live['heroFrames'] = [r['name'] for r in old['frames'] if not r['draft'] and not r['paths']]
    draft = [r['name'] for r in old['frames'] if r['draft'] and not r['paths']]
    a.ids('T2:hero', live['heroFrames'], ['swordsman_'+k for k in BASE['live']])
    a.ids('T2:draft', draft, ['swordsman_'+k for k in BASE['draft']])
    old_ids = {key for ids in live.values() for key in ids}
    new_ui = [k for k,r in a.report['I2'].items() if r['kind'] in ('skill','route')]
    probes = {k.casefold() for k in old_ids | set(new_ui)}
    hits = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/T2['ART']).rglob('*.png') if p.stem.casefold() in probes)
    if hits:
        a.flag('RECHECK_BINDING', 'Assets/Art', hits, 'review')
    scripts = ROOT/'Assets/Scripts'
    brain = (scripts/'Combat/EnemyBrain.cs').read_text('utf-8-sig')
    view = (scripts/'Adventure/CombatSliceView.cs').read_text('utf-8-sig')
    game = (scripts/'Adventure/M3TownGame.cs').read_text('utf-8-sig')
    a.report['live'] = dict(snapshot=old['baseline'], missingAtT2=live, draftOnly=draft,
        probeOnlyNewUi=new_ui, sameNameFilesNow=hits, currentBackdrops=[r['scene'] for r in old['town']
        if r['field'] in ('battleMountain','battleTower')],
        staticSignals=dict(proceduralEnemies=view.count('= EnemyPlaceholder('),
            areaOnlyBackdrop='route.area == "old_tower" ? battleTower : battleMountain' in game,
            onWarningCall=bool(re.search(r'\bonWarning\s*(?:\?\.Invoke)?\s*\(',brain)),
            sequenceWritesInEnemyBrain=bool(re.search(r'AttackSequence\s*(?:\+\+|\+=|=(?!=))',brain))))
    evidence = {}
    for key in PACKS:
        path = {'I1':'I1/checks/report.json','E2':'E2/manifest.json'}.get(key, key+'/README.md')
        text = a.source(path)
        declared = 'license' in text if path.endswith('.json') else '原创' in text
        if not declared:
            a.flag('PROVENANCE', key, path, 'review')
        evidence[key] = dict(path=path, declaration=declared, releaseApproved=False)
    a.report['sourceEvidence'] = evidence


def run():
    a = Delta()
    a.inputs[PREFIX+'T2/audit.py'] = T2['digest'](PREFIX+'T2/audit.py')
    a.inputs[PREFIX+'T2/baseline.json'] = T2['digest'](PREFIX+'T2/baseline.json')
    old = a.load('T2/report')
    routes = icons(a,old)
    enemies, attacks = a.table('Enemy'), a.table('EnemyAttack')
    stone = actors(a, enemies, attacks)
    tower = scenes(a,routes,old)
    effects(a,enemies,attacks,stone,tower)
    separate_live(a,old)
    a.report['files'] = {k.removeprefix(PREFIX):{name:v[name] for name in ('size','bbox','sha256')}
                         for k,v in sorted(a.images.items())}
    totals = Counter(k.split('/')[0] for k in a.report['files'])
    frame_count = {d['pack']:sum(len(c['frames']) for c in d['clips'].values()) for d in a.report['actors'].values()}
    counts = Counter(v['level'] for v in a.issues)
    summary = dict(status='candidate_only', png=len(a.images), byPack=totals, bodyFrames=frame_count,
        atlasCells=sum(len(r['frames']) for r in a.report['F3']['clips'].values()),
        references=sum(v['total'] for v in a.report['crossInputs'].values()),
        regressions=counts['regression'], review=counts['review'])
    return dict(summary=summary, **a.report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true',help='Write only T2-delta/report.json')
    parser.add_argument('--strict',action='store_true',help='Also fail on stale review references')
    parser.add_argument('--sample',choices=['missing','case'],help='Probe a bad reference in memory only')
    args = parser.parse_args()
    try:
        if args.sample:
            sample = Delta()
            name = 'I1/png/missing.png' if args.sample=='missing' else 'I1/Png/worn_sword.png'
            sample.png(name, [24,24])
            print(json.dumps(sample.issues))
            sys.exit(int(bool(sample.issues)))
        report = run()
        if args.write:
            (HERE/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print(json.dumps(report['summary']))
        for issue in report['issues']:
            print(json.dumps(issue))
        sys.exit(int(bool(report['summary']['regressions'] or args.strict and report['issues'])))
    except (OSError, KeyError, ValueError, TypeError, IndexError) as exc:
        print(f'Input error, report unchanged: {exc}',file=sys.stderr)
        sys.exit(2)
