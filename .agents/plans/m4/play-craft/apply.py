"""Add the workshop guide only to a private Adventure copy or template folder."""
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
TMP = HERE.parents[2] / 'tmp'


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
    for stem in ('Campaign', 'CampaignControls', 'CampaignHud'):
        source = folder / (stem + ext)
        if source.resolve(strict=True) != source or source.stat().st_nlink != 1:
            raise ValueError('Linked file: ' + str(source))
    hud = folder / ('CampaignHud' + ext)
    data = hud.read_bytes()
    anchor = b'            else Workshop();'
    if data.count(anchor) != 1 or b'CraftGuide()' in data:
        raise ValueError('Workshop branch changed or guide already installed')
    branch = b'            else if (tab == 2) CraftGuide();\n'
    part = (HERE / 'CraftGuide.part').read_bytes()
    hud.write_bytes(data.replace(anchor, branch + anchor) + b'\n' + part)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('copy', type=Path)
    install(parser.parse_args().copy)
