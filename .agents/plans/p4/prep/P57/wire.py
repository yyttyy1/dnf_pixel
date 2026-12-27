"""Wire a staged J26 + P30 campaign in a private prep/Join scratch copy only."""
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
RT = Path('Assets/Campaign/Runtime')


def wire(root, version=15):
    root = Path(root).resolve()
    allowed = ('p4-prep-p57', 'p4-v13-join', 'p4-v14-join', 'p4-v15-join', 'p4-prep-p42',
               'p4-prep-p45', 'p4-prep-p48', 'p4-prep-p49', 'p4-prep-p52', 'p4-prep-p72')
    if version not in (13, 14, 15) or not any(root.is_relative_to(TMP / n) for n in allowed):
        raise ValueError('Expected a private copy within .agents/tmp')
    base = root / RT
    pending = {}

    def edit(name, *changes):
        path = base / name
        if not path.resolve().is_relative_to(root):
            raise ValueError(path)
        data = path.read_bytes()
        for old, new in changes:
            if data.count(old.encode()) != 1:
                raise ValueError((path, old))
            data = data.replace(old.encode(), new.encode())
        pending[path] = data

    edit('Adventure/CampaignDataFolder.cs', ('internal static class CampaignDataFolder',
                                             'internal static partial class CampaignDataFolder'))
    edit('Adventure/M4Game.cs', ('string savePath = RosterSavePath();',
        f'string savePath = RosterSavePath();\n                CampaignDataFolder.UpgradeAdventures(DataFolder, config, {version});'),
        ('game.ShowSummit = OpenSummit;',
         f'CampaignDataFolder.MarkFirstCampaign(DataFolder, {version});\n'
         f'                game.Sides = new DnfPixel.SideAdventures.SideStore(game.Service, RosterId, {version});\n'
         '                if (game.Sides.Pending) game.Message = "支线纪念仍待领取，请确认重试。";\n'
         '                game.ShowSummit = OpenSummit;'))
    edit('Features/roster/CharacterRoster.cs', ('string text = Encode(next, selected);',
        'if (selected != Selected && File.Exists(SavePath(Selected) + ".side.pending"))\n'
        '                    throw new InvalidOperationException("请先领取当前角色的支线纪念。");\n'
        '                string text = Encode(next, selected);'))
    edit('Adventure/Campaign.cs', ('internal bool Pending => EndingRetry',
        'internal DnfPixel.SideAdventures.SideStore Sides;\n'
        '        internal bool Pending => Sides?.Pending == true || EndingRetry'),
        ('if (EchoPending) { PayEcho(); return; }', '''if (EchoPending) { PayEcho(); return; }
            if (Sides?.Pending == true)
            {
                Sides.Retry();
                Message = Sides.PairPending ? "请重新连接原演武房主，核对双影凭据。" :
                    Sides.Pending ? "纪念尚未保存，确认重试。" : "纪念已收录。";
                return;
            }'''))
    for src in [*sorted((HERE / 'Runtime').glob('*.cs')), HERE / 'Integration/AdventureUpgrade.cs']:
        dest = base / 'Features/side_adventures' / src.name
        if dest.exists() or not dest.resolve().is_relative_to(root):
            raise ValueError(dest)
        pending[dest] = src.read_bytes()
    for path, data in pending.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return pending


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('version', type=int, choices=[13, 14, 15])
    args = parser.parse_args()
    print('wired:', len(wire(args.project, args.version)))
