from pathlib import Path
import runpy,sys,json
p=Path(__file__).resolve().parent
w=runpy.run_path(str(p/'walk.py'))
r=w['R']
a={}; out={}
for clip in (['start'] if '--fast' in sys.argv else ('start','walk','stop')):
    for t in range(0,350 if clip!='walk' else 450,10):
        if '--fast' in sys.argv and t>160 and t!=270: continue
        g=w['sample'](clip,t)[0]
        info=r['survey'](g)
        pairs=set((i.split(' | ')[0],j.split(' | ')[0]+j[-1]) for i,j in info['other_intersections'])
        if pairs: print(clip,t,sorted(pairs),flush=True)
        a[clip+'-'+str(t)] = dict(other_intersections=info['other_intersections'],min_z=info['sword_min_z'])
if '--fast' not in sys.argv: (p/'survey.json').write_text(json.dumps(a,indent=2)+'\n',encoding='utf-8')
print('checked',len(a),'colliding',sum(bool(v['other_intersections']) for v in a.values()))
