"""Cross-check P19's frozen inputs, trace, receipts and per-party summary; archive only compact evidence."""
import argparse
import base64
from collections import Counter
import csv
from itertools import product
from pathlib import Path
from run import HERE, PREP, WORK, digest, put


def read(folder, name):
    with (folder/name).open(encoding='utf8', newline='') as file:
        return list(csv.DictReader(file))


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def evidence(folder, freeze):
    rows = read(folder, 'matrix.csv')
    trace = read(folder, 'trace.csv')
    modes = ['normal', 'rtt120', 'jitter', 'drop', 'returns']
    expected = {'-'.join(k) for k in product(['SS', 'SM', 'MM'], '01', modes)}
    check(len(rows) == len(expected) and {r['case'] for r in rows} == {t['case'] for t in trace} == expected,
          'incomplete matrix')
    encode = lambda key: base64.b64encode(key.encode()).decode()
    for row in rows:
        case = row['case']
        team, host, mode = case.split('-')
        check(row['result'] == 'PASS' and row['host'] == 'player'+host, case)
        detail = [t for t in trace if t['case'] == case]
        wins = 3 if mode == 'returns' else 1
        check((int(row['wins']), int(row['returns']), int(row['starts'])) == (wins, wins, wins+1), case)
        check(row['losses'] == row['shared'] == row['hostFirst'] == row['guestFirst'] == '1', case)
        check(int(row['reconnects']) == (3 if mode == 'drop' else 0), case)
        if freeze:
            check(len(list((folder/case/'journal').glob('*.win'))) == wins and
                  len(list((folder/case/'journal').glob('*.ack'))) == 2*wins, case+' journal')
        outcomes = []
        for seat in range(2):
            player = seat ^ int(host)
            side = ['host', 'guest'][seat]
            check(row[side+'Class'] == {'S':'swordsman','M':'summoner'}[team[player]], case+' class')
            seen = [t for t in detail if int(t['seat']) == seat]
            check(all(t['owner'] == row[side] for t in seen), case+' owner')
            for key in ['tick', 'hostSeq', 'guestSeq', 'transfer', 'epoch']:
                values = [int(t[key]) for t in seen]
                check(values == sorted(values), case+' sequence '+key)
            terminal = [t for t in seen if t['event'] == 'terminal']
            check([t['state'] for t in terminal] == ['Failed'] + ['Cleared']*wins, case+' terminal')
            check(len(set(t['run'] for t in terminal)) == wins+1 and not terminal[0]['receiptKey'], case+' run')
            outcomes.append([(t['state'], t['run'], t['elapsed'], t['boss']) for t in terminal])
            for k, end in enumerate(terminal[1:]):
                run = end['run']
                stage = [t for t in seen if t['run'] == run]
                check([int(t['step']) for t in stage if t['event'] == 'stage'] == list(range(6)), case+' phase')
                check(float(end['damage']) > 0 and end['swaps'] == '2' and end['boss'] == '0', case+' combat')
                key = f"expedition.v1.{encode(run)}.{encode(row[side])}.ending:ENDGAME_TRIAL"
                grants = [(t['claim'],t['receiptKey']) for t in stage if t['event'] == 'claim']
                check(grants == [('FirstWin' if not k else 'AlreadyCompleted',key)], case+' claim')
                check(sum(t['event']=='ACK' and not t['receiptKey'] for t in stage) == 1, case+' ACK')
            back = [t for t in seen if t['event'] == 'reload']
            check(len(back) == wins and all(t['phase'] == 'Lobby' and not t['run'] and t['map'] == 'dusk_town'
                                             for t in back), case+' town')
            if mode == 'drop':
                check(all(sum(t['event'] == e for t in seen) == 1 for e in ['fight-reconnect', 'journal-blocked',
                    'unwritten-reconnect','unconfirmed-reconnect']), case+' reconnect')
                check(not any(t['receiptKey'] for t in seen if t['event'] == 'journal-blocked'), case+' early claim')
        check(outcomes[0] == outcomes[1], case+' guest terminal')
    counts = Counter(t['event'] for t in trace)
    print('validated',len(rows),'cases;',len(trace),'events;',counts['terminal']//2,'battles;',counts['claim'],'claims')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze', help='new full matrix run folder name under .agents/tmp/p4-prep-p19')
    args = parser.parse_args()
    output = HERE/'evidence'
    if args.freeze:
        src = (WORK/args.freeze).resolve()
        check(src.parent == WORK and src.name.startswith('run-'), 'private run required')
        evidence(src, True)
        for line in (src/'inputs.sha256').read_text().splitlines():
            sha, name = line.split('  ',1)
            check(digest(src/name)==sha, name)
            if name.startswith('P1'):
                check(digest(PREP/name)==sha, 'package drift: '+name)
        files = ['matrix.csv','trace.csv','inputs.sha256']
        for item in files:
            put(output/item, src/item, digest(src/item))
        (output/'result.txt').write_bytes(b'\n'.join(n.encode()+b'\n'+(src/n).read_bytes()
            for n in ('runtime.log','build.log','play.log')))
        (output/'manifest.sha256').write_bytes(''.join(f'{digest(output/n)}  {n}\n' for n in files+['result.txt']).encode())
    for line in (output/'manifest.sha256').read_text().splitlines():
        sha, name = line.split('  ',1)
        check(digest(output/name) == sha, name)
    evidence(output, False)
    print('evidence', digest(output/'manifest.sha256'))
