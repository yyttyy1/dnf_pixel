"""Overlay for a private V13+ join after P57. Run only once per staging tree."""
from hashlib import sha256
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')
RESOURCE = Path('Assets/Resources/TownV02/side_keepsakes.bytes')


def wire(project):
    root = Path(project).resolve(strict=True)
    if root.name != 'Project' or not any(root.is_relative_to(TMP/base) for base in
            ['p4-prep-p72','p4-v13-join','p4-v14-join','p4-v15-join']):
        raise ValueError('Use the private P72 or V13/14/15 join Project copy')
    runtime = root/RT
    if b'game.Sides =' not in (runtime/'Adventure/M4Game.cs').read_bytes():
        raise ValueError('Apply P57 to this copy first')
    pending = {}

    def edit(name, *replacements):
        path = runtime/name
        data = path.read_bytes()
        newline = '\r\n' if b'\r\n' in data else '\n'
        for old,new in replacements:
            if data.count(old.encode()) != 1:
                raise ValueError(f'{path}: anchor missing or ambiguous: {old}')
            data = data.replace(old.encode(),new.replace('\n',newline).encode())
        pending[path] = data

    def add(path, data=None):
        meta = Path(str(path)+'.meta')
        if path.exists() or meta.exists(): raise ValueError('Already present: '+str(path))
        guid = sha256(('dnf_pixel:P72:'+path.relative_to(root).as_posix()).encode()).hexdigest()[:32]
        props = 'folderAsset: yes\n' if data is None else ''
        pending[meta] = f'fileFormatVersion: 2\nguid: {guid}\n{props}'.encode()
        if data is not None: pending[path] = data

    edit('Adventure/M4Game.cs', ('canvas = new TownCanvas();',
        'canvas = new TownCanvas();\n                canvas.ReadKeepsakes = CurrentKeepsakes;'))
    edit('Adventure/TownCanvas.cs', ('if (chapterDecor) UnityEngine.Object.Destroy(chapterDecor);',
        'ReleaseKeepsakes();\n            if (chapterDecor) UnityEngine.Object.Destroy(chapterDecor);'))
    edit('Features/j09/LandmarkHud.cs', ('Layer(88, 510, LandmarkLayer(r, 3));',
        'Layer(88, 510, LandmarkLayer(r, 3));\n            DrawVoyageLamp(left, top, scale);'))
    edit('Features/roster/RosterHud.cs', ('Label(412, 14, 458, roster.Get(rosterTarget).Name, rosterHeading);',
        'DrawKeepsakeName();'))
    edit('Features/story/StoryHud.cs', ('if (storyIndex == index) return;',
        'insert.Close();\n            if (storyIndex == index) return;'),
        ('Label(21, 11, 180, "暮铃镇志", title, 44);',
        'var keepsakes = CurrentKeepsakes();\n            DrawInsertButton(keepsakes);\n            bool inserted = insert.Reading(keepsakes);'),
        ('book.Pages[storyIndex].chapter == i', '!inserted && book.Pages[storyIndex].chapter == i'),
        ('int last = book.Pages.Count - 1;',
        'if (insert.Reading(keepsakes)) { DrawMistStory(); return; }\n            int last = book.Pages.Count - 1;'))
    sub = runtime/'Features/keepsake_display'
    add(sub)
    for source in sorted((HERE/'Runtime').glob('*.cs')):
        add(sub/source.name,source.read_bytes())
    add(root/RESOURCE,(HERE/'Art/keepsakes.png').read_bytes())
    for path in pending:
        if path.resolve() != path or (path.exists() and path.stat().st_nlink != 1):
            raise ValueError('Not an independent file: '+str(path))
    for path,data in pending.items():
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    return pending


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    print('P72 wired:',len(wire(cli.parse_args().project)))
