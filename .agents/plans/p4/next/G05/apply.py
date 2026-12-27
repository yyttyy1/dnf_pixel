"""Merge G05 onto an isolated J07 copy. For J16 install G03, G04 and J15 first."""
from pathlib import Path
import sys
import uuid

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
RUNTIME = Path('Assets/Campaign/Runtime')


def apply(project):
    project = project.resolve(strict=True)
    if not project.is_relative_to(TMP) or project.is_relative_to(TMP / 'p4-j07'):
        raise ValueError('Use a private copy under .agents/tmp')
    runtime = project / RUNTIME
    edits = {}

    def text(name):
        path = runtime / name
        return edits.get(path, path.read_bytes()).decode('utf8')

    def replace(name, old, new):
        content = text(name)
        nl = '\r\n' if '\r\n' in content else '\n'
        old = old.replace('\n', nl)
        if content.count(old) != 1:
            raise ValueError(f'Review hook in {name}: {old}')
        edits[runtime / name] = content.replace(old, new.replace('\n', nl)).encode('utf8')

    def before(name, key, insert):
        replace(name, key, insert + key)

    models = 'Progression/ProfileModels.cs'
    before(models, 'public int experience;', 'internal EchoLedger echo = new EchoLedger();\n        ')
    before(models, 'activePresetId = activePresetId,', 'echo = echo.Clone(),\n                ')
    codec = 'Progression/ProfileCodec.cs'
    if 'static partial class ProfileCodec' not in text(codec):
        replace(codec, 'static class ProfileCodec', 'static partial class ProfileCodec')
    if 'const int CurrentVersion = 5;' not in text(codec):
        replace(codec, 'const int CurrentVersion = 4;', 'const int CurrentVersion = 5;')
    before(codec, r'+ ",\"inventoryCapacity\":" + SaveJson.Number(profile.inventoryCapacity)',
           r'+ ",\"echo\":" + EncodeEcho(profile.echo)' + '\n                ')
    before(codec, 'profile.weaponForge = version < 4', 'if (version >= 5) profile.echo = RequiredEcho(root);\n            ')
    before(codec, 'ValidateWorld(profile.world);',
           'if (profile.echo == null) throw new ArgumentException("Missing echo ledger");\n            profile.echo.Validate(profile);\n            ')

    factory = 'Progression/CombatBuildFactory.cs'
    if 'ReverseItem(' not in text(factory):
        # Standalone J07 checks use an equivalent hook. J16 keeps the one supplied by G03.
        if 'sealed partial class CombatBuildFactory' not in text(factory):
            replace(factory, 'sealed class CombatBuildFactory', 'sealed partial class CombatBuildFactory')
        before(factory, 'private readonly ProgressionCatalog catalog;',
               'static partial void ReverseItem(GameProfile p, string presetId, string itemId, List<ModifierDefinition> effects, ref bool replaced);\n        ')
        before(factory, 'foreach (var effectId in item.effectIds',
               'bool replaced = false;\n                ReverseItem(profile, preset.id, item.id, effects, ref replaced);\n                if (replaced) continue;\n                ')

    campaign = 'Adventure/Campaign.cs'
    before(campaign, 'First.RewardBlocked || route.PendingNode != null;', 'EchoPending || ')
    before(campaign, 'Practice != null ? Practice.Passed : InTrial ?', 'Echo != null ? Echo.Victory != null && !EchoPending :\n            ')
    before(campaign, 'OfferPractice(options);', 'OfferEcho();\n            ')
    before(campaign, 'if (Practice != null) { Leave(); return; }', 'if (EchoPending) { PayEcho(); return; }\n            ')
    before(campaign, 'if (Practice != null) { EndPractice(); return; }',
           'if (Echo != null) { if (!EchoPending) LeaveEcho(); return; }\n            ')
    before(campaign, 'if (InTrial) { if (Trial.Retry())',
           'if (Echo != null) { Echo.Retry(); NewRound(); Message = "重新挑战回响"; return; }\n            ')
    before(campaign, 'if (InTrial) { Trial.Tick(command);', 'if (Echo != null) { TickEcho(command); return; }\n            ')
    before(campaign, 'Message = Service.LoadMessage;', 'if (P.echo.Pending != null) Message = "回响胜利已登记，确认领取。";\n            else ')
    before('Adventure/M4Game.cs', 'game.Signal += ObserveBounty;', 'game.ShowEchoBoard = () => OpenEchoHunt();\n                ')
    before('Features/bounty/BountyHud.cs', 'game.Battle == null || game.Practice != null', 'game.Echo != null || ')
    atlas = 'Adventure/TownAtlas.cs'
    replace(atlas, 'Summon, Lobby }', 'Summon, Lobby, EchoHunt = 102 }')
    before(atlas, 'var back = keys.Profile.GetKey(InputActionId.Pause);',
           'if (atlas == AtlasPage.EchoHunt) { EchoBoardKeys(); return true; }\n            ')
    start = 'void DrawAtlas()\n        {'
    replace(atlas, start, start + '\n            if (atlas == AtlasPage.EchoHunt) { DrawEchoHunt(); return; }')
    page = 'Features/forge/ForgePage.cs'
    if 'new Rect(781,410,110,34)' not in text(page):
        replace(page, 'new Rect(355,411,373,33)', 'new Rect(355,411,236,33)')
        anchor = 'if (ForgeButton(new Rect(731,410,160,34),"留料与来源"))'
    else:
        anchor = 'if (ForgeButton(new Rect(781,410,110,34),"留料与来源"))'
    before(page, anchor, 'if (ForgeButton(new Rect(596,410,91,34),"回响追件")) { OpenEchoHunt(); return; }\n            ')
    hud = 'Adventure/CampaignHud.cs'
    replace(hud, '{b.CurrentRoomName}    生命', '{(game.Echo != null ? "回响 · " : "")}{b.CurrentRoomName}    生命')
    replace(hud, 'Label(412,138,380,craft.Name,title);', 'Label(412,138,EchoLedger.Open(game.P) ? 215 : 380,craft.Name,title);')
    before(hud, 'Label(802,138,208,$"背包 ', '''if (EchoLedger.Open(game.P) && Button(635,134,149,"回响追件"))
            { world.Close(); game.CloseSite(); SyncPanel(); OpenEchoHunt(); return; }
            ''')

    has_summit = any('partial void OpenEchoHunt();' in f.read_text(encoding='utf-8-sig') for f in runtime.rglob('*.cs'))
    for source in sorted((HERE / RUNTIME).rglob('*.cs')):
        dest = project / source.relative_to(HERE)
        meta = dest.with_suffix('.cs.meta')
        if dest.exists() or meta.exists():
            raise FileExistsError(dest)
        data = source.read_bytes()
        if source.name == 'EchoHuntHud.cs' and not has_summit:
            data = data.replace(b'partial void OpenEchoHunt()', b'void OpenEchoHunt()')
        edits[dest] = data
        guid = uuid.uuid5(uuid.NAMESPACE_URL, 'dnf-pixel/g05/' + source.relative_to(HERE).as_posix()).hex
        edits[meta] = f'fileFormatVersion: 2\nguid: {guid}\n'.encode('utf8')
    for path, data in edits.items():
        path.write_bytes(data)
    print('G05: installed', len(edits), 'files in', project, flush=True)


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
