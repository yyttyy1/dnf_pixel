"""Install after P33/P34, P51 and P45 on a disposable v1.4 project copy."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Review hook: '+old)
    return text.replace(old, new)


def apply(project):
    project = Path(project).resolve(strict=True)
    if project.name != 'Project' or not project.is_relative_to(TMP) or not project.relative_to(TMP).parts[0].startswith(('p4-prep-p','p4-v14-','p4-v15-','p4-m-town')):
        raise ValueError('Use a disposable .agents/tmp/.../Project')
    slots = json.loads((HERE/'slots.json').read_bytes())
    basis = slots.pop('basis')
    if sha256(json.dumps(slots, separators=(',', ':')).encode()).hexdigest() != basis:
        raise ValueError('Invalid slot index')
    if sha256((project/'Assets/Resources/TownV02/town_base.bytes').read_bytes()).hexdigest() != slots['map']:
        raise ValueError('Review town art and rebuild basis')
    rt = project/RT
    for f, api in [('residents/ResidentModChoice.cs', 'string directory, string key, string label'),
                   ('wardrobe/SkinModManifest.cs', 'internal static string Json('),
                   ('lanternTown/LanternView.cs', 'Texture2D FestivalTexture(')]:
        if api not in (rt/'Features'/f).read_text('utf8'):
            raise ValueError('Missing dependency: '+api)
    edits = {}

    def patch(src, pairs):
        file = rt/'Adventure'/src
        if not file.resolve().is_relative_to(project) or file.stat().st_nlink != 1:
            raise ValueError('Expected a private copy: '+src)
        raw = file.read_bytes()
        s = raw.decode('utf8').replace('\r\n', '\n')
        for old, new in pairs:
            s = replace(s, old, new)
        edits[file] = (s.replace('\n','\r\n') if b'\r\n' in raw else s).encode()

    patch('TownCanvas.cs', [
        ('internal TownCanvas()\n        {', '''internal bool TownLampVisible(WorldDriver world) => FestivalTexture(world.StreetLamps);
        internal TownCanvas()
        {'''),
        ('maps[i]=Load("town_"+Layers[i],1536,864);', 'maps[i]=Load("town_"+Layers[i],1536,864);\n            LoadScenery();'),
        ('Paint(0);\n            if (s.BridgeOpen)', '''Paint(0);
            townArt.Draw(Scenery?.Active, world.MapId, TownLampVisible(world), -2*f.X, -2*f.Y, 2);
            if (s.BridgeOpen)'''),
        ('Paint(0);\n            if(s.BridgeOpen)', '''Paint(0);
            townArt.Draw(Scenery?.Active, world.MapId, FestivalTexture(scene), left, top, scale);
            if(s.BridgeOpen)'''),
        ('DisposeQuay();', 'ClearScenery();\n            DisposeQuay();')])
    patch('CampaignHud.cs', [('canvas.Overview(world);', '''if (Button(718,25,192,"镇景 Mod")) { OpenTownMods(); return; }
            canvas.Overview(world);''')])
    patch('TownAtlas.cs', [
        ('EchoHunt = 102 }', 'EchoHunt = 102, TownMods = 152 }'),
        ('atlas = next;', 'if (atlas == AtlasPage.TownMods) canvas.Sample.Dispose();\n            atlas = next;'),
        ('case AtlasPage.Guide: DrawGuide(area); break;', '''case AtlasPage.TownMods: DrawTownMods(); break;
                    case AtlasPage.Guide: DrawGuide(area); break;''')])
    out = rt/'Features/townMods'
    if out.exists() or not out.resolve().is_relative_to(project):
        raise ValueError('Invalid or duplicate town Mod installation')
    additions = {}
    for src in [HERE/'Runtime/Features/townMods', *sorted((HERE/'Runtime/Features/townMods').glob('*.cs'))]:
        dest = rt/src.relative_to(HERE/'Runtime')
        guid = sha256(('dnf-p52/'+dest.relative_to(project).as_posix()).encode()).hexdigest()[:32]
        meta = f'fileFormatVersion: 2\nguid: {guid}\n'
        if src.is_dir(): meta += 'folderAsset: yes\n'
        else: additions[dest] = src.read_bytes()
        additions[Path(str(dest)+'.meta')] = meta.encode()
    if any(f.exists() for f in additions): raise FileExistsError('P52 output already exists')
    out.mkdir()
    for f, data in additions.items():
        with f.open('xb') as s: s.write(data)
    for f, data in edits.items(): f.write_bytes(data)
    return list(additions) + list(edits)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    print(len(apply(parser.parse_args().project)), 'P52 files installed or changed')
