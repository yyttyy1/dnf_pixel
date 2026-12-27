"""Apply once to a clean private J23, or --joined after J25 and J50. Refuse unknown overlaps."""
import argparse, difflib
from merge import *

def graft(key, before, town, incoming):
    # Locate only exact, unchanged old lines. For an insertion, keep the new neighbour's lines.
    if before==incoming: return town
    old=before.splitlines(True); edited=town.splitlines(True); target=incoming.splitlines(True)
    positions={}
    for a,b,n in difflib.SequenceMatcher(None,old,target,autojunk=False).get_matching_blocks():
        for i in range(n): positions[a+i]=b+i
    for op,i,j,x,y in reversed(difflib.SequenceMatcher(None,old,edited,autojunk=False).get_opcodes()):
        if op=='equal': continue
        if op=='insert':
            if i-1 in positions: off=positions[i-1]+1
            elif i in positions: off=positions[i]
            else: raise ValueError(f'Insertion anchor drift {key}:{i+1}')
            target[off:off]=edited[x:y]
        elif i in positions and target[positions[i]:positions[i]+j-i]==old[i:j]:
            target[positions[i]:positions[i]+j-i]=edited[x:y]
        elif key.endswith('/GuideHud.cs') and '仅使用基础招式。起拍' in ''.join(old[i:j]):
            # J25 has a class-specific teaching tip here. Preserve it next to the new directions.
            hint='$"仅使用基础招式。起拍等窗口亮起后，对齐目标用 {Tactics.Strike} 两次。"'
            target=replace(''.join(target),hint,'$"南门标路，经南街阵到候钟埠北院。起拍开窗后对齐目标用 {Tactics.Strike} 两次。"').splitlines(True)
        else: raise ValueError(f'Changed lines at {key}:{i+1}')
    print('shared hook:',key)
    return ''.join(target)

def apply(target, joined=False):
    folder=Path(target).absolute()
    require(folder.name=='Project' and folder.resolve(strict=True)==folder and folder.is_relative_to(TMP),'private Project required')
    require(folder.relative_to(TMP).parts[0] in ('p4-j43','p4-j26') and folder!=PROJECT,'expected disposable J26 or J43 copy')
    require(not (folder.parent/'candidate.sha256').exists() and not (folder.parent/'built-input.sha256').exists(),'locked snapshot')
    changes=index((HERE/'changes.sha256').read_bytes()); originals=index((SRC.parent/'candidate.sha256').read_bytes())
    require(sha(SRC.parent/'candidate.sha256')==PIN,'J23 fingerprint')
    edits={}
    for key,h in changes.items():
        dest=folder/key
        require(dest.resolve()==dest and dest.is_relative_to(folder) and (not dest.exists() or dest.stat().st_nlink==1),dest)
        if key not in originals:
            require(not dest.exists() and sha(HERE/'overlay'/key)==h,key)
            edits[dest]=(HERE/'overlay'/key).read_bytes()
        elif joined:
            require(sha(SRC/key)==originals[key] and sha(PROJECT/key)==h,key)
            edits[dest]=graft(key,text(SRC/key),text(PROJECT/key),text(dest)).encode()
        else: require(sha(dest)==originals[key],key)
    if joined:
        prompt=folder/RT/'Adventure/QuayHud.cs'
        code=replace(edits[prompt].decode(),'EchoEncounter.Choices[gate].challenge;',
            'DnfPixel.Progression.SummonGrowth.Caption(game.P, EchoEncounter.Choices[gate].challenge);')
        # Reserve the centre of the lower bar for J41's baked return sign, including at the south edge.
        code=replace(code,'''            int y = world.Quay.Y > 296 ? 83 : 632;''','''            const int y = 632;''')
        code=replace(code,'''            Panel(18,y,1244,74);
            Label(38,y+4,731,game.Message,small,66);''','''            Panel(18,y,520,74);
            Panel(765,y,497,74);
            Label(38,y+4,480,game.Message,small,66);''')
        edits[prompt]=code.encode()
    else:
        for mode in (['--check'],[]): run(folder,'git','apply','--no-index','--whitespace=error',*mode,HERE/'J43.patch')
    for dest,raw in edits.items():
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(raw)
    if not joined: require(all(sha(folder/key)==h for key,h in changes.items()),'J43 output mismatch')
    print('J43 installed',len(changes),'files, joined:',joined,flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('target',type=Path)
    cli.add_argument('--joined',action='store_true')
    args=cli.parse_args(); apply(args.target,args.joined)
