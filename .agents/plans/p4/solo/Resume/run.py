"""Offline J30: one roster shared between independent processes. Run from the project root."""
from pathlib import Path
import difflib, hashlib, os, runpy, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
NEXT = HERE.parents[1] / 'next'
WORK = HERE.parents[3] / 'tmp/p4-solo-resume'
TAPE = NEXT / 'J26/Replay/evidence/full/frames.rle.csv'
VERIFY = NEXT / 'J32/verify.py'


def pinned(p, expected):
    if hashlib.sha256(p.read_bytes()).hexdigest() != expected:
        raise ValueError(f'unexpected input: {p}')


def guide(case, src):
    # J30's 149 units do not compile IMGUI. Compare the actual text helper on the same live Campaign.
    name = 'Assets/Campaign/Runtime/Features/guide/GuideHud.cs'
    pinned(src/name, '2c686e77a1d353d1e31c3fe07212804870144d310b51735f3734c7d0c82fdc26')
    original = (src/name).read_text(encoding='utf-8')
    old = '            if (id == "bridge" || id == "clock") return "确认修复前仍能返回。";'
    new = '            if (id == "bridge" || id == "clock") return game.P.world.landmarkChoice == id ? "此处已修好，选同名项即可交付或出发。" : "确认修复前仍能返回。";'
    if original.count(old) != 1:
        raise ValueError('unexpected guide version')
    fixed = original.replace(old, new)
    target = case/'Private'/name
    target.parent.mkdir(parents=True)
    target.write_bytes(fixed.encode())
    patch = ''.join(difflib.unified_diff(original.splitlines(True), fixed.splitlines(True), 'a/'+name, 'b/'+name)).encode()
    if sys.argv[1:] == ['--record']:
        (HERE/'Guide.patch').write_bytes(patch)
    if (HERE/'Guide.patch').read_bytes() != patch:
        raise ValueError('unexpected guide patch')
    def extract(text):
        return text[text.index('        string GuidePick('):text.index('        string GuideSiteHint(')]
    both = extract(original).replace('GuidePick(', 'OriginalPick(') + extract(target.read_text(encoding='utf-8'))
    (case/'GuideMethods.cs').write_bytes(('namespace DnfPixel.Adventure { public sealed partial class M4Game { int guideOption;\n' + both + '} }\n').encode())


def main():
    pinned(VERIFY, '3ecc3f42a144d890dd6db2837c0541c1037d05198a8a70a807d01c5447e9b3b7')
    pinned(TAPE, '90cb177a05d92483c4925a60b258b5f0ec9c270803f46c83fdb5befab785ad4e')
    v = runpy.run_path(str(VERIFY))
    base, src = v['BASE'], v['SRC']
    cfg = base / 'Probe.runtimeconfig.json'
    pinned(cfg, '80e8c7b58970e8d88f9e435007d90f28f707c9012eeb1dc4d5ad57800d7476be')
    rows = v['candidate']()
    units = v['check'](base, base/'compiled.sha256', v['COMPILED'], 149)
    WORK.mkdir(exist_ok=True)
    if WORK.resolve() != WORK:
        raise ValueError('redirected scratch')
    case = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(case, flush=True)
    guide(case, src)
    for key, digest in rows.items():
        if key == 'Assets/Data/Campaign.json' or key.startswith('Assets/Resources/') and key.endswith(('.png', '.bytes')):
            out = case/'Project'/key
            out.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(src/key, out)
            pinned(out, digest)
    net = Path(shutil.which('dotnet')).resolve().parent
    compiler = max((net/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((net/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    args = ['/nologo', '/nostdlib+', '/utf8output', '/nowarn:0649,0414', '/langversion:9', '/target:exe',
            '/out:Resume.dll', '/main:DnfPixel.Adventure.Resume']
    args += [f'/r:"{dll}"' for dll in sorted(refs.glob('*.dll'))]
    args += [f'"{base / k}"' for k in units] + ['Resume.cs', 'GuideMethods.cs']
    (case / 'build.rsp').write_text('\n'.join(args), encoding='utf-8')
    shutil.copyfile(HERE/'Resume.cs', case/'Resume.cs')
    shutil.copyfile(TAPE, case/'input.csv')
    shutil.copyfile(cfg, case/'Resume.runtimeconfig.json')
    env = {**os.environ, 'DOTNET_CLI_TELEMETRY_OPTOUT':'1', 'DOTNET_NOLOGO':'1', 'TMP':str(case), 'TEMP':str(case), 'DOTNET_CLI_HOME':str(case)}
    def run(*args):
        p = subprocess.run(['dotnet', *args], cwd=case, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=45)
        with (case/'run.log').open('ab') as stream:
            stream.write(p.stdout)
        print(p.stdout.decode('utf-8', errors='replace'), end='', flush=True)
        p.check_returncode()
    run(compiler, '/noconfig', '@build.rsp')
    for phase in ['create','trail','interrupted','withdraw','won','repair','chapter1','other','chapter2','chapter3','chapter4','build','boss','ending','reload']:
        run('Resume.dll', phase)
    if rows != v['candidate']() or units != v['check'](base, base/'compiled.sha256', v['COMPILED'], 149):
        raise ValueError('upstream drift')
    for name in ('run.log','checkpoints.csv','route.csv','combat.csv','raid.csv','events.csv','guidance.csv'):
        if sys.argv[1:] == ['--record']:
            (HERE/'evidence').mkdir(exist_ok=True)
            shutil.copyfile(case/name, HERE/'evidence'/name)
        elif (case/name).read_bytes() != (HERE/'evidence'/name).read_bytes():
            raise ValueError('replay differs: ' + name)
    print('PASS 15 processes; J30 2235 files + 149 inputs verified before/after')


if __name__ == '__main__':
    main()
