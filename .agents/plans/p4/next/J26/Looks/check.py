"""Replay the locked development candidate only. No Unity, Player, editor or real profiles."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
NEXT = HERE.parents[1]
sys.path.insert(0, str(NEXT / 'J52'))
from stage import TEMP, RT, ART, require, module, digest, files, read, store, j16
from apply import edit

WORK = TEMP / 'p4-j26-looks'
SOURCE = TEMP / 'p4-j26'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'


def stage():
    lock = SOURCE / 'candidate.sha256'
    require(digest(lock) == PIN, 'Unexpected J26 lock')
    expected = read(lock)
    require(len(expected) == 2165 and files(SOURCE/'Project') == expected, 'J26 source drift')
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, WORK)
    case = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(case, flush=True)
    store(case/'candidate.sha256', expected)
    for folder in j16.INPUT:
        shutil.copytree(SOURCE/'Project'/folder, case/'Project'/folder)
    require(files(case/'Project') == expected and digest(lock) == PIN, 'copy drift')
    return case


def extend(case):
    project, probe = case/'Project', case/'Assets/Probe'
    # Retain the production TownCanvas.PaintWalker and drive both real motion selectors.
    hud = (project/RT/'Features/j50/WornHud.cs').read_text('utf8')
    town = (project/RT/'Adventure/TownCanvas.cs').read_text('utf8')
    draw = town[town.index('        internal void DrawWalker'):town.index('        internal void Overview')]
    canvas = hud[hud.index('    internal sealed partial class TownCanvas'):].replace('        internal void PaintWalker',draw+'        internal void PaintWalker')
    for path, anchor in [('TownCanvas','DrawWalker(world, 2*f.FootX'), ('QuayCanvas','DrawWalker(world,2*(int)'), ('M4Game','canvas.Appearance = () => Appearance;')]:
        require(anchor in (project/RT/'Adventure'/(path+'.cs')).read_text('utf8'),path)
    (probe/'Walker.cs').write_text('using System; using DnfPixel.Adventure; using ProbeUnity;\nnamespace Probe {\n'+canvas,'utf8')
    keys = (NEXT/'J25/Replay/Replay.cs').read_text('utf8').split('internal sealed partial class Replay')[0]
    (case/RT/'Input/UnityKeyboardAdapter.cs').write_text(keys,'utf8')
    edit(probe/'Unity.cs', ('public static int calls;', '''public static int calls;
        public static void Label(Rect r,string text) => throw new Exception(text);'''),
         ('public struct Color {', 'public struct Color { public Color(float a,float b,float c) { }'))
    # J52 provides the shared Unity doubles; run the J51 sword assertions against those as well.
    edit(probe/'MirrorReplay.cs', ('static class BattleHeroArt { public static int Outfit; }',''),
         ('if (mirror.Layered) {','Require(mirror.Layered,"non-layered lab"); if (mirror.Layered) {'))
    edit(probe/'LayeredHeroSprites.cs', ('if (disposed || !group) return false;',
         'if (disposed || !group) return false; M4Game.rendered=(clip,slot);'))
    for name in ['hero/BattleHeroArt.cs','hero/HeroMobilityArt.cs','j14/UnlockedActions.cs']:
        path = project/RT/'Features'/name
        src = path.read_text('utf8').replace('UnityEngine','ProbeUnity').replace('namespace DnfPixel.Adventure','namespace Probe')
        (probe/path.name).write_text('using DnfPixel.Adventure;\n'+src,'utf8')
    actions = (NEXT/'J51/Actions.cs').read_text('utf8')
    actions = actions[:actions.index('    static class CombatSliceView')] + actions[actions.index('    public sealed partial class M4Game'):]
    (probe/'Actions.cs').write_text(actions,'utf8')
    edit(probe/'Actions.cs', ('body.transform.position.x==sim.X && body.transform.position.y==sim.Y-sim.JumpHeight',
         'body.transform.position.Equals(CombatSliceView.Position(sim.X,sim.Y-sim.JumpHeight))'))
    rows = [json.loads(line) for line in (NEXT/'J46/anchors.jsonl').read_bytes().splitlines() if b'swordsman/town/' in line]
    require(len(rows)==296,'town')
    (case/'town.tsv').write_bytes(''.join(f"{r['key'].split('/')[-1]}\t{r['slot']}\n" for r in rows).encode())
    edit(case/'Check.cs', ('for(int k=0;k<35;k++) Show("X",k,face,worn);',
         '''for(int k=0;k<35;k++) Show("X",k,face,worn);
                                foreach(var p in Sweep()) Show(p.Item1,p.Item2,face,worn);'''),
         ('if (clip!="X") Require(!layers[0].enabled && !layers[6].enabled,"interrupted FX");',
         '''if (clip=="idle" || clip=="combatIdle" || clip=="hurt" || clip=="town" || clip=="jump")
                        Require(new[]{0,6,7,8,9}.All(k=>!layers[k].enabled),"stale FX");
                    if (sword) CheckLayers(layers,worn,clip,frame,b);'''),
         ('m.RosterId="staff";', 'm.Battles(); m.RosterId="staff";'),
         ('m.ActionChecks();','m.ActionChecks(); m.CrossChecks();'))
    shutil.copyfile(HERE/'Cross.cs',probe/'Cross.cs')


def replay(case):
    checks = module(NEXT/'J52/check.py')
    tools = checks.j50_tools()
    compiler = tools.g08.compile_and_run
    def run(folder):
        extend(folder)
        compiler(folder)
    tools.g08.compile_and_run = run
    checks.j50_tools = lambda: tools
    checks.probe(case/'Project', True, True)


def pixels(case):
    def compare(pack):
        with (case/(pack+'.log')).open('wb') as log:
            proc = subprocess.run([sys.executable,'-B','-u','-X','utf8',HERE/'pixels.py',pack],
                                  cwd=case,stdout=log,stderr=subprocess.STDOUT)
        print((case/(pack+'.log')).read_text('utf8'),flush=True)
        proc.check_returncode()
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(compare,['J50','J51','J52']))


def finish(case):
    require(digest(SOURCE/'candidate.sha256')==PIN and files(case/'Project')==read(case/'candidate.sha256')==files(SOURCE/'Project'),
            'Locked source or private copy changed')
    names = ['candidate.sha256','checks.log','build.log','run.log','J50.log','J51.log','J52.log',
             'J51/verified.json','J52/pixels.json','J51/contacts.png','J52/contacts.png']
    store(case/'evidence.sha256', {n:digest(case/n) for n in names})
    print('PASS J26', PIN, case, flush=True)


def main():
    case = stage()
    os.environ.update(TEMP=str(case),TMP=str(case),DOTNET_CLI_HOME=str(case),DOTNET_NOLOGO='1')
    replay(case)
    pixels(case)
    finish(case)


if __name__ == '__main__': main()
