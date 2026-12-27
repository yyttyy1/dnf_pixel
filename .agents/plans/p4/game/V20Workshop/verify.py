"""Offline compiler + synthetic V15 rehearsal; no editor, Player, or production save."""
import argparse, importlib.util, json, re, zipfile
from assemble import (OLD,FIX,PREP,WORK,HERE,REFS,FIXTURE,FEATURE,ADV,RT,parents,stage,apply,
                      need,read,write,sha,manifest,files,listing,once)
from check import CSC, REFS as FRAMEWORK, ENGINE, DATA, run, part


def compile_set(project, out, symbols='', probe=False):
    out.mkdir()
    sources=sorted((project/RT).rglob('*.cs'))
    args=['/nologo','/nostdlib+','/utf8output','/langversion:9','/out:Game.dll','/nowarn:0649,0414']
    if symbols: args+=['/define:'+symbols]
    if probe:
        args+=['/target:exe','/define:NET5_0_OR_GREATER']
        args += [f'/r:"{f}"' for f in sorted(FRAMEWORK.glob('*.dll'))+sorted(ENGINE.glob('*.dll'))]
        sources+=sorted((project/'Assets/Scripts/Characters').rglob('*.cs'))+[HERE/'Probe.cs']
        record_host(project,out,sources)
        cfg={'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
        write(out/'Game.runtimeconfig.json',json.dumps(cfg).encode())
        write(out/DATA,read(project/DATA))
    else:
        args+=['/target:library']+[s for s in REFS.read_text('utf-8-sig').splitlines() if s.startswith(('-define:','-r:'))]
    args+=[f'"{f}"' for f in sources]
    write(out/'compile.rsp','\n'.join(args).encode('utf-8-sig'))
    print('compile',len(sources),out.name,flush=True)
    run(out,'compile',CSC,'/noconfig','@compile.rsp')
    raw=read(out/'Game.dll')
    for token in (b'StonePauseHud',b'StoneWorkshop',b'WorkshopSession',b'StoneExchange',b'BattleLock',b'StoneStore',b'StoneDesk'):
        need((token in raw)==(';' in symbols),(symbols,token))
    need('模拟进本'.encode('utf-16-le') not in raw,'legacy entry')
    return f'{out.name}: {len(sources)} sources; sample types={";" in symbols}'


def record_host(project,out,sources):
    def emit(name,text):
        write(out/name,text.encode()); sources.append(out/name)
    def input_adapter(name, edits):
        path=project/RT/'Input'/name
        text=path.read_text('utf8')
        for a,b in edits: text=once(text,a,b)
        sources.remove(path); emit(name,text)
    input_adapter('UnityKeyboardAdapter.cs', [('UnityEngine.Input.GetKeyDown(ToKeyCode(key))','DnfPixel.Adventure.Probe.Down == key'),
                                             ('UnityEngine.Input.GetKey(ToKeyCode(key))','DnfPixel.Adventure.Probe.Down == key')])
    input_adapter('MenuKeys.cs',[('if (UnityEngine.Input.GetMouseButton(0)) return true;','')])
    hud=(project/FEATURE/'WorkshopHud.cs').read_text('utf8')
    emit('RecordedHud.cs',once(hud,'public sealed partial class M4Game','internal sealed partial class RecordedPause'))
    text=(project/ADV/'SettingsHud.cs').read_text('utf8')
    methods=part(text,'        int PauseCount =>', '        void ConfirmScreen(')
    emit('RecordedMenu.cs','using DnfPixel.Input; using static DnfPixel.Input.InputActionId; namespace DnfPixel.Adventure { internal sealed partial class RecordedPause {\n'+methods+'\n}}')


def synthetic(out):
    root=out/'Synthetic'
    (root/'Install/Campaign_Data').mkdir(parents=True)
    write(root/'sandbox.txt',b'V15-P89-synthetic-only')
    with zipfile.ZipFile(FIXTURE) as archive:
        for k in archive.namelist():
            if not k.startswith('V15/CampaignProfile/'): continue
            target=root/'User'/k[4:]
            need(target.resolve()==target and target.is_relative_to(root/'User'),k)
            write(target,archive.read(k))
    return root/'User/CampaignProfile'


def rollback(target):
    root=target.parent.parent
    old,fixed=parents()
    delta=manifest(root/'delta.sha256')
    original={}
    for k,h in fixed.items():
        if k in delta: original[k]=read(FIX/'Project'/k,h)
    need(len(original)==4,'shared files')
    for label,src,base in [('Fix',FIX,fixed),('Original',OLD,old)]:
        if label=='Original':
            target=apply(src/'Project',base,{k:read(target/k,h) for k,h in delta.items()},root/label)
        actual=files(target)
        need(actual==base|delta,'overlay')
        guids=[re.search(rb'^guid: ([a-f0-9]{32})\s*$',read(target/k),re.M) for k in actual if k.endswith('.meta')]
        need(len(guids)==len({m[1] for m in guids if m}),'duplicate asset ids')
        restored=root/label/'rollback/Project'
        for k,h in base.items():
            write(restored/k,original[k] if k in original else read(target/k,h))
        need(files(restored)==base and files(src/'Project')==base,'rollback')
        print('restored',label,len(base),sha(listing(base)),flush=True)


def replay(project):
    root=project.parent.parent
    case=root/'probe'
    profile=synthetic(root)
    baseline=files(profile)
    compile_set(project,case,'DEVELOPMENT_BUILD;V20_WORKSHOP_SAMPLES',True)
    for mode in ['play','reload']:
        run(case,mode,'Game.dll',mode)
    updated=files(profile)
    need(updated.keys()==baseline.keys() and all(updated[k]==h for k,h in baseline.items() if k not in {'characters.json','characters.json.bak'}),'profile mutation')
    spec=importlib.util.spec_from_file_location('p106',PREP/'P106/run.py')
    p106=importlib.util.module_from_spec(spec); spec.loader.exec_module(p106)
    p106.render(case)
    return [case/'trace.tsv',case/'sword.png',case/'summon.png',case/'switch.png',case/'sale.png']


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    project=stage(args.record)
    out=project.parent.parent
    modes=[('samples','DEVELOPMENT_BUILD;V20_WORKSHOP_SAMPLES'),('release',''),('development','DEVELOPMENT_BUILD'),('flag','V20_WORKSHOP_SAMPLES')]
    report=[compile_set(project,out/name,flags) for name,flags in modes]
    write(out/'builds.txt',('\n'.join(report)+'\n').encode())
    evidence=replay(project)
    rollback(project)
    for f in evidence+[out/name for name in ('inputs.sha256','delta.sha256','builds.txt','hooks.patch','overlay.zip')]:
        dest=HERE/f.name
        if args.record: dest.write_bytes(read(f))
        if dest.suffix not in {'.png','.zip'}: need(read(f)==read(dest),'evidence drift: '+f.name)
        print(f.name,sha(read(f)))
