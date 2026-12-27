"""G01 localized edits. Pass an unpacked candidate project root (not the Runtime path)."""
from pathlib import Path
import sys


def edit(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(f'G01: expected {count} anchor(s) {old!r}; got {text.count(old)}')
    return text.replace(old, new)


def service(text):
    text = edit(text, 'public sealed class ProgressionService', 'public sealed partial class ProgressionService')
    for verb in ('制作', '升阶', '强化'):
        text = edit(text, f'if (Processed(candidate, requestId)) return Result(ProgressionCode.DuplicateRequest, "重复{verb}请求已忽略");',
                    '''var blocked = WorkshopGate(candidate, requestId);
                if (blocked != null) return blocked;''')
    text = edit(text, 'if (!HasMaterials(candidate, recipe.materialCosts) || candidate.gold < recipe.goldCost)',
                '''var payable = recipe.materialCosts;
                bool covered = ChapterActive
                    ? LegacyForge.TryQuote(candidate, catalog, recipe.id, out payable)
                    : HasMaterials(candidate, payable);
                if (!covered || candidate.gold < recipe.goldCost)''')
    text = edit(text, '''if ((recipe.repeatable || candidate.inventory.Exists(i => i.itemId == recipe.outputItem)) &&
                    !CanSpendSurplus(candidate, recipe.materialCosts))
                    return Result(ProgressionCode.MaterialsInsufficient, "剩余材料已为其他工坊配方预留");
                Consume(candidate, recipe.materialCosts, recipe.goldCost);''',
                'Consume(candidate, payable, recipe.goldCost);')
    for anchor in ('candidate.recipes.Add(new RecipeMark { recipeId = recipe.id, outputInstanceId = item.instanceId });',
                   'item.rank = step.toRank;'):
        text = edit(text, anchor + '\n                MarkRequest(', anchor + '\n                MarkWorkshop(')
    return edit(text, 'return Result(ProgressionCode.InvalidSlot, "M2 只强化武器");',
                '''return Result(ProgressionCode.InvalidSlot, "只能强化武器");
                if (ChapterActive) return EnhanceWeapon(candidate, item, requestId);''')


def build(text):
    text = edit(text, 'public CombatBuild Create(GameProfile profile)', '''internal static int WeaponLevel(GameProfile p, ItemInstance weapon) =>
            p.world.worldFlags.Contains(ProgressionService.ChapterFlag) ? p.weaponForge.level : weapon.enhancement;

        public CombatBuild Create(GameProfile profile)''')
    return edit(text, 'for (int enhancement = 0; enhancement < instance.enhancement; enhancement++)',
                '''int weaponLevel = WeaponLevel(profile, instance);
                    for (int enhancement = 0; enhancement < weaponLevel; enhancement++)''')


def hud(text):
    text = edit(text, 'string enhanced = item.enhancement > 0 ? $"   强化 +{item.enhancement}" : "";',
                '''int level = game.Service.EnhancementLevel(item);
            string enhanced = level > 0 ? $"   炉阶 +{level}" : "";''')
    text = edit(text, 'i < item.enhancement;', 'i < level;')
    for var in ('item', 'target'):
        text = edit(text, var + '.enhancement', 'game.Service.EnhancementLevel(' + var + ')')
    text = edit(text, 'CraftCost CraftMaterial(MaterialCostData cost, bool surplusOnly)',
                'CraftCost CraftMaterial(MaterialCostData cost, bool surplusOnly, MaterialCostData[] payable = null)')
    text = edit(text, 'int missing = Math.Max(0, cost.quantity - available);',
                '''int due = payable == null ? cost.quantity : Array.Find(payable, v => v.itemId == cost.itemId)?.quantity ?? 0;
            int missing = Math.Max(0, due - available);''')
    text = edit(text, 'Payment = $"{name} ×{cost.quantity}",',
                '''Payment = $"{name} ×{due}" + (due < cost.quantity ? $"（旧炉抵 {cost.quantity-due}）" : ""),''')
    text = edit(text, 'Caption = $"{name}   {(reserved > 0 ?', '''Caption = due < cost.quantity ? $"{name}  实扣 {due} · 旧炉抵 {cost.quantity-due}" :
                    $"{name}   {(reserved > 0 ?''')
    text = edit(text, '''var costs = (step == null ? recipe.materialCosts : step.materialCosts)
                .Select(c => CraftMaterial(c, surplus)).ToArray();''',
                '''MaterialCostData[] payable = null;
            bool covered = recipe == null || LegacyForge.TryQuote(p, catalog, recipe.id, out payable);
            var required = step == null ? recipe.materialCosts : step.materialCosts;
            var costs = required.Select(c => CraftMaterial(c, surplus, covered ? payable : null)).ToArray();''')
    text = edit(text, 'else if (costs.Any(c => c.Missing > 0))',
                '''else if (required.Any(c => c.itemId == "bell_cord")) craft.Blocked = "铜丝绳只能用于修桥或修钟";
            else if (!covered && costs.All(c => c.Missing == 0)) craft.Blocked = "材料已为其他配方或炉阶预留";
            else if (costs.Any(c => c.Missing > 0))''')
    return text


def forge(text):
    for var in ('chosen', 'worn'):
        text = edit(text, var + '.enhancement', 'game.Service.EnhancementLevel(' + var + ')')
    text = edit(text, 'var preset = forgeBook.Preset;', '''if (DrawWeaponForge()) return;
            var preset = forgeBook.Preset;''')
    text = edit(text, 'var other = game.P.presets.Find(p => p != preset);',
                '''var presets = game.P.presets;
            var other = presets.Count > 1 ? presets[(presets.IndexOf(preset)+1) % presets.Count] : null;''')
    return edit(text, 'new Rect(9,4,216,34),$"{preset.name}   ·   Lv.{game.P.level}",17,Gold',
                'new Rect(9,4,126,34),$"{preset.name.Split(\'·\')[0].Trim()} · Lv.{game.P.level}",15,Gold')


def apply(project):
    here = Path(__file__).resolve().parent
    project = Path(project).resolve(strict=True)
    if project == here.parents[4]:
        raise ValueError('Use an isolated test or J07 candidate, not the working tree')
    root = project / 'Assets/Campaign/Runtime'
    patches = {'Progression/ProgressionService.cs': service, 'Progression/CombatBuildFactory.cs': build,
               'Adventure/CampaignHud.cs': hud, 'Features/forge/ForgePage.cs': forge}
    changes = {}
    for name, patch in patches.items():
        path = root / name
        newline = '\r\n' if b'\r\n' in path.read_bytes() else '\n'
        changed = patch(path.read_text(encoding='utf-8'))
        changes[path] = changed.replace('\n', newline).encode('utf-8')
    for src in (here / 'Runtime').rglob('*.cs'):
        path = root / src.relative_to(here / 'Runtime')
        if path.exists():
            raise ValueError(f'G01 runtime already installed: {path}')
        changes[path] = src.read_bytes()
    for path, data in changes.items():
        path.write_bytes(data)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('python apply.py <extracted-project>')
    apply(sys.argv[1])
