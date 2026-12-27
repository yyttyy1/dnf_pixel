"""Offline player-reference compilation plus real projection, mirror and sprite replays."""
import argparse
import sys
import shutil
import tempfile
from pathlib import Path
from stage import HERE, NEXT, RT, WORK, module, files, require, read, prepare, wire
from apply import apply, CODE, j56

installer = sys.modules['apply']
sys.modules['apply'] = j56
checks = module(NEXT/'J56/check.py')
sys.modules['apply'] = installer
checks.WORK = WORK
g08 = module(NEXT/'G08/check.py')


def text(path): return path.read_text('utf8')


def section(source,a,b):
    start = source.index(a)
    return source[start:source.index(b,start)]


def probe(project, lab):
    case = project.parent
    # Actual campaign, service, store, projection, catalogs and both motion selectors. A second
    # compilation of just the views in Probe substitutes the Unity API calls, never game rules.
    for path in [*sorted((project/RT).rglob('*.cs')),*sorted((project/'Assets/Scripts/Characters').glob('*.cs'))]:
        out = case/path.relative_to(project)
        out.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,out)
    root = case/'Assets/Probe'
    root.mkdir()
    def write(name,s):
        s = s.replace('UnityEngine','ProbeUnity').replace('namespace DnfPixel.Adventure','namespace Probe')
        s = 'using DnfPixel.Adventure;\n'+s
        if lab: s = '#define DEVELOPMENT_BUILD\n'+s
        (root/name).write_bytes(s.encode())
    for path in [project/CODE/'WornBook.cs',project/CODE/'LayeredHeroSprites.cs',
                 *[project/j56.CODE/n for n in ('Wardrobe.cs','WardrobeMirror.cs','WardrobeLab.cs')]]:
        write(path.name,text(path).replace('DnfPixel.Adventure.WardrobeMirror','Probe.WardrobeMirror'))
    j49 = text(NEXT/'J49/Replay.cs')
    old = text(NEXT/'J56/Replay.cs')
    header = section(old,'using System;', 'using System.Web.')+'using UnityEngine;\nusing DnfPixel.Progression;\n'
    hud = text(project/CODE/'WornHud.cs')
    seats = section(hud,'        readonly AppearanceSession','        void RosterAppearance')
    body = section(old,'namespace DnfPixel.Adventure','        class Session')+seats+section(old,'        Session game=', '        static void Main')
    body = body.replace('BattleHeroArt.Outfit==0','Appearance.Look.Sleeve==0')
    body = body.replace('game.P.classId="summoner"; game.P.itemId="watchman_staff";','Setup("summoner");')
    body = body.replace('game.P.weapon=null; Click();','Require(game.Service.Unequip("weapon").Ok,"unequip"); Click();')
    body = body.replace('game.P.classId="swordsman";', 'Setup("swordsman");')
    body = body.replace('WornSkinId=="original" && world.Look==1','Appearance.SkinId=="original" && world.Look==1')
    write('MirrorReplay.cs',header+body+'    }\n}\n')
    mocks = section(j49,'namespace UnityEngine\n','    struct Rect')+section(j49,'    enum SpriteMeshType','    class Texture2D')
    mocks += old[old.index('    public struct Rect'):]+'\n'+section(j49,'namespace UnityEngine.Rendering','class Replay')
    mocks = mocks.replace('class Object','public class Object').replace('bool active = true;', 'bool activeSelf => active; public bool active = true;')
    mocks = mocks.replace('public class Texture2D','public class Texture2D : Object').replace('public class TextAsset','public class TextAsset : Object')
    mocks = mocks.replace('public static int alive;', 'public float x,y; public static int alive;').replace('return new Sprite();','return new Sprite {x=r.x,y=r.y};')
    mocks = mocks.replace('int sortingLayerID, sortingOrder, color;','int sortingLayerID, sortingOrder; public Color color;')
    mocks = mocks.replace('Color magenta, cyan;', 'Color white, magenta, cyan;')
    # The town's 224x168 IMGUI rectangle scales a one-pixel cell to 7/8 GUI units.
    mocks = mocks.replace('dst.width < 1 || dst.height < 1','dst.width < .875f || dst.height < .875f')
    mocks = mocks.replace('new JavaScriptSerializer { MaxJsonLength=8000000 }.Deserialize<T>(text)',
                           'System.Text.Json.JsonSerializer.Deserialize<T>(text,new System.Text.Json.JsonSerializerOptions { IncludeFields=true })')
    write('Unity.cs',header+mocks)
    shutil.copyfile(HERE/'Probe.cs',case/'Check.cs')
    g08.compile_and_run(case)


def validate(project, lab):
    before = files(project)
    require(before==read(project.parent/'j50-output.sha256'),'project changed')
    guids=set()
    for path in (project/'Assets').rglob('*'):
        if path.suffix=='.meta': continue
        guid = text(Path(str(path)+'.meta')).split('guid: ')[1][:32]
        require(len(guid)==32 and guid not in guids,path)
        guids.add(guid)
    require((project/j56.ART/'lab').exists()==lab,'unexpected lab dir')
    for root in [j56.ART,Path('Assets/Resources/P4/j50')]:
        for path in (project/root).rglob('index.json'):
            if not lab: require(all(k not in text(path) for k in ('"grip"','"off"','"key"','"sheet"')),path)
    checks.compile_campaign(project,lab)
    probe(project,lab)
    if lab: checks.pixels(project)
    require(before==files(project),'project changed during tests')
    print('PASS',len(guids),'GUIDs; verified project unchanged',flush=True)


def verify(staged=None):
    WORK.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(root,flush=True)
    if staged is None:
        staged = root/'source/Project'
        wire(prepare(),staged)
    require(staged.resolve()==staged and staged.is_relative_to(WORK),staged)
    for mode in ('release','development'):
        project = root/mode/'Project'
        lab = mode=='development'
        shutil.copytree(staged,project)
        apply(project,lab)
        validate(project,lab)
    from pixels import compare
    compare(root)


if __name__=='__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--source',type=Path)
    verify(args.parse_args().source)
