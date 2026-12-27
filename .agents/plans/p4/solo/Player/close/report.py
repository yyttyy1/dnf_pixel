"""Extract evidence from the retained local copies, never editing existing logs or profiles."""
from play import HERE, case, root, project, prev, src, snapshot, digest, check
from run import SRC, verify
import json, re

first=root/'trial-vt9f4c4k'
dispose=root/'trial-6xruzbwb'
third=root/'trial-abakcoyb'
fourth=root/'trial-fag6sw_d'
last=root/'trial-7wexe6zk'
candidate=verify(SRC)
changed=[k for k,v in candidate.items() if k.startswith(('Assets/','Config/','Tools/')) and digest(project/k)!=v]
check(not changed,changed)
out=[f'J30 verified: {len(candidate)} entries; build copy matches Assets, Config and Tools.',
     f'patch SHA256 {digest(HERE/"CombatSliceView.Dispose.patch")}',
     f'original {digest(project/src)}; patched {digest(first/src)}']
def read(run, task):
    folder=run/('profile-'+task)
    data=snapshot(folder)
    path,=[k for k in data if k.startswith('Characters/') and k.endswith('/save.json')]
    return json.loads(json.loads((folder/path).read_bytes())['payload']),data,path

for run,tasks in [(first,'fresh reopen'),(dispose,'dispose'),(third,'readc3 chapter3 readc4'),(fourth,'chapter4 readfinal'),(last,'finale ended')]:
    check(digest(run/src)==digest(first/src),run)
    check(digest(run/'Player/Campaign.exe')==digest(project/'Builds/Campaign/Campaign.exe'),run)
    check(digest(run/'DnfPixel.Campaign.dll')==digest(run/'Player/Campaign_Data/Managed/DnfPixel.Campaign.dll'),run)
    out.append(f'\n{run.name} DLL SHA256 {digest(run/"DnfPixel.Campaign.dll")}')
    for task in tasks.split():
        log=run/(task+'.log'); lines=log.read_text(encoding='utf-8-sig',errors='replace').splitlines()
        check(sum(' PASS ' in line and line.startswith('SOLO ') for line in lines)==1,log)
        check(not any(re.search('Exception|SOLO FAIL|Assertion failed|^ERROR:(?! Shader)',s) for s in lines),log)
        out.append(f'{log.name} SHA256 {digest(log)}')
        seen=set()
        for i,s in enumerate(lines,1):
            cue=re.search('cue=(\\d)',s)
            if cue and cue[1] not in seen: seen.add(cue[1])
            elif not re.search(r'^SOLO .* (scene=|PASS |row=|wins=|destroyed renderers=|map=|victory |homecoming=|.*feedback=精挡|disk=current)',s): continue
            s=re.sub(r' path=\S+| rewards=.*? objective=',lambda m: ' objective=' if 'objective=' in m[0] else '',s)
            out.append(f'{i}: {s}')
        if task=='finale': check(seen==set('012345'),seen)

out.append('\nRestart checks:')
for a,b,before,after,level,rooms in [(first,first,'fresh','reopen',2,1),(prev,third,'readc3','readc3',20,8),
        (third,third,'chapter3','readc4',35,12),(fourth,fourth,'chapter4','readfinal',50,16),(last,last,'finale','ended',50,16)]:
    p,files,path=read(a,before)
    check(len(files)==5 and files==read(b,after)[1],after)
    check((p['level'],p['encounterCounter'])==(level,rooms),after)
    out.append(f'{a.name}/{before} -> {b.name}/{after} 5 files byte-identical, Lv{level}, rooms={rooms}, SHA256 {path} {files[path]}')

pre=read(fourth,'readfinal')[0]; post=read(last,'ended')[0]
flag='ending:ENDGAME_TRIAL'
check(flag not in pre['world']['worldFlags'],'unexpected prior win')
pre['world']['worldFlags'].append(flag)
check(pre==post,'unexpected profile changes')
out.append(f'Loaded Lv50 before/after payload differs only by adding {flag}.')
out.append('\nEarlier attempts excluded from success results:')
for run,task in [(third,'chapter4'),(root/'trial-fabi8eq2','finale'),(root/'trial-hhxm6qti','finale')]:
    log=run/(task+'.log')
    index,line=next((i,s) for i,s in enumerate(log.read_text(encoding='utf-8-sig',errors='replace').splitlines(),1) if 'SOLO FAIL' in s)
    out.append(f'{run.name}/{log.name}:{index} {line[:110]}')
print('\n'.join(out[-11:]))
(HERE/'evidence.txt').write_text('\n'.join(out)+'\n',encoding='utf8')
