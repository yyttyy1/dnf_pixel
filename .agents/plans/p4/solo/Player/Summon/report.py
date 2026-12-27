"""Audit retained summoner checkpoints against the isolated Win64 build."""
from launch import HERE,run,digest,check,snapshot
import json,re,sys

def report(case, sequence):
    check(case.resolve()==case and case.parent==run.OUT,case)
    project=case/'Project'
    rows=run.verify(run.SRC)
    delta=[k for k,v in rows.items() if digest(project/k)!=v]
    check(set(delta)<={'Packages/packages-lock.json','Packages/manifest.json','ProjectSettings/ProjectSettings.asset'},delta)
    original=project/'Builds/Campaign'
    output=[f'J30-fix {run.PIN}, {len(rows)} entries. Build copy differences: {delta}',
            f'Player EXE SHA256 {digest(original/"Campaign.exe")}',
            f'Uninstrumented DLL SHA256 {digest(original/"Campaign_Data/Managed/DnfPixel.Campaign.dll")}']
    expected=[('fresh','reopen',2,1),('extend','reload',None,4),('deliver','readc2',10,4),
              ('chapter2','readc3',20,8),('chapter3','readc4',35,12),('chapter4','readfinal',50,16),('finale','ended',50,16)]
    identity=last=previous=None
    for a,b,level,rooms in expected:
        for task in (a,b):
            stage=case/sequence[task]
            check(stage.resolve()==stage and stage.parent==case and stage.name.startswith('driver-'),stage)
            check(digest(stage/'Player/Campaign.exe')==digest(original/'Campaign.exe'),stage)
            check(digest(stage/'Player/Campaign_Data/Managed/DnfPixel.Campaign.dll')==digest(stage/'DnfPixel.Campaign.dll'),stage)
            log=stage/(task+'.log')
            lines=log.read_text(encoding='utf-8-sig',errors='replace').splitlines()
            check(sum(' PASS ' in s and s.startswith('SOLO ') and 'class=summoner' in s for s in lines)==1,log)
            check(not any(re.search('Exception|SOLO FAIL|Assertion failed|^ERROR:(?! Shader)',s) for s in lines),log)
            output.append(f'\n{stage.name}/{log.name} SHA256 {digest(log)} DLL {digest(stage/"DnfPixel.Campaign.dll")}')
            cues=set(); pets=0
            for i,s in enumerate(lines,1):
                cue=re.search('cue=(\\d)',s); pet=re.search('pets=(\\d)',s)
                if cue and cue[1] not in cues: cues.add(cue[1])
                elif pet and int(pet[1])>pets: pets=int(pet[1])
                elif not re.search(r'^SOLO .* (scene=|PASS |row=|wins=|summoner selection|no IMGUI|map=|victory |homecoming=|disk=current|defeat=|R retry=)',s): continue
                s=re.sub(r' path=\S+| rewards=.*? objective=',lambda m: ' objective=' if 'objective=' in m[0] else '',s)
                output.append(f'{i}: {s}')
            if task=='finale': check(cues==set('012345'),cues)
            folder=stage/('profile-'+task)
            files=snapshot(folder)
            path,=[k for k in files if k.startswith('Characters/') and k.endswith('/save.json')]
            if identity is None: identity=path
            p=json.loads(json.loads((folder/path).read_bytes())['payload'])
            check(path==identity and p['classId']=='summoner' and p['encounterCounter']==rooms,path)
            check(level is None or p['level']==level,p['level'])
            if task==a:
                if task=='finale':
                    check('ending:ENDGAME_TRIAL' not in previous['world']['worldFlags'],task)
                    previous['world']['worldFlags'].append('ending:ENDGAME_TRIAL')
                    check(p==previous,'unexpected change in finale')
                    output.append('Only payload delta: + ending:ENDGAME_TRIAL')
                last=files
            else:
                check(len(files)>=5 and last==files,task)
                previous=p
                output.append(f'{a} -> {b} {len(files)} files byte-identical, Lv{p["level"]}, rooms={rooms}, SHA256 {path} {files[path]}')
    print('\n'.join(s for s in output if 'byte-identical' in s))
    (HERE/'evidence.txt').write_text('\n'.join(output)+'\n',encoding='utf8')

if __name__=='__main__':
    tasks='fresh reopen extend reload deliver readc2 chapter2 readc3 chapter3 readc4 chapter4 readfinal finale ended'.split()
    dirs=[sys.argv[2]]*len(tasks) if len(sys.argv)==3 else sys.argv[2:]
    report(run.OUT/sys.argv[1],dict(zip(tasks,dirs,strict=True)))
