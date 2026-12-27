"""Validate fixed-seat traces and optional private disk records; archive compact proof only."""
import argparse
import base64
from collections import Counter
import csv
import hashlib
from itertools import product
import json

from run_seats import HERE, WORK, baseline, digest, manifest, require

MODES = ['normal', 'rtt120', 'jitter', 'drop', 'returns']
JOBS = {'S': 'swordsman', 'M': 'summoner'}
ENDING = 'ending:ENDGAME_TRIAL'
FILES = ['matrix.csv', 'trace.csv', 'inputs.sha256', 'disk.csv', 'result.txt']


def key(run, seat):
    def b64(s):
        return base64.b64encode(s.encode()).decode()
    return f'expedition.v1.{b64(run)}.{b64("player"+str(seat))}.{ENDING}'


def read(root, name):
    with (root/name).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def journal(root, expected):
    def record(file):
        payload, checksum = file.read_text().rsplit('\n', 1)
        require(hashlib.sha256(payload.encode()).hexdigest().upper() == checksum, file)
        return payload

    rows = [record(p).splitlines() for p in root.glob('*.win')]
    acks = [record(p) for p in root.glob('*.ack')]
    require(Counter(x for row in rows for x in row) == Counter(acks), str(root)+' ACK mismatch')
    # Each .win is in role order even for player1's journal; the trailing handle is per claim.
    actual = [tuple(x.rsplit('.', 1)[0] for x in row) for row in rows]
    want = [tuple(key(run, i)+'.'+str(i+1)*32 for i in range(2)) for run in expected]
    require(Counter(actual) == Counter(want), str(root)+' roster or run mismatch')


def profiles(root, saved, live):
    if live:
        with (root/'disk.csv').open('w', newline='', encoding='utf8') as out:
            writer = csv.writer(out)
            writer.writerow(['pair', 'seat', 'path', 'sha256', 'job', 'preset', 'landmark', 'flags', 'saved'])
            for pair, i in sorted(saved):
                path = f'{pair}/player{i}/Characters/{str(i+1)*32}/save.json'
                data = json.loads((root/path).read_text(encoding='utf-8-sig'))
                require(data['version'] == 6, path)
                p = json.loads(data['payload'])
                world = p['world']
                claims = [k for k in world['claimedWorldRewards'] if k.startswith('expedition.v1.')]
                writer.writerow([pair, i, path, digest(root/path), p['classId'], p['activePresetId'],
                                 world['landmarkChoice'], world['worldFlags'].count(ENDING), *claims])
        require(len(list(root.rglob('save.json'))) == len(saved), 'unexpected save count')
    records = read(root, 'disk.csv')
    require(len(records) == len(saved) == 30 and len({r['path'] for r in records}) == 30, 'disk count')
    for row in records:
        pair, i = row['pair'], int(row['seat'])
        require(row['path'] == f'{pair}/player{i}/Characters/{str(i+1)*32}/save.json' and
                row['job'] == JOBS[pair[i]] and row['preset'] == ['build_a', 'build_b'][i] and
                row['landmark'] == 'bridge' and row['flags'] == '1' and row['saved'] == saved[pair, i] and
                None not in row and len(row['sha256']) == 64, row['path'])


