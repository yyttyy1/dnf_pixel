"""Isolated, offline compilation and click/render replay. Never launches Unity."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from PIL import Image, ImageChops
from join import HERE, J34, PREP, RT, ADV, WORK, apply, copy_base, hash_file, require

SDK = Path(shutil.which('dotnet')).resolve().parent
CSC = max((SDK / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
OFFLINE = J34 / 'run-26m92u4k/offline'


def compile_cs(folder, name, flags, files):
    folder.mkdir(exist_ok=True, parents=True)
    rsp = folder / (name + '.rsp')
    lines = ['-utf8output'] + flags + ['"' + f.as_posix() + '"' for f in sorted(files)]
    rsp.write_text('\n'.join(lines) + '\n', 'utf-8-sig')
    subprocess.run(['dotnet', CSC, '-noconfig', '@' + rsp.name], cwd=folder, check=True)


def compile_game(p):
    for dev in (False, True):
        folder = p.parent / ('development' if dev else 'player-code')
        for name, source in [('DnfPixel.Characters', 'Assets/Scripts/Characters'), ('DnfPixel.Campaign', RT)]:
            options = (OFFLINE / (name + '.rsp')).read_text('utf-8-sig').splitlines()
            flags = [x for x in options if x.startswith('-') and not x.endswith('/DnfPixel.Characters.dll"')]
            require('-langversion:9.0' in flags and '-out:' + name + '.dll' in flags, name)
            if dev:
                flags.append('-define:DEVELOPMENT_BUILD')
            if source == RT:
                flags.append('-r:DnfPixel.Characters.dll')
            files = list((p / source).rglob('*.cs'))
            compile_cs(folder, name, flags, files)
        dll = folder / 'DnfPixel.Campaign.dll'
        code = dll.read_bytes()
        require((b'DrawWardrobeLab' in code) == dev and b'OpenFittingRoom' in code and
                '皮肤 Mod'.encode('utf-16-le') in code, 'wrong interface in build')
        print('PASS', folder.name, len(files), 'Campaign sources', hash_file(dll), flush=True)


def part(path, start, end=None):
    text = path.read_text('utf8')
    i = text.index(start)
    return text[i:text.index(end, i) if end else None]


def replay_sources(p, dest):
    src = p / RT
    files = []
    for name in ('Progression', 'Combat', 'World', 'SoloTrial', 'Eraser', 'Input', 'Adventure', 'Features'):
        for file in (src / name).rglob('*.cs'):
            if name == 'Features' and file.parent.name not in {
                    'bounty','duel','boss1','finale','forge','guide','j01','j09','j28','lan','lobby','residents',
                    'roster','story','wardrobe','j50','j51','j52','hero'}:
                continue
            if file.stem in {'JournalHud','OutfitBook','SummonBar','TrialCues','QuayHud','QuayPanel',
                             'QuayEndpoint','RailCopperLink','Homecoming'}:
                continue
            if 'UnityEngine' not in file.read_text('utf8') or file.parent.name in {'wardrobe','j50','j51'}:
                files.append(file)
    # Only Unity value types, native rendering and resource loading come from the P34 shell.
    shell = part(PREP/'P34/Probe.cs','using System;', 'namespace DnfPixel.Progression')
    for a,b in [('static class GUI','static partial class GUI'), ('class Texture2D :', 'partial class Texture2D :'),
                ('class Application {', 'class Application { internal static bool isEditor => true;'),
                ('bool alpha) => draws.Add(texture);', 'bool alpha) => Record(rect,texture,uv);'),
                ('header.AsSpan(20))) as T;', 'header.AsSpan(20))){name=name} as T;')]:
        require(shell.count(a) == 1, a)
        shell = shell.replace(a,b)
    shell += part(PREP/'P91/Draw.cs','    static partial class GUI','        internal static void DrawTexture(').replace(
        '    static partial class GUI','namespace UnityEngine { static partial class GUI')+'    } }\n'
    (dest/'Renderer.cs').write_text(shell, 'utf8')
    files.append(dest/'Renderer.cs')
    # Keep the actual handlers, gear comparison, mirror dispatch and close behavior.
    hud, atlas = p / ADV / 'CampaignHud.cs', p / ADV / 'TownAtlas.cs'
    ui = '''using System;
using System.Linq;
using System.IO;
using System.Collections.Generic;
using DnfPixel.Input;
using DnfPixel.Combat;
using DnfPixel.Progression;
using UnityEngine;
namespace DnfPixel.Adventure { public sealed partial class M4Game {
'''
    ui += part(p / RT / 'Features/roster/RosterHud.cs','        string RosterId =>','        void RosterPick')
    ui += part(p / ADV / 'M4Game.cs','        void SyncPanel()', '        void DrawStage()')
    ui += part(hud, '        string gearSlot =', '    }\n}')
    ui += part(atlas, '        enum AtlasPage', '        // Never steal')
    ui += part(atlas, '        bool TestSeatLocked(', '        bool TickAtlas(')
    ui += part(atlas, '        void DrawAtlas()','    }\n}')
    ui += '        void HudEntry()\n        {\n'
    ui += '\n'.join(line for line in hud.read_text('utf8').splitlines()
                    if '"试衣镜"' in line or '"冒险册"' in line)
    ui += '\n        }\n    }\n    internal sealed partial class TownCanvas {\n'
    ui += part(p / ADV / 'TownCanvas.cs','        internal void Outfit(', '        internal void Draw(')
    ui += '    }\n}\n'
    ui += part(p / ADV / 'QuayRoom.cs', 'namespace DnfPixel.Expedition', 'namespace DnfPixel.Adventure')
    (dest / 'GameHooks.cs').write_text(ui,'utf8')
    return files + [dest/'GameHooks.cs', HERE/'Probe.cs']


def replay(p):
    folder = Path(tempfile.mkdtemp(prefix='probe-', dir=p.parent))
    refs = max((SDK/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    flags = ['-nologo','-nostdlib+','-langversion:latest','-target:exe','-out:Probe.dll','-nowarn:0649,0414']
    flags += ['-r:"'+dll.as_posix()+'"' for dll in sorted(refs.glob('*.dll'))]
    files = replay_sources(p, folder)
    compile_cs(folder, 'Probe', flags, files)
    (folder / 'Probe.runtimeconfig.json').write_text(json.dumps({'runtimeOptions':{'tfm':'net8.0',
        'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}),'utf8')
    shutil.copytree(PREP/'P35/Mods', folder/'local-appearance/Mods')
    log = subprocess.run(['dotnet','Probe.dll',p/'Assets'], cwd=folder, check=True, stdout=subprocess.PIPE)
    print(log.stdout.decode('utf8'), flush=True)
    (p.parent / 'replay.txt').write_bytes(log.stdout)
    compare_images(p,folder)
    return folder


def compare_images(p,folder):
    result = Image.new('RGB',(5*160,2*164),'#2b293e')
    for row,actor in enumerate(('swordsman','summoner')):
        previous = None
        for col,state in enumerate(('plain','dressed','tone','equipped','empty')):
            image = Image.new('RGBA',(256,192),'#272338')
            for line in (folder/f'{actor}-{state}.tsv').read_text('utf8').splitlines():
                name,*data = line.split('\t')
                w,h,x,y,dw,dh,u,v = map(int,data)
                if name.endswith('.rgba'):
                    page = Image.frombytes('RGBA',(w,h),(folder/name).read_bytes()).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                else:
                    with Image.open(p/'Assets/Resources'/(name+'.png')) as source:
                        page = source.convert('RGBA')
                require(page.size==(w,h),'page size')
                image.alpha_composite(page.crop((u,h-v-dh,u+dw,h-v)),(x,y))
            tile = image.crop((48,28,208,192)).convert('RGB')
            if previous is not None:
                require(ImageChops.difference(previous,tile).getbbox(),actor+' no visible difference: '+state)
            previous = tile
            result.paste(tile,(col*160,row*164))
    result.resize((1600,656),Image.Resampling.NEAREST).save(p.parent/'comparison.png')
    print('PASS both rows: original / local clothing / tone / new weapon / unarmed',flush=True)


def snapshot(root):
    return {f.relative_to(root): hash_file(f) for f in root.rglob('*') if f.is_file()}


def main():
    WORK.mkdir(exist_ok=True, parents=True)
    case = Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print('M-SKIN',case,flush=True)
    p = case / 'Project'
    before = copy_base(p)
    delta = {f.relative_to(p):hash_file(f) for f in apply(p)}
    require(snapshot(p) == {**before, **delta}, 'unexpected changes')
    (case/'delta.sha256').write_bytes(''.join(f'{v}  {k.as_posix()}\n' for k,v in sorted(delta.items())).encode())
    try:
        apply(p)
    except ValueError as e:
        require('already installed' in str(e), e)
    else:
        raise AssertionError('double installation')
    compile_game(p)
    replay(p)
    restored = case/'rollback'
    for rel in before:
        (restored/rel.parent).mkdir(parents=True,exist_ok=True)
        shutil.copyfile((J34/'Project' if rel in delta else p) / rel, restored/rel)
    require(snapshot(restored)==before and snapshot(p)=={**before,**delta},'rollback or replay drift')
    print('PASS',len(before),'base,',len(delta),'changes, rollback and replay stable',hash_file(case/'delta.sha256'))


if __name__=='__main__':
    main()
