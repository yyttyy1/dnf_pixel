"""J34 M-SKIN. Stage on a separate copy; do not mutate the signed candidate."""
import argparse
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import shutil
import sys
import tempfile
import textwrap

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parents[1] / 'prep'
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-game-skin'
J34 = TMP / 'p4-j34'
PIN = 'a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78'
P91 = run_path(str(PREP / 'P91/join.py'))
RT, STYLE, ADV = (P91[k] for k in ('RT', 'STYLE', 'ADV'))
edit, add, file_ok = (P91[k] for k in ('edit', 'add', 'file_ok'))


def require(ok, reason):
    if not ok:
        raise ValueError(str(reason))


def hash_file(path):
    return sha256(path.read_bytes()).hexdigest()


def manifest():
    path = J34 / 'candidate.sha256'
    require(hash_file(path) == PIN, 'J34 manifest changed')
    return {Path(row[66:]): row[:64] for row in path.read_text('utf8').splitlines()}


def copy_base(destination):
    table = manifest()
    require(not destination.exists() and destination.resolve().is_relative_to(WORK), 'fresh M-SKIN copy required')
    for rel, pin in table.items():
        require(not rel.is_absolute() and '..' not in rel.parts, rel)
        target = destination / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(J34 / 'Project' / rel, target)
        require(hash_file(target) == pin, rel)
    return table


def replace_section(path, start, end, value):
    text = path.read_text('utf8')
    i = text.index(start)
    edit(path, text[i:text.index(end, i)], value)


def hook(project):
    # P34 owns the base renderer. P91 supplies staging and collision checks; J34 does
    # not have P80's three optional action pages or its SwordForms identifiers.
    shutil.copytree(PREP / 'P33/Runtime', project / RT, dirs_exist_ok=True)
    sys.path.insert(0, str(PREP / 'P34'))
    try:
        run_path(str(PREP / 'P34/apply.py'))['apply'](project)
    finally:
        sys.path.pop(0)
    add(project, STYLE / 'GameMirror.cs', (HERE / 'GameMirror.cs').read_bytes(), 'dnf-m-skin/')
    hud = project / ADV / 'CampaignHud.cs'
    replace_section(hud, '        void ChangeOutfit()', '        void StreetMap()', '')
    edit(hud, 'Button(900,41,168,"切换外观")) { ChangeOutfit();',
         'Button(900,41,168,"试衣镜")) { OpenFittingRoom();')
    panel = project / STYLE / 'SkinModPanel.cs'
    edit(panel, 'new SkinModStore(validate:', 'new SkinModStore(LocalClothesRoot,validate:')
    edit(panel, '"已穿戴："+(wornMod?.Pack.Name ?? "原装")',
         '"已穿戴："+(wornMod?.Failed == true ? "原装（包失效）" : wornMod?.Pack.Name ?? "原装")')
    wardrobe = project / STYLE / 'Wardrobe.cs'
    replace_section(wardrobe, '        void SwitchWardrobeSleeve()', '        void WearWardrobe(', '')
    edit(wardrobe, 'modPage = false;', 'modPage = tonePage = false;')
    edit(wardrobe, 'Label(26,359,360,WornLabel,small);', 'DrawEquippedLook();')
    replace_section(wardrobe, '            if (Button(438,11,214,"服装与肤色"', '            if (modPage)',
                    '            DrawMirrorTabs();\n')
    body = wardrobe.read_text('utf8')
    i = body.index('            if (IsSwordLook)', body.index('void DrawWardrobeOptions()'))
    k = body.index('            Label(438,125,440,"皮肤颜色",body);', i)
    j = body.index('            bool dirty =', k)
    clothes = textwrap.indent(body[i:k], '    ')
    tones = textwrap.indent(body[k:j], '    ').replace('Label(438,125,440,"皮肤颜色",body);',
        'Label(438,80,440,"仅调整当前角色的肤色，衣装与武器不变。",small,64);')
    edit(wardrobe, body[i:j], '''            if (!tonePage)
            {
''' + clothes + '''                Label(438,143,440,"从「皮肤 Mod」选择本机衣装，或切到「皮肤颜色」调整肤色。",small,90);
            }
            else
            {
''' + tones + '''            }
''')
    edit(wardrobe, 'GUI.enabled = enabled && previewReady;', 'GUI.enabled = enabled && previewReady && !ModLocked;')
    edit(wardrobe, '"皮肤 Mod 图像不可用，已显示原装。";', 'draftMod.Pack.Name + " 图像不可用，已显示原装。";')
    sprite = project / RT / 'Features/j50/LayeredHeroSprites.cs'
    edit(sprite, 'group.sortingLayerID = fallback.sortingLayerID;',
         'book.PrepareCloth(worn.Mod);\n            group.sortingLayerID = fallback.sortingLayerID;')
    edit(sprite, 'worn.Mod?.Get(book.Source,i,id)', 'book.ClothLayer(i)')
    edit(project / RT / 'Features/j51/WornActions.cs',
         'foreach (int i in Behind ? Reverse : Normal) Source.Paint(rect,Id[i],flip,mod?.Get(Source,i,Id[i]));',
         'PrepareCloth(mod);\n            foreach (int i in Behind ? Reverse : Normal) Source.Paint(rect,Id[i],flip,ClothLayer(i));')


def apply(project):
    p = Path(project).absolute()
    require(not sys.flags.optimize and p.name == 'Project' and p.resolve(strict=True) == p and
            p.is_relative_to(WORK) and not any((d / 'candidate.sha256').exists() for d in (p, *p.parents)
                                              if d.is_relative_to(WORK)), 'only fresh M-SKIN work copies')
    require(not (p / STYLE / 'SkinModStore.cs').exists(), 'already installed')
    table = manifest()
    required = {rel for rel, _ in P91['sources'](12) if rel in table}
    required.add(ADV / 'CampaignHud.cs')
    with tempfile.TemporaryDirectory(dir=p.parent, prefix='stage-') as folder:
        stage = Path(folder) / 'Project'
        for rel in sorted(required):
            file_ok(p / rel)
            require(hash_file(p / rel) == table[rel], 'J34 input changed: ' + str(rel))
            (stage / rel.parent).mkdir(exist_ok=True, parents=True)
            shutil.copyfile(p / rel, stage / rel)
        hook(stage)
        changes = {}
        for file in sorted(stage.rglob('*')):
            if not file.is_file():
                continue
            rel = file.relative_to(stage)
            file_ok(p / rel)
            original = table.get(rel) if rel in required else None
            require((hash_file(p / rel) if (p / rel).exists() else None) == original,
                    'collision or input drift: ' + str(rel))
            if hash_file(file) != original:
                changes[rel] = file.read_bytes()
    for rel, payload in changes.items():
        with (p / rel).open('wb' if rel in required else 'xb') as output:
            output.write(payload)
    return [p / rel for rel in changes]


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project', type=Path)
    print('M-SKIN files:', len(apply(cli.parse_args().project)))
