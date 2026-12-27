"""Insert the range only in a private, already integrated campaign copy."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3] / 'tmp'
RT = Path('Assets/Campaign/Runtime')


def apply(project):
    project = Path(project).absolute()
    if project.resolve(strict=True) != project or not project.is_relative_to(TEMP) or \
            project.is_relative_to(TEMP/'p4-j26') or (project.parent/'candidate.sha256').exists():
        raise ValueError('Use a disposable, unsigned copy under .agents/tmp')
    root = project/RT
    changes = {}

    def edit(name, replacements):
        path = root / (name + '.cs')
        if path.resolve(strict=True) != path or path.stat().st_nlink != 1:
            raise ValueError(path)
        data = path.read_bytes()
        newline = b'\r\n' if b'\r\n' in data else b'\n'
        for before, after in replacements:
            key = before.encode().replace(b'\n', newline)
            if data.count(key) != 1:
                raise ValueError(f'Expected one anchor in {path}: {before}')
            data = data.replace(key, after.encode().replace(b'\n', newline))
        changes[path] = data

    # Single observational hook. CombatEvent.Hit may be aggregate, overkill or untargeted.
    edit('Combat/BattleSimulation', [('enemy.FlashMs = 320;',
        'enemy.FlashMs = 320;\n            rangeContact?.Invoke(enemy, damage, detail);')])
    edit('Adventure/CampaignTown', [
        ('if (dialog.Count == 1) SiteTab = tab;',
         'if (!journal) OfferRange();\n                    if (dialog.Count == 1) SiteTab = tab;'),
        ('var item = dialog[index];',
         'var item = dialog[index];\n            if (ActiveSite == "dojo" && PickRange(item.option)) return;')])
    edit('Adventure/Campaign', [
        ('internal bool Defeated => ', 'internal bool Defeated => Range != null ? Range.Done && !Range.Passed : '),
        ('internal bool Cleared => ', 'internal bool Cleared => Range != null ? Range.Passed : '),
        ('if (Practice != null) { Leave(); return; }',
         'if (Range != null) { if (Range.Done) Leave(); return; }\n            if (Practice != null) { Leave(); return; }'),
        ('if (Practice != null) { EndPractice(); return; }',
         'if (Range != null) { EndRange(); return; }\n            if (Practice != null) { EndPractice(); return; }'),
        ('if (Practice != null) { if (Practice.Done)',
         'if (Range != null) { if (Range.Done) StartRange(Range.Mode); return; }\n            if (Practice != null) { if (Practice.Done)'),
        ('if (Echo != null) { TickEcho(command); return; }',
         'if (Range != null) { Range.Tick(command, ObserveAudio); return; }\n            if (Echo != null) { TickEcho(command); return; }')])
    edit('Adventure/CampaignControls', [('game.Defeated || game.Practice?.Done == true',
        'game.Defeated || game.Practice?.Done == true || game.Range?.Done == true')])
    edit('Adventure/CampaignHud', [('if (game.Practice != null) { PracticeHud(game.Practice); return; }',
        'if (game.Range != null) { RangeHud(game.Range); return; }\n                if (game.Practice != null) { PracticeHud(game.Practice); return; }')])
    for f in sorted((HERE/'Runtime').glob('*.cs*')):
        dest = root/'Adventure'/f.name
        if dest.exists():
            raise ValueError('Already installed: '+str(dest))
        changes[dest] = f.read_bytes()
    for dest, data in changes.items():
        dest.write_bytes(data)
    return changes
