"""Install only into an isolated M4 template or generated Adventure copy."""
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
TMP = HERE.parents[2] / 'tmp'


def once(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError('Review route anchor: ' + anchor)
    return text.replace(anchor, replacement)


def install(path):
    folder = Path(path).absolute()
    private = (folder.is_relative_to(TMP) and folder != TMP and
               folder.relative_to(TMP).parts[0].startswith('m4-') and
               folder.relative_to(TMP).parts[0] not in ('m4-join-review', 'm4-unity-join'))
    scratch = (folder.is_relative_to(M4) and len(folder.relative_to(M4).parts) >= 2 and
               folder.relative_to(M4).parts[1].startswith('run-'))
    if not (private or scratch) or folder.resolve(strict=True) != folder:
        raise ValueError('Expected a private M4 copy, never the source or a previous player')
    ext = '.cs.in' if (folder / 'Campaign.cs.in').is_file() else '.cs'
    sources = [folder / (base + ext) for base in ('Campaign', 'CampaignControls', 'CampaignHud')]
    for src in sources:
        if src.resolve(strict=True) != src or src.stat().st_nlink != 1:
            raise ValueError('Linked file: ' + str(src))
    body, controls, hud = [src.read_text(encoding='utf-8') for src in sources]
    if 'OfferFirstChapter()' in body:
        raise ValueError('Already installed')
    if 'internal sealed partial class Campaign\n' not in body:
        body = once(body, 'internal sealed class Campaign\n', 'internal sealed partial class Campaign\n')
    start = body.index('            var step = Routes.Where(r => r.Route == "standard")')
    end = body.index('            var options = route.Options;', start)
    body = body[:start] + '            if (OfferFirstChapter()) return;\n' + body[end:]
    end = body.index('\n        }\n', start)
    body = body[:end] + '\n            OfferFirstBacktrack();' + body[end:]
    body += '\n' + (HERE / 'FirstChapter.cs.inc').read_text(encoding='utf-8')
    command = '            var command = game.Command(x, y, keys.IsPressed);'
    controls = once(controls, command, '            if (game.ClockFight && keys.IsPressed(Interact)) game.First.UseBell();\n' + command)
    enemies = '                Label(45,82,1160,string.Join'
    hud = once(hud, enemies, '''                if (game.ClockFight)
                    Label(780,82,440, game.First.BellAvailable ? Key(Interact) + " 敲钟 · 预警或出招时限一次" : "铜钟已响 · 本场已用",small);
                Label(45,82,game.ClockFight ? 720 : 1160,string.Join''')
    for src, text in zip(sources, [body, controls, hud]):
        src.write_text(text, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('copy', type=Path)
    install(parser.parse_args().copy)
