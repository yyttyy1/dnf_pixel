"""Rebuild, compile and replay P109 without Unity, a Player or a live profile."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from wire import HERE, TMP, RT, apply, need

PREP = HERE.parent
P80 = TMP / 'p4-prep-p80/build-ad63cws_'
WORK = TMP / 'p4-prep-p109'
PIN = {
    TMP/'p4-j30/candidate.sha256': 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c',
    P80/'candidate.sha256': 'db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0',
    P80/'compile.rsp': '48c955e09b65af7d3431bb9edfbe5cef781a7add0e4d532e03ae1937b616034b',
    PREP/'P80/modes.sha256': '8aafd19252c639f32f9a82e91bb56a556bb77f172b17bdf4ec4e24f96eccdf88',
    PREP/'P80/modes.py': '0127cab75aedde35e827d52daccf9eb24d1981e16f5a7eb26680b0763c5874c3',
    PREP/'P94/wire.py': '5ba5021779d0e7b0b688fa8521203d6f27e77a8d6378b5de0bac23a133be9ea2',
    PREP/'P94/Runtime/ManaRules.cs': '7979fd0529d57c87bfc04f4b31f88732c1a9d78d31af25f4f9997ec0c9642e07',
    PREP/'P82/Check.cs': 'a2da1401754487cdc89be4f034067499662c6e4b7b80f6414c715529d71d4dba',
    PREP/'P13/Checks/RaidPilot.cs': 'c6c33d4e65600a5f77dfd3493cce7cd7155c39b1a9d330343e9470ba0ad543c8',
    PREP/'P16/Checks/RaidProfiles.cs': 'f41fe8c75b1fc256e9fda9c4e3887cb0db00e2a80dadbcdacc75e60fc2bfdc57',
}
JOINT = {
    PREP/'P107/wire.py':'7cf0d67b86767b4b6776a183f24bd86f183d21d11cbbc3b72016004bb20a3315',
    PREP/'P107/Runtime/ExpeditionMana.cs':'b5d1679bed93948edfc71f1e7b0b8c017543de39cee79bd671400d6526f4525a',
    PREP/'P107/Runtime/ExpeditionMana.cs.meta':'ad2f4e498dee654f3c1acb48cf5dbafebb8235a95285f6e5234dc80bb3d6df12',
}


def digest(p): return sha256(p.read_bytes()).hexdigest()
def manifest(rows): return ''.join(f'{h}  {n}\n' for n, h in sorted(rows.items())).encode()
def listing(p): return {s[66:]:s[:64] for s in p.read_text('utf8').splitlines()}
def snapshot(root): return {f.relative_to(root).as_posix():digest(f) for f in (root/RT).rglob('*.cs*')}


def assemble(root, peer):
    pins = {**PIN, **(JOINT if peer else {})}
    for f,h in pins.items(): need(digest(f) == h, f)
    rows = {p.relative_to(TMP.parent).as_posix():h for p,h in pins.items()}
    for name,h in listing(P80/'candidate.sha256').items():
        if name != 'Assets/Data/Campaign.json' and not (name.startswith(('Assets/Campaign/Runtime/',
                'Assets/Scripts/Characters/')) and name.endswith(('.cs','.cs.meta'))): continue
        f = root/name
        f.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(P80/'Project'/name, f)
        need(digest(f)==h, name)
        rows['P80/'+name] = h
    modes = run_path(str(PREP/'P80/modes.py'))['apply'](root)
    need({p.relative_to(root).as_posix():digest(p) for p in modes} == listing(PREP/'P80/modes.sha256'), 'modes drift')
    for package in (['P94','P107'] if peer else ['P94']):
        script = PREP/package/'wire.py'
        rows[script.relative_to(TMP.parent).as_posix()] = digest(script)
        run_path(str(script))['apply'](root)
    upstream = snapshot(root)
    rows['upstream-runtime'] = sha256(manifest(upstream)).hexdigest()
    (root/'inputs.sha256').write_bytes(manifest(rows))

    def reject(undo=False):
        before = snapshot(root)
        try: apply(root, undo=undo)
        except ValueError: pass
        else: raise ValueError('accepted a conflict')
        need(before == snapshot(root), 'conflict mutated files')

    last = root/RT/'Features/finale/HomecomingHud.cs'
    old = last.read_bytes()
    last.write_bytes(old.replace('额外技能槽停用'.encode(), b'conflict'))
    reject()
    last.write_bytes(old)
    changes = apply(root)
    reject()
    added = root/RT/'SoloTrial/SoloOrders.cs'
    old = added.read_bytes()
    added.write_bytes(old+b'// local edits')
    reject(True)
    added.write_bytes(old)
    actual = snapshot(root)
    changed = {p.relative_to(root).as_posix():digest(p) for p in changes}
    need(changed == {k:v for k,v in actual.items() if upstream.get(k)!=v} and len(changed)==6, 'unexpected source changes')
    (root/'changes.sha256').write_bytes(manifest(changed))
    return upstream


def compile_all(root, record):
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
    env = dict(os.environ, TEMP=str(root), TMP=str(root), DOTNET_CLI_HOME=str(root), DOTNET_NOLOGO='1')
    def run(label, *args):
        r = subprocess.run(['dotnet',*args], cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=55)
        (root/(label+'.log')).write_bytes(r.stdout)
        text = r.stdout.decode('utf-8-sig',errors='replace').replace('\r','')
        if r.returncode or 'build' not in label: print(text, flush=True)
        r.check_returncode()
        return text

    def build(label, args):
        (root/'build.rsp').write_text('\n'.join(args),encoding='utf-8-sig')
        log = run(label+'-build',csc,'/noconfig','@build.rsp')
        record.append(f'{label}: C# 9 PASS, {log.count("CS0169")} CS0169')

    campaign = sorted((root/RT).rglob('*.cs'))
    quote = lambda files: [f'"{p.as_posix()}"' for p in files]
    args = [s for s in (P80/'compile.rsp').read_text('utf-8-sig').splitlines() if not s.endswith('.cs"')]
    build('development', args + ['-define:P109_SOLO_ORDERS','-define:P94_LIGHT'] + quote(campaign))
    record.append(f'Campaign: {len(campaign)} sources, P109_SOLO_ORDERS + P94_LIGHT')
    print('Campaign:',len(campaign),'sources',flush=True)
    hud=(root/RT/'Adventure/SoloAbilityHud.cs').read_text('utf8')
    (root/'Recorded.cs').write_text(hud.replace('public sealed partial class M4Game','internal sealed partial class Recorded'),encoding='utf8')
    files = sorted((root/'Assets').rglob('*.cs')) + [root/'Recorded.cs', PREP/'P13/Checks/RaidPilot.cs',
             PREP/'P16/Checks/RaidProfiles.cs', PREP/'P82/Check.cs']
    common = ['/utf8output','/nologo','/nostdlib+','/nowarn:0649,0414','/langversion:9','/target:exe','/out:Check.dll']
    common += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))] + quote(files)
    cfg = {'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (root/'Check.runtimeconfig.json').write_text(json.dumps(cfg),encoding='utf8')
    build('disabled', common)
    record.append(run('disabled','Check.dll').strip())
    for f in ['matrix.csv','hud.txt']:
        need(digest(root/f)==digest(PREP/'P82'/f), 'disabled drift: '+f)
    for policy in ['original','light']:
        flags = ['/define:P109_SOLO_ORDERS','/main:SoloReplay'] + (['/define:P94_LIGHT'] if policy=='light' else [])
        build(policy,common+flags+quote([HERE/'Check.cs']))
        record.append(run(policy,'Check.dll').strip())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',action='store_true')
    parser.add_argument('--p107',action='store_true')
    args=parser.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK, WORK)
    root=Path(tempfile.mkdtemp(prefix='run-',dir=WORK))/'Project'
    root.mkdir()
    print(root,flush=True)
    upstream=assemble(root,args.p107)
    results=['PASS Private P80 modes + P94' + (' + P107' if args.p107 else ''),
             'PASS Missing anchor / duplicate install / locally modified remove all refused without mutation']
    compile_all(root,results)
    apply(root,undo=True)
    need(snapshot(root)==upstream,'rollback mismatch')
    results.append(f'PASS Rollback: {len(upstream)} upstream runtime files identical')
    (root/'results.txt').write_bytes(('\n'.join(results)+'\n').encode())
    outputs=['inputs.sha256','changes.sha256','results.txt','original.csv','light.csv','original-hud.txt','light-hud.txt']
    source=[HERE/'check.py',HERE/'Check.cs',HERE/'wire.py',*sorted((HERE/'Runtime').glob('*.cs*'))]
    evidence={n:digest(root/n) for n in outputs}
    evidence.update({p.relative_to(HERE).as_posix():digest(p) for p in source})
    (root/'evidence.sha256').write_bytes(manifest(evidence))
    dest=HERE/'with-p107' if args.p107 else HERE
    if args.record: dest.mkdir(exist_ok=True)
    for name in outputs+['evidence.sha256']:
        if args.record: shutil.copyfile(root/name,dest/name)
        else: need(digest(root/name)==digest(dest/name),name)
    print('P109 PASS',digest(root/'evidence.sha256'))


if __name__=='__main__': main()