def validate(root, live):
    pins = baseline()
    inputs = manifest(root/'inputs.sha256')
    patches = {'patches/'+n: digest(HERE/n) for n in ['Seats.patch', 'Driver.patch']}
    require(set(inputs) == set(pins) | set(patches), 'compiler inputs')
    for name, h in inputs.items():
        if name in patches:
            require(h == patches[name], 'overlay drift: '+name)
        elif not name.startswith(('P13/', 'P14/', 'P17/', 'P18/', 'P19/')):
            require(pins[name] == h, 'unexpected change: '+name)
        if live:
            require(digest(root/name) == h, 'staged input drift: '+name)
    rows = read(root, 'matrix.csv')
    trace = read(root, 'trace.csv')
    cases = {'-'.join(x) for x in product(['SS', 'SM', 'MM'], '01', MODES)}
    require(len(rows) == len(cases) and {r['case'] for r in rows} == {t['case'] for t in trace} == cases,
            'incomplete matrix')
    saved, runs = {}, set()
    for row in rows:
        case = row['case']
        team, host, mode = case.split('-')
        h = int(host)
        pair = team+'-'+mode
        first_room = row['pass'] == '1'
        wins = 3 if mode == 'returns' else 1
        require(row['result'] == 'PASS' and row['pair'] == pair and row['pass'] in ('1', '2') and
                row['host'] == 'player'+host and row['guest'] == 'player'+str(1-h) and
                row['hostClass'] == JOBS[team[h]] and row['guestClass'] == JOBS[team[1-h]] and
                row['hostFirst'] == row['guestFirst'] == str(int(first_room)) and
                row['wins'] == row['returns'] == str(wins) and int(row['starts']) == wins+1 and
                row['losses'] == row['shared'] == '1' and int(row['reconnects']) == (4 if mode == 'drop' else 0), case)
        ends = []
        for i in range(2):
            detail = [t for t in trace if t['case'] == case and t['seat'] == str(i)]
            events = lambda event: [t for t in detail if t['event'] == event]
            require(all(t['connection'] == str(i ^ h) and t['owner'] == 'player'+str(i) and
                        t['character'] == str(i+1)*32 and t['job'] == JOBS[team[i]] and
                        t['preset'] == ['build_a', 'build_b'][i] for t in detail), case+' identity')
            for column in ('tick', 'transfer', 'epoch', 'hostSeq', 'guestSeq'):
                values = [int(t[column]) for t in detail]
                require(values == sorted(values), case+' '+column)
            require(((pair, i) in saved) == (not first_room), case+' order')
            require(events('entry')[0]['saved'] == saved.get((pair,i), ''), case+' entry')
            x = str(296+48*i)
            piers = [t for t in events('Arrived') if t['map'] == 'bell_quay']
            require(len(piers) == wins and all((t['x'],t['y']) == (x,'224') for t in piers), case+' pier')
            terminal = events('terminal')
            require([t['state'] for t in terminal] == ['Failed']+['Cleared']*wins and
                    not terminal[0]['receiptKey'] and all((t['x'],t['y']) == (x,'140') for t in
                    [terminal[0]]+events('ACK')), case+' gate')
            ends.append([(t['run'], t['elapsed'], t['boss']) for t in terminal])
            start, moved, both = [float(events(e)[0]['px']) for e in ('Open','move-'+host,'move-'+str(1-h))]
            require((moved > start if h==i else moved==start) and (both > moved if h!=i or mode=='drop' else both==moved),
                    case+' move')
            require(events('sole-hit')[0]['beats'] == terminal[0]['beats'] == str(int(h!=i)), case+' sole hit')
            if mode == 'drop':
                for e in ('release-block','held-reconnect','fight-reconnect','unwritten-reconnect','unconfirmed-reconnect'):
                    require(len(events(e)) == 1, case+' '+e)
                require(events('release-block')[0]['px'] == events('held-reconnect')[0]['px'] and
                        not events('journal-blocked')[0]['receiptKey'], case+' stale input or award')
                if h == i:
                    held, blocked, returned = [events(e)[0] for e in ('held','release-block','held-reconnect')]
                    require(held['partnerX'] == blocked['partnerX'] == returned['partnerX'] and
                            float(held['px']) < float(blocked['px']) and
                            float(held['partnerX']) > float(events('Open')[0]['partnerX']), case+' release')
            require(len(events('reload')) == len(events('ACK')) == len(events('claim')) == wins, case+' settlement')
            for k, end in enumerate(terminal[1:]):
                run = end['run']
                stages = [t for t in events('stage') if t['run'] == run]
                require([int(t['step']) for t in stages] == list(range(6)) and end['swaps'] == '2' and
                        float(end['damage']) > 0 and end['boss'] == '0', case+' combat')
                require([int(t['padX']) for t in stages[3:5]] == [[620,755],[755,620]][i], case+' pads')
                initial = first_room and k == 0
                if initial:
                    saved[pair,i] = key(run,i)
                claim, ack, reload = [events(e)[k] for e in ('claim','ACK','reload')]
                require(claim['run'] == ack['run'] == run and claim['receiptKey'] == key(run,i) and
                        claim['claim'] == ('FirstWin' if initial else 'AlreadyCompleted') and not ack['receiptKey'] and
                        reload['saved'] == saved[pair,i] and reload['map'] == 'dusk_town' and
                        (reload['x'], reload['y']) == (('720','728') if initial else ('782','602')), case+' receipt')
        require(ends[0] == ends[1], case+' terminal mismatch')
        ids = [e[0] for e in ends[0]]
        require(not runs.intersection(ids) and len(set(ids))==wins+1, case+' run reuse')
        runs.update(ids)
        if live:
            journal(root/pair/row['host']/'journal', ids[1:])
    profiles(root, saved, live)
    log = (root/('play.log' if live else 'result.txt')).read_text(encoding='utf8')
    require('PASS E2 roster mismatch rejected both directions' in log and 'P19 passed=30/30' in log, 'run log')
    print(f'PASS {len(rows)} cases, {len(trace)} events, {len(runs)} battles, {len(saved)} profiles, '
          f'{sum(int(r["wins"]) for r in rows)} wins, {sum(int(r["reconnects"]) for r in rows)} reconnects')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze', help='run-... under p4-prep-p19-seats')
    args = parser.parse_args()
    output = HERE/'evidence'
    if args.freeze:
        root = (WORK/args.freeze).resolve()
        require(root.parent == WORK and root.name.startswith('run-'), 'private run required')
        validate(root, live=True)
        (root/'result.txt').write_bytes(b'\n'.join(n.encode()+b'\n'+(root/n).read_bytes()
                                                for n in ('runtime.log','build.log','play.log')))
        output.mkdir(exist_ok=True)
        for name in FILES:
            (output/name).write_bytes((root/name).read_bytes())
        (output/'manifest.sha256').write_bytes(''.join(f'{digest(output/n)}  {n}\n' for n in FILES).encode())
    pins = manifest(output/'manifest.sha256')
    require(set(pins) == set(FILES) and all(digest(output/n)==h for n,h in pins.items()), 'evidence changed')
    validate(output, live=False)
    print('evidence', digest(output/'manifest.sha256'))
