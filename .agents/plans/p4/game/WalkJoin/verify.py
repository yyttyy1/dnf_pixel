"""Check Summit and Walk in independent scratch areas, then compare motion traces."""
import argparse, os, runpy, sys
from pathlib import Path
from layer import HERE, WORK, GAME, SUMMIT, PINS, build, scratch, confirm, index, listing, manifest, need, read, sha, write

extended = runpy.run_path(str(GAME/'Extend15/check.py'))
v = extended['v']
v.market.WORK = WORK


def wardrobe(p,out):
    load = v.load
    def recorder(path,file):
        module = load(path,file)
        if path.name=='SkinJoin':
            compile_probe = module['compile_probe']
            def add_walk(case,sources):
                v.mirror_dependencies(p/build.RT,case,sources,False)
                fixture = case/'Actions.cs'
                src = build.once(read(fixture).decode(),'internal static bool IsHeld(InputKey _) => false;',
                    'internal static InputKey Held; internal static bool IsHeld(InputKey key) => key!=InputKey.None && key==Held;')
                src = build.once(src,'            CheckPose(blade, equipped);',
                    '            Stride(blade);\n            CheckPose(blade, equipped);')
                fixture.write_bytes(src.encode())
                compile_probe(case,sources+[HERE/'Stride.cs'])
            module['compile_probe'] = add_walk
        return module
    v.load = recorder
    try: v.mods(p,out,'wardrobe')
    finally: v.load = load


def check(layer,baseline):
    out = scratch('base-' if baseline is None else 'qa-')
    print(out,flush=True)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',
        **{k:str(out) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    p = layer/'Project'
    if baseline is None:
        before = confirm(SUMMIT,*PINS['Summit'])
    else:
        need(all(d.resolve(strict=True)==d and d.is_relative_to(WORK) for d in (baseline,layer)),layer)
        parent = manifest(GAME/'Extend15/Summit/candidate.sha256',PINS['Summit'][0])
        before = parent|manifest(layer/'delta.sha256')
        confirm(layer,sha(listing(before)),len(parent))
    wardrobe(p,out)
    if baseline is not None:
        summary = []
        for name in ('swordsman','summoner'):
            k = 'wardrobe/'+name+'.csv'
            data = read(out/k)
            need(data==read(baseline/k),name+' movement drift')
            summary.append(f'{name}: identical {len(data.splitlines())} input/motion samples {sha(data)}')
        v.market.probe(p,out,'compile')
        v.market.festival.compile_project(p,out/'links',extended['links'])
        v.market.festival.run(out/'links','run','Game.dll')
        extended['pace_check'](p,out)
        for ran,old in [('groups.json','groups.json'),('links/run.log','links.txt'),('pace/run.log','pace.txt')]:
            data = read(out/ran)
            need(data==read(GAME/'Extend15/Summit'/old),old+' changed')
            summary.append(f'{old}: identical {sha(data)}')
        write(out/'verified.txt', ('\n'.join(summary)+'\n').encode())
    need(index(p)==before,'candidate changed')
    print('PASS',out)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('walk',type=Path,nargs='?')
    parser.add_argument('baseline',type=Path,nargs='?')
    args = parser.parse_args()
    need(bool(args.walk)==bool(args.baseline),'supply both the Walk layer and the baseline run path')
    check(args.walk.absolute() if args.walk else SUMMIT,args.baseline.absolute() if args.baseline else None)
