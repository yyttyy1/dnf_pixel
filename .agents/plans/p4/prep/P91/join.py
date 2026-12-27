"""Optional, post-assembly appearance overlay for an unsigned P80/P88 copy."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
TMP = HERE.parents[3]/'tmp'
WORK = TMP/'p4-prep-p91'
RT = Path('Assets/Campaign/Runtime')
ADV = RT/'Adventure'
RES = RT/'Features/residents'
STYLE = RT/'Features/wardrobe'
FEST = RT/'Features/lanternTown/LanternView.cs'
BASE = Path('Assets/Resources/TownV02/town_base.bytes')
GUARD = 'fab6093fbebdfdb57e44e2b034139333352d95fc0f0e03b9c56b975173dbc9fb'
J30 = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'


def need(test, why):
    if not test:
        raise ValueError('P91: '+str(why))


def digest(data):
    return sha256(data).hexdigest()


def edit(file, old, new):
    raw = file.read_bytes()
    sep = b'\r\n' if b'\r\n' in raw else b'\n'
    a, b = [value.encode().replace(b'\n', sep) for value in (old, new)]
    need(raw.count(a) == 1, f'{file.name}: missing or ambiguous {old}')
    file.write_bytes(raw.replace(a,b))


def add(project, path, data, prefix):
    file = project/path
    guid = digest((prefix+path.as_posix()).encode())[:32]
    for dest, payload in ((file,data), (Path(str(file)+'.meta'), f'fileFormatVersion: 2\nguid: {guid}\n'.encode())):
        with dest.open('xb') as output:
            output.write(payload)


def sources(version):
    # P34/j26.json is deliberately left intact. Lock every P80 page, importer and
    # index, including the new sword effects and both sets of summoner orders.
    for line in (HERE/'atlas.sha256').read_text('utf8').splitlines():
        yield Path(line[66:]), line[:64]
    for file in re.findall(r'^--- a/(.+)$', (PREP/'P34/runtime.patch').read_text('utf8'), re.M):
        yield Path(file), None
    if version >= 13:
        for skin in ('01A','02B','03B','04A','05B','06B'):
            yield Path('Assets/Resources/P4/idle')/(skin+'.png'), None
        yield ADV/'TownAtlas.cs', None
        yield RES/'ResidentStreet.cs', None
    if version >= 14:
        yield Path('Assets/Resources/P4/idle/06A.png'), GUARD
        for key in (FEST, BASE, ADV/'TownCanvas.cs', ADV/'CampaignHud.cs'):
            yield key, None


def skin(project):
    for file in (PREP/'P33/Runtime/Features/wardrobe').glob('SkinMod*.cs*'):
        with (project/STYLE/file.name).open('xb') as writer:
            writer.write(file.read_bytes())
    patch = (PREP/'P34/runtime.patch').read_bytes().replace(b'\r\n',b'\n')
    for opts in (['--check'], []):
        subprocess.run(['git','apply','--no-index','--whitespace=error',*opts,'-'], cwd=project,
                       input=patch, check=True, env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(project.parent)))
    for file in (PREP/'P34/Runtime/Features/wardrobe').glob('*.cs'):
        add(project, STYLE/file.name, file.read_bytes(), 'dnf-p34/')
    mirror = project/STYLE/'WardrobeMirror.cs'
    edit(mirror, '[NonSerialized] internal string Cloth;',
         '[NonSerialized] internal string Cloth;\n            [NonSerialized] internal bool MissingExtension;')
    edit(mirror, '''if (!p.texture || p.texture.width != p.w || p.texture.height != p.h)
                        throw new InvalidOperationException();''', '''if (!p.texture || p.texture.width != p.w || p.texture.height != p.h)
                    {
                        if (!WornBook.IsExtension(path,i)) throw new InvalidOperationException();
                        p.texture = null;
                        a.MissingExtension = true;
                    }''')
    edit(project/RT/'Features/j50/WornBook.cs', '=> Compose(a,FrameAt(a,clip,slot),',
         '=> !(a?.MissingExtension == true && RequiresExtension(clip,slot)) &&\n                Compose(a,FrameAt(a,clip,slot),')
    key = STYLE/'OptionalMotion.cs'
    add(project, key, (HERE/'Runtime/Features/wardrobe'/key.name).read_bytes(), 'dnf-p91/')


def residents(project, festival):
    p51 = run_path(str(PREP/'P51/verify_packs.py'))
    table = p51['atlas'](project, GUARD if festival else None)
    add(project, RES/'ResidentModAtlas.cs', table.encode(), 'dnf-p51/')
    for file in (PREP/'P51/Runtime/Features/residents').glob('*.cs'):
        add(project, RES/file.name, file.read_bytes(), 'dnf-p51/')
    manifest = project/STYLE/'SkinModManifest.cs'
    manifest.write_bytes(p51['expose'](manifest.read_text('utf8')).encode())
    street = project/RES/'ResidentStreet.cs'
    for npc, skin in p51['SLOTS'].items():
        need(street.read_text('utf8').count(f'"{npc}" => "{skin}"') == 1, npc)
    edit(street, 'static string DefaultSkin(', 'internal static string DefaultSkin(')
    if festival:
        # P45 owns costume selection. Respect a missing 06A instead of leaking 06B's mod.
        edit(project/FEST, '// P51 optional skin resolver\n            return image;',
             'return ResidentModView.Resolve(id, skin, image, idle);')
        active = 'ResidentStreet.ActiveSkin(npc.id, world.GuardInFestivalDress)'
    else:
        edit(street, 'var image = Art(i, false);', '''var id = ResidentStories.People[i].id;
                var image = ResidentModView.Resolve(id, DefaultSkin(id), Art(i, false), HasIdle[i]);''')
        active = 'ResidentStreet.DefaultSkin(npc.id)'
    edit(street, 'var story = residentThreads[index];', f'''var story = residentThreads[index];
            var currentSkin = {active};
            if (DrawResidentMods(index, currentSkin)) return;''')
    edit(street, 'Label(417, 20, 446, npc.name + "  ·  " + npc.role, title);', '''Label(417, 20, 276, npc.name + "  ·  " + npc.role, title);
            if (currentSkin != null && Button(700, 15, 172, "居民外观")) { residentModsOpen = true; return; }''')
    edit(project/ADV/'TownAtlas.cs', 'if (atlas == AtlasPage.Wardrobe) CloseWardrobe();',
         'if (atlas == AtlasPage.Wardrobe) CloseWardrobe();\n            if (atlas == AtlasPage.Residents) CloseResidentMods();')
    edit(project/ADV/'M4Game.cs', 'ReleaseSkinMods();', 'ReleaseSkinMods();\n            ResidentModView.Release();')


def private(project):
    p = Path(project).absolute()
    need(p.name == 'Project' and p.is_relative_to(TMP) and p.resolve(strict=True) == p, 'private Project required')
    need(re.fullmatch(r'p4-prep-p(?:88|91)|p4-m-town|p4-v1[45]-join', p.relative_to(TMP).parts[0]), 'wrong owner')
    need(not any((d/'candidate.sha256').exists() for d in (p,*p.parents) if d.is_relative_to(TMP)), 'frozen candidate')
    return p


def file_ok(path):
    need(path.resolve() == path and not path.is_symlink() and
         (not path.exists() or (path.is_file() and path.stat().st_nlink == 1)), path)


def stage(project, temp, version):
    before = {}
    for rel, pin in sources(version):
        src = project/rel
        need(not rel.is_absolute() and '..' not in rel.parts, rel)
        file_ok(src)
        data = src.read_bytes()
        need(not pin or digest(data) == pin, 'P80 atlas drift '+str(rel))
        before[rel] = data
        (temp/rel.parent).mkdir(exist_ok=True,parents=True)
        (temp/rel).write_bytes(data)
    skin(temp)
    if version >= 13:
        residents(temp,version >= 14)
    if version >= 14:
        run_path(str(PREP/'P52/apply_town.py'))['apply'](temp)
    for path, data in run_path(str(PREP/'P34/cloth.py'))['generate'](temp):
        add(temp,path.relative_to(temp),data,'dnf-p34/')
    changes = {}
    for file in sorted(temp.rglob('*')):
        if file.is_file():
            rel = file.relative_to(temp)
            data = file.read_bytes()
            if before.get(rel) != data:
                changes[rel] = data
    for rel in before.keys() | changes.keys():
        target = project/rel
        file_ok(target)
        need((target.read_bytes() if target.exists() else None) == before.get(rel), 'collision or changed input: '+str(rel))
    return before, changes


def apply(project, version=15):
    """Install once on a fresh copy, after all gameplay layers. Return absolute paths."""
    need(version in (12,13,14,15) and not sys.flags.optimize, 'expected 12..15; run without -O')
    p = private(project)
    need(digest((TMP/'p4-j30/candidate.sha256').read_bytes()) == J30, 'J30 manifest drift')
    need((p/RT/'Combat/OrderState.cs').is_file() and (p/RT/'Combat/SwordForms.cs').is_file(), 'P80 required')
    need((p/FEST).exists() == (version >= 14), 'wrong version for P45')
    need(not (p/STYLE/'SkinModStore.cs').exists(), 'already applied')
    need(not (p/RT/'Features/townMods').exists(), 'townMods collision')
    with TemporaryDirectory(dir=p.parent, prefix='p91-') as temp:
        before, delta = stage(p, Path(temp)/'Project', version)
    for rel, data in delta.items():
        out = p/rel
        out.parent.mkdir(exist_ok=True, parents=True)
        with out.open('wb' if rel in before else 'xb') as stream:
            stream.write(data)
    return [p/rel for rel in delta]


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project', type=Path)
    cli.add_argument('--version',type=int, default=15, choices=[12,13,14,15])
    args = cli.parse_args()
    print('P91 files:',len(apply(args.project, args.version)))
