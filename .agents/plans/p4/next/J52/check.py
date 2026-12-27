"""Two J50 variants plus J25, offline only. Reuse J50's GUI and Sprite doubles."""
import argparse
from pathlib import Path
import sys
import shutil
from stage import NEXT, HERE, WORK, TEMP, RT, LAB, j16, files, digest, read, scratch, copy, module, require, reference
from apply import apply, edit
from pack import BOOK
from join import join


def j50_tools():
    saved={k:sys.modules[k] for k in ('stage','pack','apply')}
    try:
        for k in saved: sys.modules[k]=module(NEXT/f'J50/{k}.py')
        return module(NEXT/'J50/check.py')
    finally: sys.modules.update(saved)


def probe(project,lab,joined):
    tools=j50_tools()
    tools.checks.compile_campaign(project,lab)
    compile_probe=tools.g08.compile_and_run

    def extend(case):
        root=case/'Assets/Probe'
        actions=project/RT/'Features/j51/WornActions.cs'
        if actions.exists():
            text=actions.read_text('utf8').replace('UnityEngine','ProbeUnity').replace('namespace DnfPixel.Adventure','namespace Probe')
            (root/actions.name).write_bytes(('using DnfPixel.Adventure;\n'+text.replace('DnfPixel.Adventure.WardrobeMirror','Probe.WardrobeMirror')).encode())
        edit(root/'MirrorReplay.cs',('IsSwordLook ? 22 : 14','IsSwordLook ? 22 : 70'),
             ('IsSwordLook ? 573 : 96','IsSwordLook ? 573 : 542'))
        if lab:
            edit(root/'MirrorReplay.cs',('            DrawWardrobe(new Rect());',
                 '''            bool transit=mirror!=null && mirror.Lab && mirror.ActionId.StartsWith("星隙移") &&
                (mirror.FrameIndex==4 || mirror.FrameIndex==5);
            DrawWardrobe(new Rect());'''),('Require(GUI.calls>0,"empty mirror:',
                 'Require(transit ? GUI.calls==0 : GUI.calls>0,"empty mirror:'))
        edit(root/'Unity.cs',('public Vector3 localPosition;','public Vector3 localPosition, position, localScale; public Quaternion localRotation;'),
             ('public static Vector2 zero', '''public float x,y;
        public Vector2(float x,float y){this.x=x;this.y=y;}
        public static float Distance(Vector2 a, Vector2 b) => MathF.Sqrt((a.x-b.x)*(a.x-b.x)+(a.y-b.y)*(a.y-b.y));
        public static Vector2 zero'''),
             ('public float x, y, z;', 'public static Vector3 one => new Vector3(1,1,1); public float x, y, z;'),
             ('int ppu, int border','float ppu, int border'),('ppu != 32','ppu != 32 && ppu != 16 && ppu != 64f/3'))
        art=(project/RT/'Adventure/SummonArt.cs').read_text('utf8')
        (root/'SummonArt.cs').write_bytes(('using DnfPixel.Adventure;\n'+art.replace('namespace DnfPixel.Adventure','namespace Probe')
            .replace('UnityEngine','ProbeUnity')).encode())
        (root/'Stimulus.cs').write_bytes((('#define J25\n' if joined else '')+(HERE/'Stimulus.cs').read_text('utf8')).encode())
        edit(case/'Check.cs',('m.RosterId="staff"; m.Equipment("summoner");',
                             'm.RosterId="staff"; m.Equipment("summoner"); m.ActionChecks();'))
        compile_probe(case)
    tools.g08.compile_and_run=extend
    tools.probe(project,lab)


def validate(project):
    require(project.resolve()==project and project.is_relative_to(WORK),project)
    lab=(project/LAB).is_dir()
    joined='int HoldTicks(SummonHold' in (project/RT/'Combat/SummonPact.cs').read_text('utf8')
    ref=read(project.parent/'j52-output.sha256')
    require(files(project)==ref,'Drift')
    guids=set()
    for p in (project/'Assets').rglob('*'):
        if p.suffix=='.meta': continue
        guid=Path(str(p)+'.meta').read_bytes().split(b'guid: ')[1][:32]
        require(len(guid)==32 and guid not in guids,p)
        guids.add(guid)
    require(not any(k in (project/BOOK/'index.json').read_bytes() for k in
                    (b'"grip"',b'"key"',b'"sheet"',b'"summonCell"')),'Lab data in game book')
    probe(project,lab,joined)
    require(files(project)==ref,'Tests changed project')
    print('PASS',len(guids),'unique GUIDs; project unchanged',flush=True)


def combo(root):
    pin='a525d2ff61ea11a6a298a9f0e74634f0893b6d3491dfd6b2b7bf1f71ffc5b7aa'
    src=TEMP/'p4-j51/run-or8efuam/development'
    dst=root/'combo/development/Project'
    require(dst.resolve()==dst and dst.is_relative_to(WORK),dst)
    expected={**reference('development'),**read(NEXT/'J51/development.sha256')}
    require(digest(src/'j51-output.sha256')==pin and read(src/'j51-output.sha256')==expected,'J51 drift')
    for folder in j16.INPUT: shutil.copytree(src/'Project'/folder,dst/folder)
    require(files(dst)==expected,'J51 copy mismatch')
    join(dst)
    apply(dst,True)
    validate(dst)


def full():
    root=scratch()
    for mode in ('release','development','joined'):
        joined=mode=='joined'
        project=copy(root/'joined' if joined else root,'development' if joined else mode)
        if joined: join(project)
        apply(project,mode!='release')
        validate(project)
    from pixels import verify
    verify(root)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--project',type=Path)
    cli.add_argument('--pixels',type=Path)
    cli.add_argument('--combo',action='store_true')
    arg=cli.parse_args()
    if arg.project: validate(arg.project.resolve())
    elif arg.combo: combo(scratch())
    elif arg.pixels:
        from pixels import verify
        verify(arg.pixels.resolve())
    else: full()
