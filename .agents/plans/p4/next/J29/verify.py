"""Reconcile E2 traces against on-disk v6 profiles and host records. Save only the audit, not profiles."""
import argparse
import base64
import csv
from hashlib import sha256
import io
import json
from pathlib import Path

from apply import HERE, TMP, digest

WORK = TMP / 'p4-j29'
ARCHIVE = HERE / 'evidence'
ENDING = 'ending:ENDGAME_TRIAL'
FILES = ['runtime.sha256', 'inputs.sha256', 'matrix.csv', 'trace.csv', 'checks.tsv', 'balances.csv', 'result.txt']


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def rows(root, name):
    with (root / name).open(encoding='utf8', newline='') as stream:
        return list(csv.DictReader(stream))


def record(file):
    data, checksum = file.read_bytes().rsplit(b'\n', 1)
    require(sha256(data).hexdigest().upper().encode() == checksum, file)
    return data.decode()


def key(run, player):
    def encode(v):
        return base64.b64encode(v.encode()).decode()
    return f'expedition.v1.{encode(run)}.{encode(player)}.{ENDING}'


def profile(file):
    data = json.loads(file.read_bytes())
    require(data['version'] == 6 and sha256(data['payload'].encode()).hexdigest() == data['checksum'], file)
    return json.loads(data['payload'])


def check(root, live=True):
    if live:
        require(root.resolve().parent == WORK and root.name.startswith('run-'), root)
        for name in ['runtime.sha256', 'inputs.sha256']:
            for line in (root / name).read_text().splitlines():
                code, rel = line.split('  ', 1)
                require(digest(root / rel) == code, rel)
    matrix = rows(root, 'matrix.csv')
    trace = rows(root, 'trace.csv')
    cases = {f'{team}-{host}-drop' for team in ('SS', 'SM', 'MM') for host in ('0', '1')}
    require(len(matrix) == 6 and {r['case'] for r in matrix} == cases == {r['case'] for r in trace}, 'cases')
    checks = (root / 'checks.tsv').read_text().splitlines()
    require(len(checks) == 60 and all(r.startswith(f'{i}\tPASS\t') for i, r in enumerate(checks, 1)), 'P15 baseline')
    saved, sessions = {}, set()
    balances = io.StringIO()
    writer = csv.writer(balances, lineterminator='\n')
    writer.writerow(['case', 'seat', 'host', 'owner', 'preset', 'run', 'grant', 'savedKey', 'winSHA', 'ackSHA', 'profileSHA'])
    for row in matrix:
        name = row['case']
        team, h, _ = name.split('-')
        host = int(h)
        pair = team + '-drop'
        initial = host == 1
        require(row['result'] == 'PASS' and row['host'] == 'player' + h and row['pair'] == pair and
                [int(row[x]) for x in ['losses', 'wins', 'returns', 'reconnects', 'ackRetry', 'shared',
                 'hostFirst', 'guestFirst']] == [1, 1, 1, 4, 1, 1, int(initial), int(initial)], name)
        events = [r for r in trace if r['case'] == name]
        def one(event, seat):
            match = [r for r in events if r['event'] == event and r['seat'] == str(seat)]
            require(len(match) == 1, (name, event, seat))
            return match[0]
        run = one('claim', 0)['run']
        require(run and run not in sessions and one('world-lock', host)['claim'] == 'retry', name)
        sessions.add(run)
        if live:
            journal = root / pair / row['host'] / 'journal'
            win = journal / (sha256(run.encode()).hexdigest().upper() + '.win')
            tickets = record(win).splitlines()
            require(len(tickets) == 2 and len(list(journal.glob('*.win'))) == 1 and
                    len(list(journal.glob('*.ack'))) == 2, journal)
        for seat in [0, 1]:
            player = 'player' + str(seat)
            character = str(seat + 1) * 32
            preset = ('build_a', 'build_b')[seat]
            job = 'swordsman' if team[seat] == 'S' else 'summoner'
            claim = key(run, player)
            result = 'FirstWin' if initial else 'AlreadyCompleted'
            if initial:
                saved[pair, seat] = claim
            first = saved[pair, seat]
            require(not one('journal-blocked', seat)['receiptKey'] and not one('ACK', seat)['receiptKey'] and
                    one('claim', seat)['claim'] == result and one('personal-lock', seat)['claim'] ==
                    ('Retry' if initial else 'AlreadyCompleted'), 'write ordering ' + name)
            for event in ['durable-pair', 'unwritten-reconnect', 'personal-lock', 'claim'] + (
                    ['unconfirmed-reconnect', 'ack-lock'] if seat != host else []):
                e = one(event, seat)
                require(e['owner'] == player and e['character'] == character and e['job'] == job and
                        e['receiptKey'] == claim and e['run'] == run and e['preset'] == preset, (event, name))
            reload = one('reload', seat)
            require(reload['saved'] == first and (reload['x'], reload['y']) ==
                    (('720', '728') if initial else ('782', '602')), 'return ' + name)
            if not live:
                continue
            ticket = tickets[seat]
            ack = journal / (sha256(ticket.encode()).hexdigest().upper() + '.ack')
            require(ticket.rsplit('.', 1)[0] == claim + '.' + character and record(ack) == ticket, ack)
            file = root / pair / player / 'Characters' / character / 'save.json'
            p = profile(file)
            w = p['world']
            require(p['classId'] == job and p['level'] == 50 and p['activePresetId'] == preset and
                    w['worldFlags'].count(ENDING) == 1 and w['landmarkChoice'] == 'bridge' and
                    not any(item['itemId'] == 'bell_cord' for item in p['materials']) and
                    [k for k in w['claimedWorldRewards'] if k.startswith('expedition.v1.')] == [first] and
                    len([k for k in p['processedRequests'] if k.startswith('delivery.v1.')]) == 1 and
                    p['echo']['wins'] == 0, file)
            writer.writerow([name, seat, host, player, preset, run, result, first, digest(win), digest(ack), digest(file)])
    if live:
        (root / 'balances.csv').write_bytes(balances.getvalue().encode())
        (root / 'result.txt').write_bytes(b'\n'.join((root / f'{log}.log').read_bytes().replace(b'\r', b'')
                                                   for log in ('runtime', 'build', 'play')))
    require(len(rows(root, 'balances.csv')) == 12 and len(saved) == 6, 'balance count')
    print('PASS 6 E2 rooms, 24 reconnects, 6 paired wins, 12 ACKs, 6 first wins, 6 replay-only; trace', len(trace))


def verify():
    for line in (HERE / 'evidence.sha256').read_text().splitlines():
        code, path = line.split('  ', 1)
        require(digest(HERE / path) == code, path)
    check(ARCHIVE, False)
    print('evidence', digest(HERE / 'evidence.sha256'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--freeze')
    args = parser.parse_args()
    if args.freeze:
        root = WORK / args.freeze
        check(root)
        ARCHIVE.mkdir(exist_ok=True)
        for name in FILES:
            (ARCHIVE / name).write_bytes((root / name).read_bytes())
        paths = [ARCHIVE / f for f in FILES] + sorted((HERE / 'Runtime').glob('*.cs')) + [
            HERE / f for f in ['apply.py', 'run.py', 'verify.py', 'Checks.cs', 'Checks.patch', 'P19.patch', 'base.sha256']]
        (HERE / 'evidence.sha256').write_bytes(''.join(f'{digest(p)}  {p.relative_to(HERE).as_posix()}\n'
                                                       for p in paths).encode())
    verify()
