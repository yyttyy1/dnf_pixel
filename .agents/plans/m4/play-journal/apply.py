"""Install the town journal only into a private M4 template or generated Adventure copy."""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
TMP = HERE.parents[2] / 'tmp'


def once(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError('Review journal anchor: ' + anchor)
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
    sources = [folder / (stem + ext) for stem in ('Campaign', 'CampaignHud')]
    for src in sources:
        if src.resolve(strict=True) != src or src.stat().st_nlink != 1:
            raise ValueError('Linked file: ' + str(src))
    body, hud = [src.read_text(encoding='utf-8') for src in sources]
    if 'ReadJournal()' in body or 'ShowJournal()' in hud:
        raise ValueError('Already installed')
    if 'internal sealed partial class Campaign\n' not in body:
        body = once(body, 'internal sealed class Campaign\n', 'internal sealed partial class Campaign\n')
    body += '\n' + (HERE / 'Journal.cs.inc').read_text(encoding='utf-8')
    menu = '                Panel(929,352,290,248);'
    hud = once(hud, menu, '''                Panel(929,284,290,68);
                if (Button(951,294,245,"冒险手记")) { OpenJournal(); return; }
''' + menu)
    skills = '            else if (tab == 3) Skills();'
    hud = once(hud, skills, '            else if (tab == 4) ShowJournal();\n' + skills)
    hud += '\n' + (HERE / 'JournalHud.cs.inc').read_text(encoding='utf-8')
    for src, data in zip(sources, (body, hud)):
        src.write_text(data, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('copy', type=Path)
    install(parser.parse_args().copy)
