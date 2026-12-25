"""Install the nine town actions into a fresh private six-patch Assets/Scripts copy."""
from pathlib import Path
import argparse
import hashlib
import os
import re
import stat

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[2] / 'tmp'
WORK = TMP / 'm4-play-town-actions'
JOIN = TMP / 'm4-play-world-join'
CAMPAIGN = '91e44c97dfc46f3226f5df2cd53dd0ec094406a4564660b5d0173052efd19604'


def private(scripts):
    path = Path(scripts).absolute()
    if not path.is_relative_to(TMP) or '..' in path.parts:
        raise ValueError('Expected private Assets/Scripts')
    rel = path.relative_to(TMP).parts
    if not (path == JOIN / 'Project/Assets/Scripts' or
            (len(rel) == 5 and rel[0] == WORK.name and re.fullmatch(r'run-[0-9a-f]{32}', rel[1]) and
             rel[2:] == ('Project', 'Assets', 'Scripts'))):
        raise ValueError('Only the isolated action probe or the designated M4 world join is permitted')
    project = path.parents[1]
    src = path / 'Adventure/Campaign.cs'
    for part in (src, *src.parents):
        if part == TMP.parent.parent:
            break
        if (part.resolve(strict=True) != part or part.is_symlink() or
                getattr(part.lstat(), 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError(f'Linked path: {part}')
    if not src.is_file() or src.stat().st_nlink != 1:
        raise ValueError('Expected one unlinked Campaign.cs')
    for p in (project / 'Library', project / 'Temp', project.parent / 'Player',
              project.parent / 'CampaignProfile', src.with_name('CampaignTown.cs'),
              src.with_name('CampaignTown.cs.meta'), src.with_name('Campaign.cs.town-tmp')):
        if os.path.lexists(p):
            raise ValueError(f'Already installed, built, or in use: {p}')
    return src


def patch(data):
    if hashlib.sha256(data).hexdigest() != CAMPAIGN:
        raise ValueError('Expected byte-identical Campaign.cs from play-build-next')
    body = data.decode('utf-8')

    def before(anchor, marker, n=1):
        nonlocal body
        if body.count(anchor) != n:
            raise ValueError('Review town anchor: ' + anchor)
        indent = ' ' * (len(anchor) - len(anchor.lstrip()))
        body = body.replace(anchor, indent + marker + '\n' + anchor)

    before('            Options.Clear();\n            Selected = 0;', 'ResetSiteOffers();')
    before('            Options.Clear();\n            Options.Add(("返回选路"',
           'ResetSiteOffers();\n            ActiveSite = row.id;')
    before('                Options.Add((next.NodeId +',
           'if (next.Action == ChapterAction.Deliver) MarkSiteOffer("notice_board");')
    before('                Options.Add(("公告栏 · "', 'MarkSiteOffer("notice_board");')
    before('                    Options.Add(("捷径 · 修复"', 'MarkSiteOffer(row.id);')
    before('            Options.Add(("舟册练习 ', 'MarkSiteOffer("dojo");', 2)
    before('            Options.Add(("C1-04   回访', 'MarkSiteOffer("cracked_wall");')
    if body.count('Options.Clear();') != body.count('ResetSiteOffers();'):
        raise ValueError('Review every Options.Clear call')
    return body.encode('utf-8')


def install(scripts):
    src = private(scripts)
    body = patch(src.read_bytes())
    addon = (HERE / 'CampaignTown.cs.in').read_bytes()
    target = src.with_name('CampaignTown.cs')
    temp = src.with_name('Campaign.cs.town-tmp')
    with temp.open('xb') as out:
        out.write(body)
    with target.open('xb') as out:
        out.write(addon)
    temp.replace(src)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('scripts', type=Path)
    install(cli.parse_args().scripts)
