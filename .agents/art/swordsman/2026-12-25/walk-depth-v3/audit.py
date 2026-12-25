"""Independent re-projection. Never score a boot against a newly selected target each tick."""
from pathlib import Path
from math import dist,hypot
import csv,json,hashlib,itertools

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'AGENTS.md').is_file())
routes=json.loads((OUT/'samples.json').read_text())
ref=json.loads((OUT.parent/'walk-v3'/'samples.json').read_text())
poses={p['t_ms']:p for p in ref['samples'] if p['clip']=='walk'}


def absolute(p):
    x,y,h=p['feet'][p['support']]
    return (p['root'][0]+p['scale']*x*p['face'],p['root'][1]+p['scale']*(y-h))


def fixed(p):
    phase=int(p['raw_ms']//110)%4*110
    side='R' if phase<220 else 'L'
    x,y=poses[phase]['evaluated_px']['heel.'+side]
    return (p['root'][0]+p['scale']*(x-128)*p['face'],p['root'][1]+p['scale']*(y-179.5))


def snap(p):return tuple(map(round,p))


def measure():
    score={}
    with (OUT/'controller.csv').open() as f:
        for (scene,name),group in itertools.groupby(csv.DictReader(f),lambda v:(v['scene'],v['route'])):
            key=scene+':'+name
            rows=list(group); seq=routes[key]
            assert len(seq)==len(rows)
            holds=0; reanchors=0; steps=0
            raw=phase_jump=drift=quant=origin_snap=mismatch=0.
            old=oldStep=plant=None
            for r,p in zip(rows,seq):
                root=(float(r['x']),float(r['y_screen']))
                assert tuple(p['root'])==root and p['face']==int(r['facing'])
                assert p['feet'][p['support']][2]<1e-7
                if p['state']=='walk':
                    v=(int(p['raw_ms']//110),p['face'])
                    if old!=v: old=v;anchor=fixed(p)
                    raw=max(raw,dist(anchor,fixed(p)))
                    k=(int(p['raw_ms']//220),p['face'])
                    if oldStep!=k: oldStep=k; heel=fixed(p)
                    phase_jump=max(phase_jump,dist(heel,fixed(p)))
                else: old=oldStep=None
                frozen=r['blocked']=='1'
                if 'prev' in locals():
                    if frozen: assert p['feet']==prev['feet'] and p['phase_ms']==prev['phase_ms']
                    if p['root']==prev['root']:
                        assert p['distance_steps']==prev['distance_steps']
                        if r['input_depth']!='0' or r['input_x']!='0': holds+=1
                    else: assert p['state']=='walk'
                # A replan keeps the load side. Face mirror relabels L and R.
                slot=(1 if p['support']=='R' else -1)*p['face']
                if plant is None or slot!=last_slot:
                    plant=absolute(p);steps+=1
                    snap0=snap(plant)
                    first=tuple(round(q)+round(a-q) for a,q in zip(plant,root))
                elif 'prev' in locals() and prev['step']!=p['step']:
                    reanchors+=1
                pt=absolute(p)
                drift=max(drift,dist(plant,pt))
                quant=max(quant,dist(snap0,snap(pt)))
                mismatch=max(mismatch,dist(pt,snap(pt)))
                origin_snap=max(origin_snap,dist(first,tuple(round(q)+round(a-q) for a,q in zip(pt,root))))
                last_slot=slot;prev=p
            del prev
            assert seq[-1]['state']=='idle' and drift<1e-6 and quant==0
            start=seq[0];end=seq[-1]
            for side in ('L','R'): assert dist(start['feet'][side],end['feet'][side])<1e-5
            score[key]=dict(samples=len(seq),contacts=steps,blocked_ticks=holds,replans_same_foot=reanchors,
                            static_hold_px=raw,static_heel_over_two_holds_px=phase_jump,
                            continuous_px=drift,one_snap_px=quant,two_snaps_px=origin_snap,quant_position_px=mismatch)
    # LUT seam is closed by periodic sampling. Verify interpolation at the wrap with known speed
    # and reconstruct support travel between all adjacent samples that carry the same foot.
    lut_err=0.;pairs=0;wraps=0
    # Offsets from *existing* static frame under each boot. For a two-bone lower-layer
    # solver only: moving a whole static cutout by either delta would move the head.
    with (OUT/'compensation.csv').open() as f, (OUT/'offsets.csv').open('w',newline='') as target:
        w=csv.writer(target)
        w.writerow('scene axis phase_ms frame support R_dx R_dy L_dx L_dy'.split())
        for k,group in itertools.groupby(csv.DictReader(f),lambda v:(v['scene'],v['axis'])):
            group=list(group)
            assert [int(v['phase_ms']) for v in group]==list(range(0,440,10))
            for row in group:
                record=[*k,row['phase_ms'],row['frame'],row['support']]
                src=poses[int(row['frame'])*110]['evaluated_px']
                for side in ('R','L'):
                    x,y=[(8*a+3*b)/11 for a,b in zip(src['heel.'+side],src['ball.'+side])]
                    record.extend([round(float(row[side+'_x'])-x+128,5),
                                   round(float(row[side+'_y'])-float(row[side+'_lift'])-y+179.5,5)])
                w.writerow(record)
            for a,b in zip(group,group[1:]+group[:1]):
                if a['support']!=b['support']:continue
                pairs+=1; wraps+=int(b['phase_ms']=='0')
                s=a['support']
                assert float(a[s+'_lift'])==0 and float(b[s+'_lift'])==0
                d=[(float(b[s+'_'+axis])-float(a[s+'_'+axis]))*float(a['scale']) + float(a['v'+axis+'_px_s'])*.01/float(a['rate']) for axis in 'xy']
                lut_err=max(lut_err,hypot(*d))
    assert lut_err<1e-4 and wraps==10
    hashes={}
    for path in ['Config/Animation.csv','Assets/Data/CombatConfig.json','Assets/Scripts/Adventure/CombatSliceView.cs',
                 'Assets/Scripts/Adventure/M3TownGame.cs','Assets/Scripts/Combat/BattleSimulation.cs',
                 'Assets/Scripts/World/WorldService.cs','.agents/art/swordsman/2026-12-25/walk-v3/walk.py',
                 '.agents/art/swordsman/2026-12-25/walk-v3/samples.json']:
        hashes[path]=hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
    report=dict(by_route=score,LUT=dict(adjacent_same_contact=pairs,wraps=wraps,error_px=lut_err),source_sha256=hashes)
    (OUT/'errors.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Max:', {k:max(d[k] for d in score.values()) for k in next(iter(score.values()))})
    print('LUT:',report['LUT'])


if __name__=='__main__':measure()
