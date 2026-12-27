"""V13-Join after P42/43/44/56/57. Preflight the entire overlay before writing."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3]/'tmp'
ADV = Path('Assets/Campaign/Runtime/Adventure')
SFX = Path('Assets/Resources/CampaignSounds')


def wire(project):
    project = Path(project).absolute()
    if project.resolve(strict=True) != project or not any(project.is_relative_to(TEMP/p)
            for p in ('p4-prep-p67', 'p4-v13-join')):
        raise ValueError('Use a fresh private copy under p4-prep-p67 or p4-v13-join')
    pending = {}

    def edit(stem, old, new):
        path = project/ADV/(stem+'.cs')
        raw = pending[path] if path in pending else path.read_bytes()
        token = old.encode()
        if raw.count(token) != 1:
            raise ValueError(f'{stem}: changed anchor: {old}')
        nl = '\r\n' if b'\r\n' in raw else '\n'
        pending[path] = raw.replace(token, new.replace('\n',nl).encode())

    def add(path, data, importer):
        target = project/path
        meta = Path(str(target)+'.meta')
        if target.exists() or meta.exists() or target in pending:
            raise FileExistsError(path)
        guid = sha256(('P67:'+path.as_posix()).encode()).hexdigest()[:32]
        pending[target] = data
        pending[meta] = f'fileFormatVersion: 2\nguid: {guid}\n'.encode() + importer

    meta = (project/SFX/'WarningWall.wav.meta').read_bytes()
    if b'AudioImporter:' not in meta or b'compressionFormat: 0' not in meta:
        raise ValueError('PCM importer unavailable')
    bank = json.loads((HERE/'bank.json').read_bytes())
    rules = []
    source = (HERE/'Runtime/MistAcoustics.cs').read_bytes()
    if set(bank) != set(re.findall(r'"(Mist[A-Za-z]+)"',source.decode())):
        raise ValueError('Unbound Mist sound')
    for key, info in bank.items():
        data = (HERE/'Bank'/(key+'.wav')).read_bytes()
        if sha256(data).hexdigest() != info['sha256'] or len(data) != 44 + 96 * info['ms']:
            raise ValueError('Bank drift: '+key)
        add(SFX/(key+'.wav'),data,meta[meta.index(b'AudioImporter:'):])
        rules.append(f'"{key}" => ({info["rank"]}, {info["ms"]}),')
    add(ADV/'MistAcoustics.cs',source,b'MonoImporter:\n  externalObjects: {}\n')
    edit('SoundBank','_ => (4,0)', '\n            '.join(rules+['_ => (4,0)']))
    edit('MistRooms','int attempt;', 'internal readonly MistAcoustics Sounds;\n        int attempt;')
    edit('MistRooms','summoner = game.Summoner;',
         'summoner = game.Summoner;\n            Sounds = new MistAcoustics(game.Sound, game.Sides.State.FerryLamp);')
    edit('MistRooms','attempt = v.Attempt;', 'attempt = v.Attempt;\n            Sounds.Begin(attempt);')
    edit('MistRooms','Paused = !Paused;', 'Paused = !Paused; if (Paused) Sounds.Silence();')
    for who in ('Crew','Pilot'):
        step = who+'.Step(command,i == 0 && interact);'
        arg = 'Crew' if who == 'Crew' else 'Pilot.Pilot'
        edit('MistRooms',step,step+f'\n                    Sounds.{who}(attempt, {arg});')
    edit('MistVisit','Click = Back = false;', 'Rooms.Sounds.Map(v);\n            Click = Back = false;')
    edit('MistVisit','Voyage.Dispose(); Rooms.Clear();',
         'if (Voyage.Exit != Exit.Town) Rooms.Sounds.Silence();\n            Voyage.Dispose(); Rooms.Clear();')
    for path in pending:
        if path.resolve() != path or path.is_symlink() or path.exists() and path.stat().st_nlink != 1:
            raise ValueError('Not a private file: '+str(path))
    for path, data in pending.items():
        path.write_bytes(data)
    return pending


if __name__ == '__main__':
    print('P67 files:',len(wire(sys.argv[1])))
