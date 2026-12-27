"""Compare the paired runs, including the current and backup payloads after renewed trading."""
import csv, hashlib, json, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[3]/'tmp/p4-echofive'
EVIDENCE=HERE/'evidence'
ENDING='ending:ENDGAME_TRIAL'
WIRE_ERROR='市场轮次、货架或订单数量异常'
GATE_ERROR='山门未开放，请核对主线交付。'


def read(file):return list(csv.DictReader(file.read_text(encoding='utf8').splitlines()))
def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()


def write(file, rows):
    with file.open('w',encoding='utf8',newline='') as out:
        csvfile=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        csvfile.writeheader()
        csvfile.writerows(rows)


def payload(case, backup=False):
    f,=(case/'mock').rglob('save.json.bak' if backup else 'save.json')
    envelope=json.loads(f.read_bytes())
    assert envelope['version']==7
    return json.loads(envelope['payload'])


def audit(dest, publish=False):
    assert __debug__ and dest.resolve()==dest and dest.parent==OUT and dest.name.startswith('replay-')
    src=json.loads((dest/'sources.json').read_bytes())
    assert len(src['original'])==255 and src['original'].keys()==src['fixed'].keys()
    assert [k for k in src['original'] if src['original'][k]!=src['fixed'][k]]==['RaidBuildWire.cs']
    assert src['original']['Boundary.cs']==sha(HERE/'Boundary.cs')
    states=[]; summary=[]; rooms=[]; events=[]; logs=[]; raw=[]
    def collect(case,mode):
        log=(case/(mode+'.txt')).read_text(encoding='utf8').splitlines()
        assert log[-1].startswith('PASS ') and log[-1].endswith('System.Net=0')
        logs.append(log[-1])
        for rows,kind in ((rooms,'rooms'),(events,'events')):
            rows.extend(dict(case=case.name,**row) for row in read(case/f'{mode}-{kind}.csv'))
        raw.extend(f for f in case.glob(mode+'-*') if f.is_file())
        raw.extend([case/(mode+'.txt'),case/'state.csv'])
    for w in (0,2,3,4):
        seed=dest/f'seed-{w}'
        collect(seed,'seed')
        live=read(seed/'state.csv');states.extend(live)
        ref=live[-1];assert ref['step']=='seed' and int(ref['echo'])==w
        results={}
        for v in ('original','fixed'):
            case=dest/f'{v}-{w}';refused=v=='original' and w>=3
            for mode in ('gate','restart'): collect(case,mode)
            rows=read(case/'state.csv');states.extend(rows)
            expected=['town']+(['refused'] if refused else ['admitted','victory','ending'])+['reopen']
            expected+=['mail-claimed'] if w else []
            assert [x['step'] for x in rows]==expected+['cancel-and-buy','trade-reopen']
            for x in rows:
                assert x['wireSha']==ref['wireSha'] and x['ready']=='True' and x['echo']==str(w)
                if x['step'] in ['town','refused','admitted','victory','ending','reopen']:
                    assert all(x[k]==ref[k] for k in ['marketSha','ore','gold','round','orders','mails','bought','revision'])
                    if refused or x['step'] not in ['ending','reopen']:
                        assert x['saveSha']==ref['saveSha'] and x['backupSha']==ref['backupSha']
            idx={x['step']:x for x in rows};gate=rows[1];reopen=idx['reopen'];after=rows[-1]
            assert gate['wire']==(WIRE_ERROR if refused else 'OK')
            assert gate['verdict']==(GATE_ERROR if refused else 'admitted')
            assert gate['map']=='bell_quay' and int(gate['active'])==int(not refused)
            assert reopen['map']=='dusk_town' and reopen['active']=='0' and reopen['ended']==str(not refused)
            assert reopen['saveSha']==rows[rows.index(reopen)-1]['saveSha'] and after['saveSha']==rows[-2]['saveSha']
            battles=read(case/'gate-rooms.csv')
            assert len(battles)==int(not refused)
            if battles:
                assert battles[0]['phase2']=='63' and battles[0]['result']=='win'
                assert reopen['saveSha']!=ref['saveSha'] and reopen['backupSha']==ref['saveSha']
            results[v]=idx
            summary.append(dict(wins=w,version=v,market=ref['round'],projection=w//3,wire=gate['wire'],gate=gate['verdict'],
                                active=gate['active'],ticks=battles[0]['ticks'] if battles else '',ended=reopen['ended'],
                                gold=reopen['gold'],postGold=after['gold'],marketSha=reopen['marketSha'],postMarketSha=after['marketSha']))
        for step in results['original'].keys() & results['fixed'].keys():
            a,b=(results[v][step] for v in ('original','fixed'))
            assert all(a[k]==b[k] for k in ['marketSha','wireSha','ore','gold','revision','orders','mails','unclaimed'])
            if w<3: assert a['saveSha']==b['saveSha'] and a['backupSha']==b['backupSha']
        for backup in (False,True):
            a,b=(payload(dest/f'{v}-{w}',backup) for v in ('original','fixed'))
            if w>=3:
                assert ENDING not in a['world']['worldFlags']
                a['world']['worldFlags'].append(ENDING)
            assert a==b,(w,backup)
    assert len(logs)==20 and len(rooms)==26 and all(x['result']=='win' for x in rooms)
    for name,rows in [('summary',summary),('state',states),('rooms',rooms),('events',events)]:write(dest/(name+'.csv'),rows)
    (dest/'processes.txt').write_bytes(('\n'.join(logs)+'\n').encode())
    raw.append(dest/'sources.json')
    (dest/'raw.sha256').write_bytes(''.join(f'{sha(f)}  {f.relative_to(dest).as_posix()}\n' for f in sorted(set(raw))).encode())
    names=['summary.csv','state.csv','rooms.csv','events.csv','processes.txt','raw.sha256']
    if publish:
        EVIDENCE.mkdir(exist_ok=False)
        for name in names:(EVIDENCE/name).write_bytes((dest/name).read_bytes())
    if EVIDENCE.is_dir():
        # New characters have fresh per-save data, so compare the runs' visible results and market hashes.
        for name in ['summary.csv','rooms.csv','events.csv','processes.txt']:
            assert (EVIDENCE/name).read_text(encoding='utf8')==(dest/name).read_text(encoding='utf8'),name
    print('PASS 8 paired cases, 6 clears, 2 expected refusals, 8 process restarts, identical market transactions',dest)


if __name__=='__main__':
    if not __debug__ or len(sys.argv) not in (2,3) or (len(sys.argv)==3 and sys.argv[2]!='--archive'):
        raise SystemExit('Usage: python -B -X utf8 check.py replay-NAME [--archive]')
    audit(OUT/sys.argv[1],len(sys.argv)==3)
