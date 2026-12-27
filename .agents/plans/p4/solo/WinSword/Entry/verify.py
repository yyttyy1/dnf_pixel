"""Offline smoke tests. Only private copies under p4-sword-entry are modified."""
from pathlib import Path
import os
import shutil
import tempfile
import subprocess
import json
from runpy import run_path
import sys

sys.dont_write_bytecode = True
from entry import HERE, TMP, apply, sha256

BASE = TMP / 'p4-j30-fix'
JOINED = TMP / 'p4-prep-p74/joined/prepared/Project'
P4 = HERE.parents[2]
WORK = TMP / 'p4-sword-entry'
RT = Path('Assets/Campaign/Runtime')


def once(s, before, after):
    if s.count(before) != 1:
        raise ValueError(before)
    return s.replace(before, after)


def copy(src, dest, rel):
    (dest / rel).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src / rel, dest / rel)


def stage(src, dst):
    for d in (RT, Path('Assets/Scripts/Characters')):
        for p in (src / d).rglob('*.cs'):
            copy(src, dst, p.relative_to(src))
    for p in ('Assets/Data/Campaign.json','Assets/Resources/TownV02/broken.bytes','Assets/Resources/TownV02/repaired.bytes'):
        copy(src, dst, p)
    before = apply(dst, check=True)
    after = apply(dst)
    assert len(after) == 10 and all(before[k] != h for k,h in after.items())
    assert apply(dst, reverse=True) == before
    assert apply(dst) == after
    print('PASS 10 files forward / byte-exact reverse / forward:', dst.name, flush=True)


def journal(run, j34=False):
    dst = run / ('j34' if j34 else 'joined')
    source = TMP/'p4-j34/Project' if j34 else JOINED
    stage(source, dst)
    if j34:
        manifest = (source.parent/'candidate.sha256').read_bytes()
        assert sha256(manifest).hexdigest() == 'a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78'
        for row in manifest.decode().splitlines():
            h,p = row.split('  ',1)
            if (dst/p).is_file():
                assert sha256((source/p).read_bytes()).hexdigest() == h, p
    p73 = P4/'prep/P73'
    hud = (dst / RT / 'Adventure/JournalHud.cs').read_text('utf8')
    shell = (dst / RT / 'Adventure/CampaignHud.cs').read_text('utf8')
    left = shell.index('        JournalBook journal;')
    hooks = shell[left:shell.index('\n    }', left)]
    hud = once(hud, 'public sealed partial class M4Game', 'internal sealed partial class RecordedJournal')
    key = '        static readonly string[] journalGroups'
    (dst/'Assets/RecordedJournal.cs').write_bytes(once(hud,key,hooks+'\n'+key).encode())
    shutil.copyfile(p73/'Capture.cs',dst/'Assets/Capture.cs')
    shutil.copyfile(p73/'Check.cs',dst/'Check.cs')
    run_path(str(P4/'next/G08/check.py'))['compile_and_run'](dst)
    assert (dst/'run.log').read_bytes() == (p73/'results.txt').read_bytes()
    print('PASS',dst.name,'journal replay identical', flush=True)


def menus(run):
    dst = run / 'j30'
    src = run / 'source'
    stage(BASE/'Project', src)
    for row in (BASE/'compiled.sha256').read_text('utf8').splitlines():
        digest, name = row.split('  ',1)
        assert sha256((BASE/name).read_bytes()).hexdigest() == digest, name
        if name.startswith('Project/'):
            copy(src,dst/'Project',name[8:])
        else:
            copy(BASE,dst,name)
    for name in ('RosterHud.cs', 'RecoveryHud.cs', 'ProfileRecovery.cs'):
        copy(src, dst/'Project', RT/'Features/roster'/name)
    copy(src,dst/'Project','Assets/Data/Campaign.json')
    town = BASE/'Project/Assets/Resources/TownV02'
    for f in town.rglob('*'):
        if f.suffix in ('.bytes','.png'):
            copy(BASE,dst,f.relative_to(BASE))
    shutil.copyfile(HERE/'Menus.cs',dst/'Menus.cs')
    recorder = dst/'Recorder.cs'
    s = recorder.read_text('utf8')
    s = once(s, '=>throw new Exception("scene");', '=>GUI.reloads++;')
    s = once(s, 'enum EventType { Repaint }','enum EventType { Repaint, KeyDown, Used }')
    s = once(s, 'struct Color {','struct Color { public Color(float a,float b,float c){}')
    s = once(s, 'class Event {', 'class Event { public InputKey keyCode; public bool shift; public void Use()=>type=EventType.Used;')
    s = once(s, 'static class GUIStyle { public static object none; }','')
    s = once(s, 'static class GUI\n', 'static partial class GUI\n')
    s = s[:s.index('        enum RosterForm')] + '        bool focused=true,release,openKeys; string error,guideSite,guideDestination,BountyTitle="",StoryLine=""; int tab; ' + s[s.index('double Now=>0;'):]
    s = once(s, 'void DrawRoster(Rect r){}','')
    s = once(s, 'captions.Add(s); return false;', 'captions.Add(s); return GUI.Hit(s);')
    recorder.write_bytes(s.encode())
    check = dst/'Check.cs'
    s = check.read_text('utf8')
    s = once(s, 'internal static InputKey Down,Held;', 'internal static InputKey Down,Held; public static InputKey FromKeyCode(InputKey key)=>key;')
    s = s[:s.index('        int storyIndex, rosterPage;')] + '        int storyIndex; bool settingsOpen;\n' + s[s.index('        void Fence()'):]
    s = once(s, 'run.GateTests(); run.Battles(); run.More(); run.DualDoors(); DecorProbe.Verify();','run.GateTests(); run.Battles(); run.EntryMenus();')
    check.write_bytes(s.encode())
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    args = ['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe',
            '/main:DnfPixel.Adventure.M4Game','/out:Menus.dll']
    args += [f'/r:"{f}"' for f in sorted(refs.glob('*.dll'))] + [f'"{f}"' for f in sorted(dst.rglob('*.cs'))]
    (dst/'test.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    (dst/'Menus.runtimeconfig.json').write_text(json.dumps({'runtimeOptions':{'tfm':'net8.0',
        'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}),encoding='utf8')
    env = dict(os.environ,TMP=str(dst),TEMP=str(dst),DOTNET_CLI_HOME=str(dst),DOTNET_NOLOGO='1')
    for step,cmd in [('build',[csc,'/noconfig','@test.rsp']),('run',['Menus.dll'])]:
        result = subprocess.run(['dotnet', *cmd],cwd=dst,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (dst/(step+'.log')).write_bytes(result.stdout)
        print(result.stdout.decode('utf8','replace'), flush=True)
        result.check_returncode()


def main():
    WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='verify-', dir=WORK))
    print(run, flush=True)
    if 'journal' in sys.argv or len(sys.argv) == 1:
        journal(run)
    if 'j34' in sys.argv or len(sys.argv) == 1:
        journal(run,True)
    if 'menus' in sys.argv or len(sys.argv) == 1:
        menus(run)


if __name__ == '__main__':
    main()
