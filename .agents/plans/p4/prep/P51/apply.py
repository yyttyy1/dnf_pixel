"""Install P51 after P33/P34 in a disposable project copy. Never edit J26 itself."""
import argparse
import hashlib
from pathlib import Path
import sys
sys.dont_write_bytecode = True
from verify_packs import BASE, HERE, TMP, RES, RT, SLOTS, atlas, expose


def replace(content, anchor, change):
    if content.count(anchor) != 1:
        raise ValueError('Missing or ambiguous integration anchor: ' + anchor)
    return content.replace(anchor, change)


def street(source):
    for resident, skin in SLOTS.items():
        if source.count(f'"{resident}" => "{skin}"') != 1:
            raise ValueError('Review resident mapping: ' + resident)
    source = replace(source, '        static string DefaultSkin(', '        internal static string DefaultSkin(')
    source = replace(source, '                var image = Art(i, false);', '''                var image = Art(i, false);
                image = ResidentModView.Resolve(ResidentStories.People[i].id, DefaultSkin(ResidentStories.People[i].id), image, HasIdle[i]);''')
    source = replace(source, '            var story = residentThreads[index];', '''            var story = residentThreads[index];
            if (DrawResidentMods(index, ResidentStreet.DefaultSkin(npc.id))) return;''')
    source = replace(source, '            Label(417, 20, 446, npc.name + "  ·  " + npc.role, title);', '''            Label(417, 20, 276, npc.name + "  ·  " + npc.role, title);
            if (Button(700, 15, 172, "居民外观")) { residentModsOpen = true; return; }''')
    return source


def apply(project, guard_sha=None):
    project = project.resolve()
    if not project.is_relative_to(TMP.resolve()) or project.is_relative_to(BASE.resolve()):
        raise ValueError('Requires an isolated project copy under .agents/tmp, never J26 itself.')
    table = atlas(project, guard_sha)
    edits = {
        RES / 'ResidentStreet.cs': street,
        RT / 'Features/wardrobe/SkinModManifest.cs': expose,
        RT / 'Adventure/TownAtlas.cs': lambda s: replace(s, '            if (atlas == AtlasPage.Wardrobe) CloseWardrobe();',
            '''            if (atlas == AtlasPage.Wardrobe) CloseWardrobe();
            if (atlas == AtlasPage.Residents) CloseResidentMods();'''),
        RT / 'Adventure/M4Game.cs': lambda s: replace(s, '            ReleaseSkinMods();',
            '''            ReleaseSkinMods();
            ResidentModView.Release();'''),
    }
    planned = {}
    for path, edit in edits.items():
        file = project / path
        if not file.resolve().is_relative_to(project) or file.stat().st_nlink != 1:
            raise ValueError('Requires private copy: ' + str(path))
        raw = file.read_bytes()
        updated = edit(raw.decode('utf-8').replace('\r\n', '\n'))
        planned[file] = (updated.replace('\n', '\r\n') if b'\r\n' in raw else updated).encode('utf-8')
    new = {RES / f.name: f.read_bytes() for f in (HERE / 'Runtime/Features/residents').glob('*.cs')}
    new[RES / 'ResidentModAtlas.cs'] = table.encode('utf-8')
    for path in list(new):
        guid = hashlib.sha256(('dnf-p51/' + path.as_posix()).encode('ascii')).hexdigest()[:32]
        new[Path(str(path) + '.meta')] = f'fileFormatVersion: 2\nguid: {guid}\n'.encode('ascii')
    for path in new:
        file = project / path
        if file.exists() or not file.resolve().is_relative_to(project):
            raise FileExistsError(file)
    for path, data in new.items():
        with (project / path).open('xb') as target:
            target.write(data)
    for file, data in planned.items():
        file.write_bytes(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('--guard-sha', help='V14 only: trusted SHA256 for P62 06A, plus P45 effective outfit hook')
    args = parser.parse_args()
    apply(args.project, args.guard_sha)
