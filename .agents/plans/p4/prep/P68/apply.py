"""Stage after P46/P47 in a disposable V14-Join copy. All anchors checked up front."""
import csv
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')
ADV = RT/'Adventure'
SFX = Path('Assets/Resources/CampaignSounds')


def apply(project):
    project = Path(project).absolute()
    if (project.resolve(strict=True) != project or not project.is_relative_to(TEMP)
            or project.name != 'Project' or not project.relative_to(TEMP).parts[0].startswith(('p4-prep-p','p4-v14-'))):
        raise ValueError('Use a private V14-Join copy under .agents/tmp')
    updates = {}
    additions = {}

    def patch(name, anchor, replacement):
        path = project/ADV/(name+'.cs')
        data = updates[path] if path in updates else path.read_bytes()
        nl = b'\r\n' if b'\r\n' in data else b'\n'
        token = anchor.encode().replace(b'\n',nl)
        if data.count(token) != 1:
            raise ValueError(f'{name}: missing or ambiguous {anchor}')
        updates[path] = data.replace(token,replacement.encode().replace(b'\n',nl))

    def add(path, data, meta=b''):
        guid = sha256(('P68:'+path.as_posix()).encode()).hexdigest()[:32]
        additions[project/path] = data
        additions[project/(str(path)+'.meta')] = ('fileFormatVersion: 2\nguid: '+guid+'\n').encode()+meta

    for path in (HERE/'Runtime').glob('*.cs'):
        add(ADV/path.name,path.read_bytes())
    importer = (project/SFX/'Bell.wav.meta').read_bytes().replace(b'\r\n',b'\n')
    importer = importer[importer.index(b'AudioImporter:'):]
    if b'compressionFormat: 0' not in importer or b'normalize: 0' not in importer:
        raise ValueError('Expected campaign PCM importer')
    with (HERE/'bank.csv').open(encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    old = (project/ADV/'SoundBank.cs').read_text('utf-8-sig')
    if len(rows) != 12 or len({row['id'] for row in rows}) != 12:
        raise ValueError('Incomplete or duplicate sound bank')
    items = []
    for row in rows:
        key = row['id']
        if not re.fullmatch('Lantern[A-Za-z]+',key) or '"'+key+'"' in old:
            raise ValueError('Unexpected or duplicate key: '+key)
        data = (HERE/'Sounds'/(key+'.wav')).read_bytes()
        if sha256(data).hexdigest() != row['sha256']:
            raise ValueError('Sound changed: '+key)
        add(SFX/(key+'.wav'),data,importer)
        items.append(f'            "{key}" => ({int(row["rank"])}, {int(row["ms"])}),')
    default = '            _ => (4,0)'
    patch('SoundBank',default,'\n'.join(items+[default]))
    pulse = '                    else if (item.id=="StopPulse") mixer.Stop("TrialPulseWarning");'
    patch('CampaignSounds',pulse,pulse+'\n                    else if (item.id==DnfPixel.LanternWalk.LanternCues.Stop) LanternVoices.Stop(mixer);')
    patch('LanternVisit','run.Hint(ui.Key)','LanternGuide.Hint(run.Hint(ui.Key),R,D)')
    close = '            public void Dispose()\n            {'
    patch('LanternVisit',close,close+'\n                ui.LeaveLantern(R);')
    for path in [*updates,*additions]:
        if path.resolve() != path or path.is_symlink() or (path.exists() and (path in additions or path.stat().st_nlink != 1)):
            raise ValueError(f'Existing or redirected output: {path}')
    updates.update(additions)
    for path,data in updates.items():
        path.write_bytes(data)
    return list(updates)


if __name__ == '__main__':
    print('P68 staged files:',len(apply(sys.argv[1])))
