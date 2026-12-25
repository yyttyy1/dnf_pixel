"""Candidate practice stop before C3-04; rerun actual growth walks and isolated combat."""
import csv, json, os, runpy, subprocess, tempfile, argparse
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
M4=HERE.parent

def evaluate():
    growth=runpy.run_path(str(M4/'balance-growth/verify.py'))
    campaign=growth['Campaign']()
    stops=[]; output=[]
    paths=growth['rows'](M4/'balance-growth/paths.csv')
    assert len({(a['route'],a['branches'],a['sideMask']) for a in paths})==len(paths)==384
    for row in paths:
        mask=row['sideMask']
        walk=growth['Walk'](campaign,row['route'],row['branches'],{i for i,b in enumerate(mask,1) if b=='1'}).play()
        before=walk.summarize()
        assert row['emptyChoiceBands']=='|'.join(map(str,before['emptyBands'])) and int(row['longestChoiceGap'])==before['longestChoiceLevelGap']
        assert (60 in before['emptyBands'])==(mask[1]=='0')
        gate,=[g for g in walk.gates if g['node']=='C3-04']
        idx,=[i for i,a in enumerate(walk.grants) if a['event']=='claim:rift_record']
        assert walk.grants[idx]['xp']==gate['xp'] and walk.grants[idx+1]['event']=='clear:C3-04'
        stops.append(dict(node=gate['node'],level=gate['level'],claims=[k for a in walk.grants[:idx+1] for k in a['keys']],
                          skills=[k for k,u in walk.learned.items() if u['awardTotal']<=gate['xp']]))
        assert len(stops[-1]['skills'])==6 and gate['level'] in (58,59)
        # Offered activity only. Skipping leaves the original set of choices intact.
        at=next(i for i,b in enumerate(walk.beats) if b['level']>gate['level'])
        walk.beats.insert(at,dict(level=gate['level'],point='before:C3-04',id='tide_practice',kind='activity'))
        after=walk.summarize()
        for k in ('actions','gates','closed','trials','realFights','nominalEndXP','unspent','equipmentWithoutOptional','learned'):
            assert before[k]==after[k]
        assert not after['emptyBands'] and after['trials']['xp']==int(row['creditedXp'])==76433
        assert after['realFights']==int(row['fights']) and walk.gross==int(row['nominalXp'])
        output.append(dict(route=row['route'],branches=row['branches'],sideMask=mask,level=gate['level'],xp=gate['xp'],
            before=int(bool(before['bands']['60']['actionable'])),after=int(bool(after['bands']['60']['actionable'])),
            beforeLongest=before['longestChoiceLevelGap'],afterLongest=after['longestChoiceLevelGap'],
            requiredFights=after['realFights'],finalXp=after['trials']['xp']))
    return stops, output, growth['csv_text'](output)

def run():
    if not __debug__: raise ValueError('Assertions required')
    cli=argparse.ArgumentParser();mode=cli.add_mutually_exclusive_group()
    mode.add_argument('--write',action='store_true');mode.add_argument('--play',action='store_true');args=cli.parse_args()
    stops, rows, matrix=evaluate()
    with tempfile.TemporaryDirectory(prefix='run-',dir=HERE) as temp:
        tree=Path(temp).resolve()
        assert tree.parent==HERE
        stamp=runpy.run_path(str(M4/'journey/verify.py'))['assemble'](tree)
        assert stamp==json.loads((M4/'journey/report.json').read_text(encoding='utf-8-sig'))['inputsSha256']
        (tree/'stops.json').write_text(json.dumps(stops),encoding='utf8')
        subprocess.run(['pwsh','-NoProfile','-File',str(HERE/'run.ps1'),'-Tree',str(tree)]+(['-Play'] if args.play else []),
            cwd=HERE,env=dict(os.environ,TEMP=temp,TMP=temp,TMPDIR=temp),check=True)
        if args.play:return
        score=json.loads((tree/'score.json').read_text(encoding='utf8'))
    assert score['stops']==384 and score['rounds']==1920
    report=dict(inputsSha256=stamp,levels=Counter(r['level'] for r in rows),coverage={k:sum(r[k] for r in rows) for k in ('before','after')},
        worstGap={k:max(r[k] for r in rows) for k in ('beforeLongest','afterLongest')},
        improvedGap=sum(r['afterLongest']<r['beforeLongest'] for r in rows),drills=score)
    for name,text in [('paths.csv',matrix),('report.json',json.dumps(report,indent=2)+'\n')]:
        f=HERE/name
        if args.write:f.write_text(text,encoding='utf8',newline='\n')
        else:assert f.read_text(encoding='utf8')==text,name
    print('PASS',report)
if __name__=='__main__':run()
