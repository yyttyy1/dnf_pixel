"""V13-Join: call hook on a disposable project and copy Runtime, Integration and Art."""
from pathlib import Path
from hashlib import sha256
import re

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')
ART = Path('Assets/Resources/P4/MistCrossing')


def hook(project):
    folder = Path(project).absolute()
    view = folder/RT/'Adventure/CombatSliceView.cs'
    if (not folder.is_relative_to(TMP) or folder.is_relative_to(TMP/'p4-j26') or
            view.resolve() != view or view.stat().st_nlink != 1):
        raise ValueError('Use a fresh private project copy')
    text = view.read_bytes().decode('utf8')
    text = text.replace('sealed class CombatSliceView :', 'sealed partial class CombatSliceView :')
    for anchor, replacement in [
        ('EnsureEnemies(battle.Enemies.Length);',
         'if (battle.Crew != null) { DrawCrewBody(battle.Crew); return; }\n            EnsureEnemies(battle.Enemies.Length);'),
        ('mine.Dispose();', 'ReleaseCrewArt(); mine.Dispose();')]:
        if text.count(anchor)!=1 or 'ReleaseCrewArt();' in text:
            raise ValueError('P43 ambiguous, stale or already applied: '+anchor)
        text = text.replace(anchor, replacement)
    view.write_bytes(text.encode('utf8'))


def install(project):
    project = Path(project).absolute()
    hook(project)
    for src in [*HERE.glob('Runtime/*.cs'),*HERE.glob('Integration/*.cs'),*HERE.glob('Art/*.png')]:
        key = (ART if src.suffix == '.png' else RT/'MistCrew') / src.name
        dest = project/key
        if dest.resolve()!=dest: raise ValueError(dest)
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as out: out.write(src.read_bytes())
        guid = sha256(key.as_posix().encode()).hexdigest()[:32]
        if src.suffix == '.png':
            template = (project/'Assets/Resources/P4/j01/markers.png.meta').read_text('utf8')
            meta = re.sub('guid: [a-f0-9]{32}', 'guid: '+guid, template)
            meta = re.sub('spritePixelsToUnits: [0-9]+', 'spritePixelsToUnits: 32', meta)
        else: meta = f'fileFormatVersion: 2\nguid: {guid}\nMonoImporter:\n  externalObjects: {{}}\n'
        with Path(str(dest)+'.meta').open('xb') as out: out.write(meta.encode())
