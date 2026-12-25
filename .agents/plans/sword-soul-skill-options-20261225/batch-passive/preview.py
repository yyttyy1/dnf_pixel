"""Standalone support-tag preview. No save file, random roll, timing or damage."""
from pathlib import Path
from csv import DictReader
from collections import Counter

with Path(__file__).with_name('passive-map.csv').open(encoding='utf-8-sig', newline='') as f:
    rows = list(DictReader(f))
by_id = {r['Id']: r for r in rows}
external = {'swordsman_block', 'swordsman_flow_stance'}

def dependencies(r):
    return set(filter(None, r['Dependency'].split('|')))

def snapshot(learned, family):
    active = set(learned) & external
    while True:
        add = {r['Id'] for r in rows if r['Id'] in learned and r['VersionStatus'] == 'reference'
               and (not r['RequiredWeapon'] or r['RequiredWeapon'] == family)
               and dependencies(r) <= active} - active
        if not add:
            return frozenset(by_id[i]['EffectId'] for i in active - external)
        active.update(add)

class Room:
    def __init__(self, tags):
        self.tags = tags
        self.buffs = set()
        self.seen = set()
        self.reply = False

    def signal(self, event, *, key='', front=True, blockable=True, committed=True):
        if not committed:
            return set()
        if event in {'guard_ready', 'edge_ready', 'flow_ready'} & self.tags:
            self.buffs.add(event)
            return {event}
        if event == 'BeforeHit' and front and blockable and 'guard_ready' in self.buffs:
            return {'request_guard'}
        if event in {'AfterHit', 'HitConfirmed'}:
            if not key or (event, key) in self.seen:
                return set()
            self.seen.add((event, key))
            if event == 'AfterHit' and not front and 'reverse_ready' in self.tags:
                self.reply = True
                return {'counter_offer'}
            if event == 'HitConfirmed' and 'iron_mark' in self.tags:
                return {'iron_mark'}
        if event == 'Reply' and self.reply:
            self.reply = False
            return {'request_counter'}
        if event in {'flow_stab', 'flow_rise', 'flow_leap'} and 'flow_ready' in self.buffs:
            return {'flow_hint'}
        return set()

if __name__ == '__main__':
    assert len(by_id) == len(rows) == len({r['EffectId'] for r in rows})
    assert Counter(r['VersionStatus'] for r in rows) == {'reference':16,'above_cap':1,'ungraded':5}
    assert all(dependencies(r) <= set(by_id) | external for r in rows)
    all_known = set(by_id) | external
    masteries = [r for r in rows if r['Kind'] == 'mastery']
    schools = {r['EffectId'] for r in masteries}
    for r in masteries:
        assert snapshot(all_known, r['RequiredWeapon']) & schools == {r['EffectId']}
    assert not snapshot(all_known, 'unknown') & schools
    assert not snapshot(all_known - {'swordsman_light_license'}, 'light_sword') & schools
    assert not snapshot(all_known - external, None) & {'guard_ready','flow_ready'}
    tags = snapshot(all_known, 'katana')
    assert not tags & {r['EffectId'] for r in rows if r['VersionStatus'] != 'reference'}
    room = Room(tags)
    assert not room.signal('guard_ready', committed=False) and not room.signal('BeforeHit')
    room.signal('guard_ready')
    assert room.signal('BeforeHit') and not room.signal('BeforeHit', front=False)
    assert not room.signal('BeforeHit', blockable=False)
    assert not room.signal('AfterHit', key='1')
    assert room.signal('AfterHit', key='2', front=False) and room.signal('Reply')
    assert not room.signal('AfterHit', key='2', front=False) and not room.signal('Reply')
    assert room.signal('HitConfirmed', key='cast1:enemy1') and not room.signal('HitConfirmed', key='cast1:enemy1')
    assert room.signal('HitConfirmed', key='cast1:enemy2')
    room.signal('flow_ready')
    assert room.signal('flow_stab') and not room.signal('basic')
    room.signal('edge_ready')
    room.signal('edge_ready')
    assert len(room.buffs) == 3
    retry = Room(tags)
    assert not retry.buffs and not retry.seen and not retry.reply
    print('PASS: 22 support rows; 5 weapon families; dependencies, front/back, replay, retry, gates')
