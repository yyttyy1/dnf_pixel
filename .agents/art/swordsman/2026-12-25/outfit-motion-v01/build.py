"""Emit the outfit sheets. Run python -B build.py once motion-link-v01 has been generated."""
from poses import *
from itertools import islice
import json

def build():
    template=(LINK/'controller.js').read_text(encoding='utf8')
    left,right=template.split('/*MOTION_DATA*/null')
    source=(LINK/'motion.js').read_text(encoding='utf8')
    timing=json.loads(source.removeprefix(left).removesuffix(right))['frames']
    names=[*R.PARTS,*ALT.values()]
    for directory in ('parts','masks'):(OUT/directory).mkdir(exist_ok=True)
    summary=dict(cell=R.S,pivot=[128,192],ground=[128,179.5],ppu=32,columns=8,pageSize=64,
                 slots={},pages=[],cycles={'walk':1200,'run':420,'idle':sum(IDLE_HOLD)},
                 combinations={k:[ALT.get(p) if p in use else p for p in R.PARTS] for k,use in COMBOS.items()})
    frames={}
    def emit(rows,page):
        suffix=f'-{page}' if page else ''
        size=(8*256,((len(rows)+7)//8)*192)
        paths={key:f'{key}{suffix}.png' for key in COMBOS}
        summary['pages'].append(paths.copy())
        for folder in ('parts','masks'):
            paths.update({f'{folder}/{k}':f'{folder}/{k}{suffix}.png' for k in names})
        sheets={k:Image.new('L' if k.startswith('masks/') else 'RGBA',size) for k in paths}
        for i,(uid,im,path,src,a,t,d,c) in enumerate(rows):
            raw,masks=dress(im,src,a)
            loc=(256*(i%8),192*(i//8))
            assert uid not in frames
            summary['slots'][uid]=page*64+i
            if path:
                ref=R.load(path)
                if uid.startswith('i'):ref=walk.moved(ref,64,64)
                assert ref.tobytes()==im.tobytes(),uid
            clock=timing[uid]
            if d is not None:assert d==clock['ms']
            if not uid.startswith('i'):
                assert all(list(a[k])==v for k,v in clock['contacts'].items()),uid
            a.update(clock['contacts'])
            row=dict(slot=page*64+i,anchors=a,contacts=list(clock['contacts']),hold_ms=clock['ms'],dx=clock['dx'])
            if path:row.update(source=path.relative_to(ROOT).as_posix(),start_ms=t,hold_ms=d)
            else:row.update(source='../motion-link-v01/build.py:bridges',clock='motion-link-v01')
            frames[uid]=row
            for k in names:
                sheets['parts/'+k].paste(raw[k],loc)
                sheets['masks/'+k].paste(masks[k],loc)
            for k,choice in COMBOS.items():sheets[k].paste(flatten(raw,masks,choice),loc)
        for k,img in sheets.items():img.save(OUT/paths[k])
        R.write(OUT/'manifest.json',{**summary,'frames':frames})
        (OUT/'manifest.js').write_text('window.OUTFIT_MOTION='+json.dumps(summary,separators=(',',':'))+';\n','utf8')
        print(f'Wrote page {page} with {len(rows)} frames',flush=True)
    emit(list(main_poses()),0)
    it=links()
    while batch:=list(islice(it,64)):emit(batch,len(summary['pages']))
    assert set(timing)==set(frames)

if __name__=='__main__':build()
