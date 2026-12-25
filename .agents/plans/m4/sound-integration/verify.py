"""Offline Unity C# compilation plus simulated input, transaction and presentation replay."""
import sys, os, json, subprocess
from pathlib import Path
sys.dont_write_bytecode=True
from install import install, write, safe, HERE, source, index, digest, check

DATA=Path('D:/Unity/2022.3.62f3/Editor/Data')


def main():
    folder=install()
    env={**os.environ,'TEMP':str(folder),'TMP':str(folder),'DOTNET_CLI_TELEMETRY_OPTOUT':'1'}
    def run(args,name):
        result=subprocess.run(args,env=env,cwd=folder,capture_output=True,timeout=160)
        text=result.stdout+result.stderr
        write(folder/name,text)
        print(text.decode('utf8','replace')[-2400:],flush=True)
        result.check_returncode()
    refs=[DATA/'NetStandard/ref/2.1.0/netstandard.dll',*(DATA/'Managed/UnityEngine').glob('UnityEngine*.dll')]
    rsp=['-nologo','-nostdlib','-langversion:9','-target:library','-out:Campaign.dll','-nowarn:0649']
    rsp.extend(f'-r:"{f}"' for f in refs)
    scripts=sorted((folder/'Project/Assets/Scripts').rglob('*.cs'))
    rsp.extend(str(f.relative_to(folder)) for f in scripts)
    write(folder/'compile.rsp','\n'.join(rsp))
    run([DATA/'NetCoreRuntime/dotnet.exe',DATA/'DotNetSdkRoslyn/csc.dll','@compile.rsp'],'compile.log')
    print('Compiled',len(scripts),'runtime scripts')
    if '--compile' in sys.argv: return
    run(['pwsh','-NoProfile','-File',HERE/'replay.ps1',folder],'replay.log')
    inputs=json.loads((folder/'inputs.json').read_bytes())
    check(index(folder/'Project')==inputs['files'],'Source changed')
    record=dict(inputs=digest((folder/'inputs.json').read_bytes()),runtime=digest((folder/'Campaign.dll').read_bytes()),
                original=len(source()),scripts=len(scripts),audioFiles=47,modified=inputs['modified'],
                tests=(folder/'replay.log').read_text(encoding='utf8').splitlines(),unityStarted=False,hardwareListened=False)
    write(folder/'verification.json',json.dumps(record,ensure_ascii=False,indent=2))
    print('PASS',folder/'verification.json')


if __name__=='__main__': main()
