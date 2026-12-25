"""Install the equipment HUD in a new private M4 template or Adventure copy."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
TMP = HERE.parents[2] / 'tmp'


def install(path):
    folder = Path(path).absolute()
    private = (folder.is_relative_to(TMP) and folder != TMP and
               folder.relative_to(TMP).parts[0].startswith('m4-') and
               folder.relative_to(TMP).parts[0].lower() not in ('m4-join-review', 'm4-unity-join'))
    scratch = (folder.is_relative_to(M4) and len(folder.relative_to(M4).parts) >= 2 and
               folder.relative_to(M4).parts[1].startswith('run-'))
    if not (private or scratch) or folder.resolve(strict=True) != folder:
        raise ValueError('Expected a private M4 copy, never the source or a previous player')
    ext = '.cs.in' if (folder / 'Campaign.cs.in').is_file() else '.cs'
    for base in ('Campaign', 'CampaignControls', 'CampaignHud'):
        src = folder / (base + ext)
        if src.resolve(strict=True) != src or src.stat().st_nlink != 1:
            raise ValueError('Linked file: ' + str(src))
    hud = folder / ('CampaignHud' + ext)
    text = hud.read_text(encoding='utf-8')
    anchor = '        void Workshop()\n        {\n'
    if text.count(anchor) != 1 or 'GearOverview()' in text:
        raise ValueError('Review Workshop anchor or duplicate gear installation')
    text = text.replace(anchor, anchor + '            if (tab == 1) { GearOverview(); return; }\n')
    text += '\n' + (HERE / 'GearOverview.part').read_text(encoding='utf-8')
    hud.write_text(text, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('copy', type=Path)
    install(cli.parse_args().copy)
