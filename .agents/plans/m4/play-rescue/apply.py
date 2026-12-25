"""Add the old tower visit to a private Adventure copy after routes and practice."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
TMP = HERE.parents[2] / 'tmp'


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError('Review rescue anchor: ' + old)
    return text.replace(old, new)


def install(path):
    folder = Path(path).absolute()
    private = (folder.is_relative_to(TMP) and folder != TMP and
               folder.relative_to(TMP).parts[0].startswith('m4-') and
               folder.relative_to(TMP).parts[0] not in ('m4-join-review', 'm4-unity-join', 'm4-play-build'))
    scratch = (folder.is_relative_to(M4) and len(folder.relative_to(M4).parts) >= 2 and
               folder.relative_to(M4).parts[1].startswith('run-'))
    if not (private or scratch) or folder.resolve(strict=True) != folder:
        raise ValueError('Expected a private M4 copy, never the source or a previous player')
    ext = '.cs.in' if (folder / 'Campaign.cs.in').is_file() else '.cs'
    campaign, controls, hud = (folder / (base + ext) for base in ('Campaign', 'CampaignControls', 'CampaignHud'))
    for src in (campaign, controls, hud):
        if src.resolve(strict=True) != src or src.stat().st_nlink != 1:
            raise ValueError('Linked file: ' + str(src))
    body = campaign.read_text(encoding='utf-8')
    view = hud.read_text(encoding='utf-8')
    if 'OfferTowerVisit()' in body:
        raise ValueError('Rescue already installed')
    if 'OfferFirstChapter()' not in body or 'game.First.UseBell()' not in controls.read_text(encoding='utf-8'):
        raise ValueError('Install play-routes first')

    # Append after the ordinary choices in both the C1 delivery and regional menus.
    anchor = '            OfferFirstBacktrack();'
    body = replace(body, anchor, anchor + '\n            OfferTowerVisit();', 2)
    body = replace(body, '                Message = First.LastMessage;', '''                Message = First.WorldBoss && First.Completed && First.LastReward == null
                    ? (First.HiddenEventResolved ? "点灯人已回镇，整条街都亮了。" : "旧塔的微光还在，回镇后可再次探访。")
                    : First.LastMessage;''')
    body += '\n' + (HERE / 'Tower.cs.inc').read_text(encoding='utf-8')

    header = '                Label(80,164,580,"选择下一步",title);'
    view = replace(view, header, '''                Label(80,164,278,"选择下一步",title);
                if (game.TownPages > 1)
                {
                    if (Button(372,156,100,"上页")) { game.TurnTownPage(-1); return; }
                    Label(495,160,68,$"{game.TownPage + 1}/{game.TownPages}",small);
                    if (Button(570,156,100,"下页")) { game.TurnTownPage(1); return; }
                }''')
    view = replace(view, '                for (int i = 0; i < game.Options.Count; ++i)',
                   '''                int start = game.TownPage * Campaign.TownRows;
                for (int i = start; i < Math.Min(start + Campaign.TownRows, game.Options.Count); ++i)''')
    view = replace(view, 'Button(80,265 + i*58,590,', 'Button(80,265 + (i-start)*58,590,')
    campaign.write_text(body, encoding='utf-8', newline='\n')
    hud.write_text(view, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('copy', type=Path)
    install(cli.parse_args().copy)
