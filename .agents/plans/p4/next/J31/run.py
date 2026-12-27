"""Replay J31 with the frozen J30 probe sources. All generated state stays in a new scratch child."""
import hashlib, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
J30 = HERE.parent / 'J30'
WORK = HERE.parents[3] / 'tmp' / 'p4-j31'
SRC = WORK.parent / 'p4-j30'
PIN = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
COMPILED = '7eeb8ea46853eb0227b3923f0ba33e338dc794398fbe5b3f12a42cecf9edc0ba'

def need(ok, msg):
    if not ok: raise ValueError(msg)

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def text(path): return path.read_text(encoding='utf-8-sig')
def write(path, s): path.write_bytes(s.encode())

def check(root, file, pin, count, exact=False):
    need(sha(file) == pin, file)
    rows = {k:h for h,k in (line.split('  ',1) for line in text(file).splitlines())}
    need(len(rows) == count, file)
    if exact: need({p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()} == rows.keys(), root)
    for k,h in rows.items(): need(sha(root/k) == h, k)
    return rows

def frozen():
    check(SRC/'Project', SRC/'candidate.sha256', PIN, 2235, True)
    rows = check(SRC, SRC/'compiled.sha256', COMPILED, 149)
    need(sha(J30/'Probe.cs') == rows['J30Probe.cs'] and sha(J30/'probe.py') ==
         '46f04b5c52b2aeec6fd1d2bf683fdd6942e660fca1578edb1b51b3559f2fc42a', 'J30 driver drift')
    return rows

def lobby():
    # Reuse probe.py's rendering stubs and Probe.cs lobby, character, menu and travel drivers.
    # Substitute only in a private test driver, never the 0.9-J30 runtime.
    s = text(J30/'Probe.cs')
    def cut(start, end, insert=''):
        nonlocal s
        a = s.index('            '+start)
        s = s[:a] + insert + s[s.index('            '+end,a):]
    cut('static void Solo(', 'readonly M4Game[]')
    cut('void Tick()', 'void Wait(')
    cut('void Trace(', 'string[] Connect()')
    cut('    Check(Hub.Starts==1', 'void Exit()', '            }\n')
    s = s[:s.index('            void VerifySaved()')]+'        }\n    }\n}\n'
    s = s.replace('sealed class Loopback', 'sealed partial class Loopback')
    s = s.replace('Loopback.Run()', 'Loopback.Matrix()')
    s = s.replace('job,preset);', 'job,preset);\n                profile.materials.Add(new MaterialStack { itemId="bell_cord", quantity=1 });')
    s = s.replace('Open(team+i,', 'Open(folder+i,')
    s = s.replace('((ExpeditionHall)pair[host].expedition).Port.ToString()',
                  'Route(((ExpeditionHall)pair[host].expedition).Port).ToString()')
    return s

def compile_probe(case, rows):
    for name in ('Resources','Data'):
        sub = Path('Project/Assets')/name
        shutil.copytree(SRC/sub, case/sub)
    write(case/'Lobby.cs', lobby())
    sdk, parent = subprocess.check_output(['dotnet','--list-sdks'],text=True).splitlines()[-1].split(' [')
    sdk = Path(parent[:-1])/sdk
    refs = sorted((sdk.parents[1]/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))[-1]
    args = ['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe',
            '/out:Probe.dll','/main:DnfPixel.Adventure.J30Probe']
    args += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))]
    args += [f'"{SRC/p}"' for p in rows if p!='J30Probe.cs']
    args += ['Lobby.cs',f'"{HERE / "Matrix.cs"}"',f'"{HERE / "Delay.cs"}"']
    write(case/'probe.rsp','\n'.join(args)+'\n')
    write(case/'Probe.runtimeconfig.json','{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}')
    subprocess.run(['dotnet',sdk/'Roslyn/bincore/csc.dll','@probe.rsp'],cwd=case,check=True)

def run():
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve() == WORK and SRC.resolve() == SRC, 'redirected scratch')
    case = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(case, flush=True)
    compile_probe(case, frozen())
    subprocess.run(['dotnet','Probe.dll',*sys.argv[1:]],cwd=case,check=True,timeout=280)
    if not sys.argv[1:]:
        frozen()
        from verify import validate
        validate(case)

if __name__ == '__main__': run()
