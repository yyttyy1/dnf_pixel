"""Assemble an overlay, never write into the supplied project or art packages."""
from pathlib import Path
import argparse
import difflib
import hashlib
import json
import re
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3] / 'tmp/p4-prep-p07'
PROJECT = TEMP.parent / 'p4-j16/Project'
RUNTIME = Path('Assets/Campaign/Runtime')
ART = {'mine': 'P04', 'rift': 'P05', 'court': 'P06'}


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=PROJECT, help='Read-only J16 compatible baseline')
    parser.add_argument('--art', choices=ART, nargs='+', default=[], help='Require these original packages')
    return parser.parse_args()


def wire(source, dest):
    view = RUNTIME / 'Adventure/CombatSliceView.cs'
    entry = RUNTIME / 'Adventure/M4Game.cs'
    edits = {
        view: [
            ('private readonly MonsterSkillFx monsterFx;', 'private readonly ChapterSkillFx chapterFx;'),
            ('monsterFx = new MonsterSkillFx(root);', 'chapterFx = new ChapterSkillFx(root);'),
            ('internal void OnMonsterSignal(CombatEvent e) => monsterFx.Signal(e);',
             'internal void OnChapterSignal(BattleSimulation battle, CombatEvent e) => chapterFx.Signal(battle, e);'),
            ('monsterFx.Draw(battle, stopped);', 'chapterFx.Draw(battle);'),
            ('if (!visible) { mine.Clear(); rift.Clear(); court.Clear(); monsterFx.Clear(); }', 'if (!visible) chapterFx.Clear();'),
            ('monsterFx.Dispose(); motion.Dispose(); monsters.Dispose(); scenery.Dispose();', 'chapterFx.Dispose();'),
        ],
        entry: [('game.Signal += view.OnMonsterSignal;', 'game.Signal += e => view.OnChapterSignal(game.Battle, e);')]
    }
    diff = []
    for path, pairs in edits.items():
        original = (source / path).read_bytes().decode('utf-8')
        text = original
        for before, after in pairs:
            pattern = rf'(?m)^([ \t]*){re.escape(before)}(\r?\n)'
            text, count = re.subn(pattern, rf'\g<0>\g<1>{after}\g<2>', text)
            if count != 1 or text.count(after) != 1:
                raise ValueError(f'{path}: expected one clean hook: {before}')
        (dest / path).parent.mkdir(parents=True, exist_ok=True)
        (dest / path).write_bytes(text.encode('utf-8'))
        diff.extend(difflib.unified_diff(original.splitlines(True), text.splitlines(True),
                                         'a/' + path.as_posix(), 'b/' + path.as_posix()))
    return ''.join(diff)


def meta(project, overlay, path, template, supplied=None):
    out = overlay / (str(path) + '.meta')
    original = supplied and supplied.is_file()
    if original:
        content = supplied.read_text(encoding='utf-8-sig')
    else:
        src = (project / (str(template) + '.meta')).read_text(encoding='utf-8')
        guid = uuid.uuid5(uuid.NAMESPACE_URL, 'dnf-pixel/chapterfx/' + path.as_posix()).hex
        content = re.sub('(?m)^guid: [a-f0-9]{32}$', 'guid: ' + guid, src)
    if len(re.findall('(?m)^guid: [a-f0-9]{32}$', content)) != 1:
        raise ValueError(f'Invalid meta template: {template}')
    if path.suffix == '.png':
        if not original:
            content = re.sub('maxTextureSize: 2048', 'maxTextureSize: 4096', content)
        for keyword in ['enableMipMap: 0', 'filterMode: 0', 'nPOTScale: 0', 'textureCompression: 0']:
            if keyword not in content:
                raise ValueError(keyword)
    out.write_bytes(supplied.read_bytes() if original else content.encode('utf-8'))


def art_pair(key):
    asset = HERE.parent / ART[key]
    png = list(asset.rglob(key + '.png'))
    if len(png) != 1:
        raise ValueError(f'{key}: expected one atlas in {asset}, got {png}')
    return png[0], png[0].with_suffix('.json')


def assemble(project, art):
    TEMP.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=TEMP, prefix='verify-'))
    overlay = work / 'overlay'
    print('Isolated candidate:', work, flush=True)
    patch = wire(project, overlay)
    (work / 'wiring.patch').write_bytes(patch.encode('utf-8'))
    dest = RUNTIME / 'Features/chapterfx'
    src = RUNTIME / 'Features/monsterfx'
    (overlay / dest).mkdir(parents=True)
    (overlay / dest / 'ChapterSkillFx.cs').write_bytes((HERE / 'ChapterSkillFx.cs').read_bytes())
    meta(project, overlay, dest, src)
    meta(project, overlay, dest / 'ChapterSkillFx.cs', src / 'MonsterSkillFx.cs')
    if art:
        dest = Path('Assets/Resources/P4/chapterfx')
        src = Path('Assets/Resources/P4/monsterfx')
        (overlay / dest).mkdir(parents=True)
        meta(project, overlay, dest, src)
        for key in art:
            png, data = art_pair(key)
            for path, template, file in [(key + '.png', 'mountain.png', png),
                                         (key + '-clips.json', 'cues.json', data)]:
                (overlay / dest / path).write_bytes(file.read_bytes())
                meta(project, overlay, dest / path, src / template, Path(str(file) + '.meta'))
    hashes = {}
    for p in sorted(overlay.rglob('*')):
        if not p.is_file():
            continue
        path = p.relative_to(overlay)
        base = project / path
        if base.exists() and path.name not in ['M4Game.cs', 'CombatSliceView.cs']:
            raise FileExistsError(base)
        hashes[path.as_posix()] = {'original': hashlib.sha256(base.read_bytes()).hexdigest() if base.exists() else None,
                                   'overlay': hashlib.sha256(p.read_bytes()).hexdigest()}
    (work / 'changes.json').write_text(json.dumps(hashes, indent=2), encoding='utf-8')
    return work


if __name__ == '__main__':
    args = options()
    assemble(args.project.resolve(), args.art)
