"""Install P70 on a disposable copy already carrying P39, P40 and P41."""
from pathlib import Path
import csv
from hashlib import sha256
import wave

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')
SOUNDS = Path('Assets/Resources/CampaignSounds')


def apply(project):
    project = Path(project).absolute()
    if (project.resolve(strict=True) != project or not project.is_relative_to(TEMP) or
            project.is_relative_to(TEMP/'p4-j26') or (project.parent/'candidate.sha256').exists()):
        raise ValueError('Use an unsigned copy in .agents/tmp')
    changes = {}

    def add(dest, src):
        if dest.resolve() != dest or dest.exists() or dest.is_symlink() or dest in changes:
            raise ValueError('Collision or link: '+str(dest))
        changes[dest] = src.read_bytes()

    def patch(name, edits):
        f = project/RT/(name+'.cs')
        if f.resolve(strict=True) != f or f.stat().st_nlink != 1:
            raise ValueError(f)
        data = f.read_bytes()
        nl = b'\r\n' if b'\r\n' in data else b'\n'
        for before, after in edits:
            key = before.encode().replace(b'\n',nl)
            if data.count(key) != 1:
                raise ValueError('Expected one '+name+' anchor: '+before)
            data = data.replace(key,after.encode().replace(b'\n',nl))
        changes[f] = data

    with (HERE/'bank.csv').open(encoding='utf8',newline='') as f:
        catalog = list(csv.DictReader(f))
    bank = []
    for row in catalog:
        key = row['id']
        if not key.isalnum() or not key.startswith('V12'):
            raise ValueError(key)
        wav = HERE/'Sounds'/(key+'.wav')
        if sha256(wav.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('Changed audio: '+key)
        ms, rank = int(row['ms']), int(row['rank'])
        with wave.open(str(wav),'rb') as src:
            if src.getparams()[:4] != (1,2,48000,ms*48) or rank not in range(4):
                raise ValueError('Bad sound bank entry: '+key)
        for file in (wav, wav.with_suffix('.wav.meta')):
            add(project/SOUNDS/file.name,file)
        bank.append(f'            "{key}" => ({rank}, {ms}),\n')
    for file in sorted((HERE/'Runtime').glob('*.cs*')):
        add(project/RT/'Adventure'/file.name,file)
    anchor = '            _ => (4,0)'
    patch('Adventure/SoundBank', [(anchor,''.join(bank)+anchor)])
    patch('Adventure/Campaign', [
        ('        internal BattleSimulation Battle { get; private set; }\n',''),
        ('            stepSounds.Clear();', '            stepSounds.Clear();\n            using var tacticStep = Feedback.BeginTick();')])
    patch('Adventure/CampaignSignals', [
        ('stepSounds.Clear(); nextPulse=0;', 'Feedback.Reset(Battle, Range, Sound);\n            stepSounds.Clear(); nextPulse=0;'),
        ('Signal?.Invoke(e);','Signal?.Invoke(e);\n            if (Feedback.Replaces(e)) return;')])
    patch('SideHunts/HuntCampaign', [
        ('if (e.Type == CombatEventType.Hit) Sound("Hit");',
         'if (e.Type == CombatEventType.Hit && !Feedback.Replaces(e)) Sound("Hit");')])
    patch('Adventure/CampaignHud', [
        ('if (game.Range != null) { RangeHud(game.Range); return; }',
         'if (game.Range != null) { if (!game.Range.Done) TacticHud(); RangeHud(game.Range); return; }'),
        ('if (game.Hunt != null) HuntHud();', 'TacticHud();\n            if (game.Hunt != null) HuntHud();')])
    for dest, data in changes.items():
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
    return changes
