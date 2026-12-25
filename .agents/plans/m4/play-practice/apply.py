"""Install the optional C3-04 practice into a private copy of the 17:36 campaign."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[2] / 'tmp'


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Review practice patch anchor: ' + old)
    return text.replace(old, new)


def install(path):
    path = Path(path).absolute()
    if path.resolve() != path or not path.is_relative_to(TEMP):
        raise ValueError('Expected an isolated template or Adventure directory under .agents/tmp')
    if path.relative_to(TEMP).parts[0] in ('m4-join-review', 'm4-unity-join'):
        raise ValueError('Do not patch the original player')
    ext = '.cs.in' if (path / 'Campaign.cs.in').is_file() else '.cs'
    files = {}
    for stem in ('Campaign', 'CampaignControls', 'CampaignHud'):
        source = path / (stem + ext)
        if source.resolve() != source or source.stat().st_nlink != 1:
            raise ValueError(source)
        files[stem] = source.read_text(encoding='utf-8')

    c = files['Campaign']
    if 'internal sealed partial class Campaign\n' not in c:
        c = once(c, 'internal sealed class Campaign\n', 'internal sealed partial class Campaign\n')
    loop_end = '                    if (!Pending) { route.ReturnToTown(); Refresh(); }\n                }));\n            }'
    c = once(c, loop_end, loop_end + '\n            OfferPractice(options);')
    for prop, expr in [('Defeated', 'Practice.Done && !Practice.Passed'), ('Cleared', 'Practice.Passed')]:
        anchor = f'internal bool {prop} => '
        c = once(c, anchor, anchor + f'Practice != null ? {expr} : ')
    for method, body in [
        ('CombatCommand Command(int x, int y, Func<InputActionId, bool> pressed)', 'return Practice.Command(pressed);'),
        ('void Confirm()', '{ Leave(); return; }'),
        ('void Leave()', '{ EndPractice(); return; }'),
        ('void Retry()', '{ if (Practice.Done) StartDrill(Practice.CounterMode); return; }'),
        ('void Tick(CombatCommand command)', '{ Practice.Tick(command, Signal); return; }'),
    ]:
        anchor = 'internal ' + method + '\n        {'
        c = once(c, anchor, anchor + '\n            if (Practice != null) ' + body)
    files['Campaign'] = c

    key = '            if (game.Defeated && keys.IsPressed(Retry))'
    files['CampaignControls'] = once(files['CampaignControls'], key,
        '            if (game.Practice != null && keys.IsPressed(Interact)) { game.Confirm(); Flush(); return; }\n'
        '            if ((game.Defeated || game.Practice?.Done == true) && keys.IsPressed(Retry))')
    hud = '                if (controls.Paused) { PauseMenu(); return; }'
    files['CampaignHud'] = once(files['CampaignHud'], hud, hud +
        '\n                if (game.Practice != null) { PracticeHud(game.Practice); return; }')
    for stem in ('Campaign', 'CampaignHud'):
        files[stem] += '\n' + (HERE / (stem + '.part')).read_text(encoding='utf-8')
    for stem, data in files.items():
        (path / (stem + ext)).write_text(data, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('path', type=Path)
    install(cli.parse_args().path)
