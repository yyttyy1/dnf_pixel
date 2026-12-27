"""Compile the game loader against J26 + P33, inspect an isolated Mods/Residents tree read-only."""
import argparse
import base64
import hashlib
from pathlib import Path
import subprocess
import tempfile

from PIL import Image

HERE = Path(__file__).resolve().parent
PREP = HERE.parent
TMP = HERE.parents[3] / 'tmp'
BASE = TMP / 'p4-j26'
RT = Path('Assets/Campaign/Runtime')
RES = RT / 'Features/residents'
P33 = PREP / 'P33/Runtime/Features/wardrobe'
IDLE = Path('Assets/Resources/P4/idle')
J26 = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
UNITY = Path('D:/Unity/2022.3.62f3/Editor/Data')
MONO = UNITY / 'MonoBleedingEdge/bin/mono.exe'
CSC = UNITY / 'MonoBleedingEdge/lib/mono/4.5/csc.exe'
SLOTS = dict(smith='01A', bard='02B', granny='03B', mage='04A', mayor='05B', guard='06B')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest():
    index = BASE / 'candidate.sha256'
    if sha(index) != J26:
        raise ValueError('Unrecognized J26 candidate')
    return {line[66:]: line[:64] for line in index.read_text('utf-8').splitlines()}


def trusted(src, locks, name):
    if sha(src / name) != locks[name.as_posix()]:
        raise ValueError('Input changed: ' + name.as_posix())
    return src / name


def atlas(project, guard_sha=None):
    locks = manifest()
    slots = list(SLOTS.items())
    if guard_sha:
        locks[(IDLE / '06A.png').as_posix()] = guard_sha
        slots.append(('guard', '06A'))
    rows = []
    for person, skin in slots:
        file = trusted(project, locks, IDLE / (skin + '.png'))
        with Image.open(file) as image:
            if image.mode != 'RGBA' or image.size != (1536, 64):
                raise ValueError('Unexpected image layout: ' + skin)
            alpha = image.getchannel('A').transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
        digest = base64.b64encode(hashlib.sha256(alpha).digest()).decode('ascii')
        rows.append(f'            new ResidentModSlot("{person}", "{skin}", "{sha(file)}", "{digest}"),')
    return '''// Generated from checked built-in idle PNGs by P51.
namespace DnfPixel.Adventure
{
    internal static class ResidentModAtlas
    {
        internal static readonly ResidentModSlot[] Slots = {
''' + '\n'.join(rows) + '''
        };
    }
}
'''


def expose(text):
    # P33 already has strict whitespace, Unicode and title checks. Reuse them in this assembly.
    for method in ('static bool Name(string text)', 'static string Json(byte[] data)'):
        old = '        ' + method
        if text.count(old) != 1:
            raise ValueError('Review P33 visibility: ' + method)
        text = text.replace(old, '        internal ' + method)
    return text


def compile_probe(work, entry='VerifyPacks.cs', guard_sha=None, project=BASE / 'Project'):
    src = [HERE / entry, trusted(BASE / 'Project', manifest(), RT / 'Progression/SaveJson.cs')]
    p33 = work / 'SkinModManifest.cs'
    p33.write_text(expose((P33 / p33.name).read_text('utf-8')), 'utf-8')
    table = work / 'ResidentModAtlas.cs'
    table.write_text(atlas(project, guard_sha), 'utf-8')
    code = HERE / 'Runtime/Features/residents'
    src += [p33, P33 / 'SkinModFiles.cs', P33 / 'SkinModPng.cs', table,
            code / 'ResidentModStore.cs', code / 'ResidentModChoice.cs']
    if entry != 'VerifyPacks.cs':
        src += [project / RES / filename for filename in ('ResidentStories.cs', 'ResidentStreet.cs',
                                                         'ResidentModView.cs', 'ResidentModPanel.cs')]
        src.append(HERE / 'ViewProbe.cs')
    subprocess.run([MONO, CSC, '-nologo', '-out:probe.exe', *src], cwd=work, check=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root', type=Path, help='Folder containing Mods/Residents/')
    ap.add_argument('work', type=Path, help='Existing scratch directory in .agents/tmp/')
    args = ap.parse_args()
    parent = args.work.resolve()
    if not parent.is_relative_to(TMP.resolve()) or parent.is_relative_to(BASE.resolve()):
        ap.error('Use a private scratch directory under .agents/tmp')
    stage = Path(tempfile.mkdtemp(prefix='p51-', dir=parent))
    compile_probe(stage)
    raise SystemExit(subprocess.run([MONO, 'probe.exe', args.root.resolve()], cwd=stage).returncode)
