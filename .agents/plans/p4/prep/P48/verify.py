"""C# 9 headless rules, fixed-input replay and J26 integration compilation."""
from pathlib import Path
import hashlib, json, os, runpy, shutil, subprocess, sys, tempfile

HERE=Path(__file__).resolve().parent
PREP=HERE.parent
TMP=HERE.parents[3]/'tmp'
OUT=TMP/'p4-prep-p48'
BASE=TMP/'p4-j26'
PIN='e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
sdk=Path(os.environ['ProgramFiles'])/'dotnet'
compiler=max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
refs=max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
engine=Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
sha=lambda b: hashlib.sha256(b).hexdigest()

def compile_cs(folder, sources, exe):
    dll='Mirror.dll' if exe else 'Wired.dll'
    flags=['/nologo','/nostdlib+','/langversion:9','/nowarn:0649,0414','/target:'+('exe' if exe else 'library'),'/out:'+dll]
    flags += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))+(sorted(engine.glob('*.dll')) if not exe else [])]
    flags += [f'"{p}"' for p in sorted(sources)]
    (folder/'build.rsp').write_text('\n'.join(flags),encoding='utf-8-sig')
    subprocess.run(['dotnet',compiler,'/noconfig','@build.rsp'],cwd=folder,check=True)
    print(f'{dll}: {len(sources)} C# sources',flush=True)

def stage(folder,manifest):
    root=folder/'Project'
    rt=root/'Assets/Campaign/Runtime'
    for row in manifest.decode().splitlines():
        fingerprint,path=row.split('  ',1)
        if path!='Assets/Resources/P4/beast4/court-verdict.png.meta' and (not path.endswith('.cs') or not path.startswith(('Assets/Campaign/Runtime/','Assets/Scripts/Characters/'))): continue
        raw=(BASE/'Project'/path).read_bytes()
        if sha(raw)!=fingerprint: raise ValueError('J26 file drift: '+path)
        target=root/path
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_bytes(raw)
    sources=[PREP/'P30/M4Game.patch',PREP/'P30/Runtime/CampaignDataFolder.cs',PREP/'P57/wire.py',PREP/'P56/apply.py']
    for group in ('P56/Runtime','P57/Runtime','P57/Integration','P48/Runtime','P48/Join'):
        sources.extend((PREP/group).glob('*.cs'))
    if '--compile' not in sys.argv:
        sources.extend([HERE/'install.py',HERE/'Art/Artisan.png',PREP/'P64/Art/MirrorHall.png',PREP/'P64/Art/MirrorLayers.png'])
    def inputs(): return ''.join(f'{sha(p.read_bytes())}  {p.relative_to(PREP).as_posix()}\n' for p in sorted(sources))
    before=inputs()
    (folder/'inputs.sha256').write_bytes(before.encode())
    shutil.copyfile(sources[1],rt/'Adventure/CampaignDataFolder.cs')
    patch=sources[0].read_bytes().replace(b'game.ShowHomecoming = OpenHomecoming;',b'game.ShowHomecoming = first => world.OnHomecoming(first);')
    subprocess.run(['git','apply','--no-index','-'],input=patch,cwd=root,check=True,
                   env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(OUT)))
    runpy.run_path(str(sources[2]))['wire'](root,15)
    runpy.run_path(str(sources[3]))['apply'](root)
    if '--compile' in sys.argv:
        for path in [*(HERE/'Runtime').glob('*.cs'),*(HERE/'Join').glob('*.cs')]:
            shutil.copyfile(path,rt/'Adventure'/path.name)
    else:
        runpy.run_path(str(HERE/'install.py'))['install'](root)
    compile_cs(folder,list(root.rglob('*.cs')),False)
    if before!=inputs(): raise ValueError('Upstream changed during build; rebuild in fresh copy')
    print('Dependencies SHA256:',sha(before.encode()))

def main():
    manifest=(BASE/'candidate.sha256').read_bytes()
    if sha(manifest)!=PIN: raise ValueError('J26 fingerprint mismatch')
    OUT.mkdir(exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix='run-',dir=OUT))
    print(folder,flush=True)
    compile_cs(folder,list((HERE/'Runtime').glob('*.cs'))+list((HERE/'Tests').glob('*.cs')),True)
    cfg={'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (folder/'Mirror.runtimeconfig.json').write_bytes(json.dumps(cfg).encode())
    for name in ['record.csv','replay.csv']:
        subprocess.run(['dotnet','Mirror.dll',name],cwd=folder,check=True)
    raw=(folder/'record.csv').read_bytes()
    if raw!=(folder/'replay.csv').read_bytes(): raise ValueError('replay mismatch')
    print('Replay SHA256:',sha(raw),flush=True)
    if '--rules' in sys.argv: return
    stage(folder,manifest)

if __name__=='__main__': main()
