"""Offline art export and independent text/target/PNG verification."""
import json
from pathlib import Path
from PIL import Image, ImageChops
from plates import BASE, ROOT, SPEC, SKIN, KIT, I1, Plate, P, FONTS, items, coverage, digest
from scenes import scenes
from reward import drops, strip, reward


def emit(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def short(path): return path.relative_to(BASE).as_posix()


def layers(p,composite):
    pieces={}
    verify=Image.new('RGBA',composite.size)
    for part,im in p.parts.items():
        if part!='type':
            # Save artwork at the native 640x360 art pixel scale only if lossless.
            small=im.resize((640,360),Image.Resampling.NEAREST)
            assert im.tobytes()==small.resize(im.size,Image.Resampling.NEAREST).tobytes(),part
            import hashlib
            key=hashlib.sha256(small.tobytes()).hexdigest()[:12]
            path=BASE/'layers'/f'{part}-{key}.png'
            pieces[part]=short(path)
            small.save(path)
            with Image.open(path) as sprite:
                assert sprite.mode=='RGBA'
                verify.alpha_composite(sprite.resize(im.size,Image.Resampling.NEAREST))
        else: verify.alpha_composite(im)
    assert not ImageChops.difference(verify,composite).getbbox(alpha_only=False)
    return pieces


def extras(size):
    rows=[r for r in drops if r['Guarantee']=='0']
    for r in rows:
        p=Plate(size)
        if r['Room']=='1': strip(p,r['Entry'])
        else: reward(p,int(r['Room']),'first',r['Entry'])
        p.validate()
    return len(rows)


def main():
    for d in ('checks','layers','preview','layout'):
        (BASE/d).mkdir(exist_ok=True)
    pages={}
    chars=set()
    used=set()
    report={'checks':[], 'ui':SKIN['version']}
    for size in SPEC['windows']:
        native=size==SPEC['view']
        runs=targets=places=0
        for key,label,paint,args in scenes():
            p=Plate(size)
            paint(p,*args)
            p.validate()
            art=p.composite()
            assert art.getbbox() and art.getextrema()[3]==(0,255)
            if native:
                path=BASE/'preview'/f'{key}.png'
                art.save(path)
                metadata={'id':key,'title':label,'preview':short(path),'layers':layers(p,art),
                          'nineSlice':p.cuts,'icons':p.icons,'targets':p.targets,'type':p.regions}
                emit(BASE/'layout'/f'{key}.json',metadata)
                pages[key]=label
                for t in p.regions: chars.update(t['text'])
                for icon in p.icons: used.update(filter(None,[icon['key'],icon['frame']]))
            runs+=len(p.regions)
            targets+=len(p.targets)
            places+=len(p.icons)
            if key in ['storage','workshop','full-4','cap','first','gate','blocked','upgraded','trade']:
                p.screen.alpha_composite(art,p.origin)
                if not native:
                    p.screen.convert('RGB').save(BASE/'checks'/f'{key}-{size[0]}x{size[1]}.png')
        report['checks'].append(dict(window=size,offset=p.origin,view=art.size,layouts=len(pages),text=runs,
                                     targets=targets,slots=places,extraDrops=extras(size)))
    report['glyphs']=len(chars)
    report['fonts']=[coverage(Path(FONTS)/file,0,sorted(chars)) for file in ('msyh.ttc','msyhbd.ttc')]
    assert not any(d['missing'] for d in report['fonts'])
    report['icons']=sorted(used)
    assert set(items).issubset(used),set(items)-used
    sources=[ROOT/'Config'/f'{table}.csv' for table in ('Item','Recipe','Enhancement','DropTable','Modifier','CharacterProgression','DungeonRoom')]
    sources += [ROOT/'Assets/Scripts'/f'{file}.cs' for file in ('Adventure/M2AdventureHud','Adventure/M3TownHud',
        'Progression/ProgressionService','Progression/AdventureSession','Progression/CombatBuildFactory')]
    sources += [KIT/'ui.json',KIT/'CONTRACT.md',*sorted((KIT/'png').glob('*.png')),*sorted((KIT/'source').glob('*.py'))]
    sources += [I1/f'{k}.png' for k in sorted(used)]
    report['inputs']={s.relative_to(ROOT).as_posix():digest(s) for s in sources}
    emit(BASE/'checks/report.json',report)
    emit(BASE/'index.json',pages)
    print(report['checks'])


if __name__=='__main__': main()
