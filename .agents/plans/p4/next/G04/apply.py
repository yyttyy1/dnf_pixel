"""Install into a disposable J07 copy or J16 after G03. Never modify the reference input."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
RUNTIME = Path('Assets/Campaign/Runtime')


def apply(project):
    project = project.resolve(strict=True)
    if not project.is_relative_to(TMP) or project.is_relative_to(TMP / 'p4-j07'):
        raise ValueError('A private copy under .agents/tmp is required')
    out = project / RUNTIME
    updates = {}

    def change(name, old, new):
        path = out / name
        source = updates.get(path, path.read_bytes())
        if source.count(old.encode()) != 1:
            raise ValueError(f'Check {name}: {old}')
        newline = '\r\n' if b'\r\n' in source else '\n'
        updates[path] = source.replace(old.encode(), new.replace('\n', newline).encode())

    models = 'Progression/ProfileModels.cs'
    change(models, 'public string id, name, weapon,',
           'public ForgeSeal frontSeal, backSeal;\n        public string id, name, weapon,')
    change(models, ' // 仅字符串字段', ' // 字符串和枚举均可直接复制')
    change(models, 'public WeaponForgeState weaponForge',
           'public ForgeSeal refining;\n        public WeaponForgeState weaponForge')
    change(models, 'weaponForge = weaponForge.Clone(),',
           'refining = refining,\n                weaponForge = weaponForge.Clone(),')
    codec = 'Progression/ProfileCodec.cs'
    if 'static partial class ProfileCodec' not in (out / codec).read_text(encoding='utf8'):
        change(codec, 'static class ProfileCodec', 'static partial class ProfileCodec')
    if 'const int CurrentVersion = 5;' not in (out / codec).read_text(encoding='utf8'):
        change(codec, 'const int CurrentVersion = 4;', 'const int CurrentVersion = 5;')
    forge = r'+ ",\"weaponForge\":" + Forge(profile.weaponForge)'
    change(codec, forge, r'+ ",\"refining\":" + EncodeSeals(profile)' + '\n                ' + forge)
    world = 'if (version >= 2) profile.world = RequiredWorld(root, "world");'
    change(codec, world, world + '\n            if (version >= 5) DecodeSeals(profile, root);')
    change(codec, 'if (profile.weaponForge == null)',
           'Refining.Validate(profile);\n            if (profile.weaponForge == null)')

    claims = 'Progression/ChapterClaims.cs'
    # All four bosses share this transaction. The source proofs just committed are also the receipt.
    ledger = 'p.claimedRewards.AddRange(pending.Select(r => r.RewardId));'
    change(claims, ledger, ledger + '''
                foreach (var plan in Refining.Plans)
                    if (pending.Any(r => r.RewardId == plan.Reward) && plan.Earned(p))
                        summary.items.Add(plan.Name + "炉印 ×1");''')

    factory = 'Progression/CombatBuildFactory.cs'
    if 'AddRefining(' not in (out / factory).read_text(encoding='utf8'):
        # Standalone J07: install the same extension point G03 supplies for J16.
        change(factory, 'sealed class CombatBuildFactory', 'sealed partial class CombatBuildFactory')
        change(factory, 'private readonly ProgressionCatalog catalog;',
               'static partial void AddRefining(GameProfile p, string presetId, List<ModifierDefinition> effects);'
               '\n        private readonly ProgressionCatalog catalog;')
        change(factory, 'foreach (var modifier in effects)',
               'AddRefining(profile, preset.id, effects);\n            foreach (var modifier in effects)')

    page = 'Features/forge/ForgePage.cs'
    change(page, 'if (DrawWeaponForge()) return;',
           'if (DrawRefining()) return;\n            if (DrawWeaponForge()) return;')
    change(page, 'if (ForgeButton(new Rect(731,410,160,34),"留料与来源"))',
           'if (ForgeButton(new Rect(692,410,84,34),"精炼",true)) { OpenRefining(); return; }\n'
           '            if (ForgeButton(new Rect(781,410,110,34),"留料与来源"))')
    change(page, 'ForgeLabel(new Rect(355,411,373,33)',
           'forgeText.wordWrap = true;\n            ForgeLabel(new Rect(355,407,236,41)')
    change(page, '   ·   点材料查来源。', '  ·  点材料查来源')
    change(page, '16,forgeNote == null ? ForgeMuted : forgeFailed ? ForgeRose : Jade);',
           'forgeNote == null ? 16 : 14,forgeNote == null ? ForgeMuted : forgeFailed ? ForgeRose : Jade);'
           '\n            forgeText.wordWrap = false;')
    for source in (HERE / RUNTIME).rglob('*'):
        if source.is_file():
            dest = project / source.relative_to(HERE)
            if dest.exists():
                raise FileExistsError(dest)
            updates[dest] = source.read_bytes()
    for path, data in updates.items():
        path.write_bytes(data)
        print('G04:', path.relative_to(project))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
