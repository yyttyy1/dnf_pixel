"""Add town comparison to a private J34 + Entry, optionally after Hub. No Unity launch."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
from PIL import Image
import io
import sys

HERE = Path(__file__).resolve().parent
UI = HERE.parent
P4 = UI.parent
TMP = P4.parents[1] / 'tmp'
RT = Path('Assets/Campaign/Runtime/Adventure')
TOWN = Path('Assets/Resources/TownV02')
STYLES = ('Spring','Harbor','Snow','Lantern')


def replacements(hub):
    gate = '!HubAllowed(next)' if hub else 'next != AtlasPage.EchoHunt && (uint)next >= AtlasNames.Length'
    return {
        'TownAtlas.cs': [
            (f'if ({gate}) return;', f'if (next != TownStylePage && {gate}) return;'),
            ('            atlas = next;', '''            if (atlas == TownStylePage) canvas.ReleasePreviews();
            atlas = next;
            if (atlas == TownStylePage) styleNotice = null;'''),
            ('            if (PreferencesFrame()) return true;', '''            if (PreferencesFrame()) return true;
            if (atlas == TownStylePage) { TownStyleKeys(); return true; }'''),
            ('            if (atlas == AtlasPage.EchoHunt) { DrawEchoHunt(); return; }', '''            if (atlas == TownStylePage) { DrawTownStyle(); return; }
            if (atlas == AtlasPage.EchoHunt) { DrawEchoHunt(); return; }''')],
        'CampaignHud.cs': [
            ('                Label(38,28,312,game.Ended ? "旅程已完成" : "暮铃镇   /   剑士",title);', '''                Label(33,28,188,game.Ended ? "旅程已完成" : "暮铃镇 · 剑士",title);
                if (Button(219,25,128,"城镇风格")) { SetAtlas(TownStylePage); return; }''')],
        'M4Game.cs': [('                canvas = new TownCanvas();', '''                canvas = new TownCanvas();
                canvas.LoadStyle(DataFolder);''')],
        'TownCanvas.cs': [
            ('GUI.DrawTextureWithTexCoords(dest,maps[i],uv,true);','GUI.DrawTextureWithTexCoords(dest,i == 0 ? StyleBase() : maps[i],uv,true);'),
            ('internal void Overview(WorldDriver world)', 'internal void Overview(WorldDriver world, bool preview = false)'),
            ('GUI.DrawTexture(r,maps[i]);','GUI.DrawTexture(r,i == 0 ? StyleBase(preview) : maps[i]);'),
            ('            GUI.color=new Color32(22,29,42,91);', '''            if (preview) return;
            GUI.color=new Color32(22,29,42,91);'''),
            ('            DisposeQuay();','            ReleasePreviews(true);\n            DisposeQuay();')]
    }


def additions():
    files = {RT / f.name: f.read_bytes() for f in sorted((HERE/'Runtime').glob('*.cs'))}
    for style in STYLES:
        data = (UI/('Town'+style)/'town_base.png').read_bytes()
        with Image.open(io.BytesIO(data)) as image:
            if (image.format != 'PNG' or image.size != (1536,864) or image.mode not in ('RGB','RGBA')
                    or image.is_animated or image.convert('RGBA').getchannel('A').getextrema() != (255,255)):
                raise ValueError('Bad town asset: ' + style)
        files[TOWN / f'town_style_{style.lower()}.bytes'] = data
    if len({v for k,v in files.items() if k.suffix == '.bytes'}) != 4:
        raise ValueError('Duplicate scenes')
    for name in list(files):
        guid = sha256(('DnfPixel/TownSwitch/'+name.as_posix()).encode()).hexdigest()[:32]
        meta = f'fileFormatVersion: 2\nguid: {guid}\n'
        if name.suffix == '.bytes':
            meta += 'TextScriptImporter:\n  externalObjects: {}\n  userData:\n  assetBundleName:\n  assetBundleVariant:\n'
        files[Path(str(name)+'.meta')] = meta.encode()
    return files


def apply(project, reverse=False, check=False):
    project = Path(project).resolve(strict=True)
    if not project.is_relative_to(TMP) or project.relative_to(TMP).parts[0] not in (
            'p4-ui-townswitch','p4-ui-hub','p4-win-sword','p4-sword-qa','p4-ui-route'):
        raise ValueError('Use a private copy of J34 + Entry under .agents/tmp')
    hub = (project / RT.parent / 'Features/Market/TownHub.cs').is_file()
    delta = {}
    for name, edits in replacements(hub).items():
        target = project / RT / name
        if target.resolve(strict=True) != target or target.stat().st_nlink != 1:
            raise ValueError('Not a private source: '+name)
        data = target.read_bytes().decode('utf8')
        for a,b in edits:
            if reverse:
                a,b = b,a
            if data.count(a) != 1 or b in data and a not in b and b not in a:
                raise ValueError(name+' anchor: '+a)
            if not reverse and b in data:
                raise ValueError(name+' already installed')
            data = data.replace(a,b)
        delta[target] = data.encode()
    new = additions()
    for name, content in new.items():
        target = project / name
        if target.resolve() != target or (target.exists() and target.stat().st_nlink != 1):
            raise ValueError('Not a private destination: '+str(name))
        if reverse:
            if target.read_bytes() != content:
                raise ValueError('Refuse to remove changed file: '+str(name))
        elif target.exists():
            raise FileExistsError(target)
        delta[target] = None if reverse else content
    if not check:
        for target, data in delta.items():
            if data is None:
                target.unlink()
            else:
                target.write_bytes(data)
    return {f.relative_to(project).as_posix():sha256(data).hexdigest() if data is not None else None
            for f,data in delta.items()}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--project', required=True, type=Path)
    parser.add_argument('--reverse', action='store_true')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    print('PASS town styles', len(apply(args.project, args.reverse, args.check)))
