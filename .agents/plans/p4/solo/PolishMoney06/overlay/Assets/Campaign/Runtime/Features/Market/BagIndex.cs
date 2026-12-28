using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // One committed revision. The bag number is for display only; it is never a selection key.
    internal sealed partial class BagIndex
    {
        internal enum Ink { Text, Heading, Value, Loss }
        internal sealed class Row
        {
            internal ItemDefinition Def;
            internal ItemInstance Gear;
            internal string Title, Note, Badge;
            internal int Stock;
        }

        internal const int PageSize = 7;
        internal readonly GameProfile Profile;
        internal readonly Row[] Equipment, Materials;
        internal readonly List<(string text, Ink color)> Info = new List<(string, Ink)>();
        internal readonly List<(string text, Ink color)> Sources = new List<(string, Ink)>();
        internal readonly List<(string text, Ink color)> Uses = new List<(string, Ink)>();
        internal bool IsMaterial { get; private set; }
        internal int Index { get; private set; }
        internal int Page => Math.Max(Index, 0) / PageSize;
        internal Row[] Rows => IsMaterial ? Materials : Equipment;
        internal Row Selected => Index < 0 ? null : Rows[Index];
        internal string Notice { get; private set; }

        readonly ProgressionService service;
        readonly ForgeBook book;
        readonly ForgeTrail trail;
        readonly Func<ModifierDefinition, string> describe;
        ProgressionCatalog Catalog => service.Catalog;
        bool Shared => Profile.world.worldFlags.Contains(ProgressionService.ChapterFlag);

        internal BagIndex(ProgressionService service, Func<ModifierDefinition, string> describe)
        {
            this.service = service;
            this.describe = describe;
            Profile = service.Profile;
            book = new ForgeBook(service);
            trail = new ForgeTrail(service, book);
            Equipment = Profile.inventory.Select((gear, i) => {
                var def = Catalog.Item(gear.itemId);
                var entry = book.Rows.Single(r => r.Def == def);
                string id = gear.instanceId;
                string badge = book.Preset.Contains(id) ? "实装" : Profile.presets.Any(p => p.Contains(id)) ? "预设" :
                    Profile.recipes.Any(m => m.outputInstanceId == id) ? "制作" : "";
                return new Row { Def = def, Gear = gear, Title = $"#{i+1}  {def.name}", Badge = badge,
                    Note = $"{entry.Slot.name}   {Level(gear)}", Stock = 1 };
            }).ToArray();
            // Include depleted and undiscovered materials so the player can still look up sources.
            Materials = Catalog.Config.items.Where(d => d.kind == "material").Select(d => {
                int amount = service.MaterialCount(d.id);
                return new Row { Def = d, Title = d.name, Stock = amount, Note = amount == 0 ? "未持有" : $"持有 ×{amount}",
                    Badge = d.id == ForgeTrail.Cord ? "修复" : "" };
            }).OrderByDescending(r => r.Stock > 0).ToArray();
            Pick(false, 0);
        }

        internal void SelectInstance(string instanceId)
        {
            int i = string.IsNullOrEmpty(instanceId) ? -1 : Array.FindIndex(Equipment, x => x.Gear.instanceId == instanceId);
            Pick(false, i, "这件装备已不在当前背包，请重新选择。");
        }

        internal void Pick(bool materials, int index, string missing = null)
        {
            IsMaterial = materials;
            Index = index >= 0 && index < Rows.Length ? index : -1;
            Notice = null;
            Info.Clear(); Sources.Clear(); Uses.Clear();
            if (Index < 0)
            {
                Notice = missing ?? (materials ? "暂无材料记录。" : "背包中没有装备，可切换到材料页。");
                return;
            }
            if (materials) DescribeMaterial(Selected);
            else DescribeEquipment(Selected);
            AddSources(Selected.Def.id);
            AddMarket(Selected);
            if (Sources.Count == 0) Sources.Add(("暂无已知获取途径。", Ink.Text));
        }

        partial void AddMarket(Row row);

        string Level(ItemInstance gear) => Catalog.Item(gear.itemId).slot == "weapon"
            ? (Shared ? "共用炉阶 +" : "强化 +") + service.EnhancementLevel(gear) : $"{gear.rank} 阶";

        string Costs(MaterialCostData[] costs) => string.Join("、", costs.Select(c => $"{Catalog.Item(c.itemId).name} ×{c.quantity}"));

        void DescribeEquipment(Row row)
        {
            var gear = row.Gear;
            var entry = book.Rows.Single(e => e.Def == row.Def);
            string id = gear.instanceId;
            int level = Math.Max(entry.Slot.level, row.Def.requiredLevel);
            Info.Add(($"{entry.Slot.name}  ·  需要 Lv.{level}     {Level(gear)}", Ink.Heading));
            if (row.Def.slot == "weapon" && Shared && gear.enhancement != 0)
                Info.Add(($"本件旧强化 +{gear.enhancement}  ·  已由角色炉阶替代，不叠加", Ink.Text));
            var stats = new List<string>();
            float attack = Catalog.AscensionAttack(Profile, gear);
            for (int i = 0; i < service.EnhancementLevel(gear); ++i) attack += Catalog.Enhancement(i).attackBonus;
            foreach (var s in row.Def.baseStats)
            {
                if (s.stat == "Attack") { attack += s.value; continue; }
                string label = s.stat == "MaxHp" ? "生命" : s.stat == "MaxMp" ? "蓝量" : "减伤";
                stats.Add($"{label} {s.value:+0.##;-0.##;0}" + (s.stat == "Defense" ? "%" : ""));
            }
            if (attack != 0) stats.Insert(0, $"攻击 {attack:+0.##;-0.##;0}");
            if (stats.Count != 0) Info.Add((string.Join("     ", stats), Ink.Value));
            var effects = new List<ModifierDefinition>();
            bool reverse = CombatBuildFactory.AppendItem(Profile, Catalog, row.Def, effects);
            foreach (var effect in effects)
                Info.Add(((reverse ? "反面 · " : "") + describe(effect).Replace('\n', ' '), Ink.Text));

            var current = entry.Worn;
            Info.Add(($"当前预设  ·  {book.Preset.name}", Ink.Heading));
            if (current == gear) Info.Add(("本件已穿戴，属性已计入。", Ink.Value));
            else
            {
                Info.Add((current == null ? "同槽未穿戴" : $"同槽  #{Profile.inventory.IndexOf(current)+1}  {Catalog.Item(current.itemId).name}  {Level(current)}", Ink.Text));
                if (!string.IsNullOrEmpty(entry.Blocked)) Info.Add(("无法穿戴 · " + entry.Blocked, Ink.Loss));
                else
                {
                    // ForgeBook.Rows are grouped by template. Never use its suggested copy or advice.
                    var diff = book.Compare(entry, gear);
                    if (diff.Count == 0) Info.Add(("换上后，战斗属性不变。", Ink.Text));
                    foreach (var group in diff.GroupBy(d => d.good))
                        Info.Add(((group.Key ? "换上提升  " : "换上损失  ") + string.Join("   ", group.Select(d => d.caption)),
                            group.Key ? Ink.Value : Ink.Loss));
                }
            }

            var references = Profile.presets.Where(p => p.Contains(id)).ToArray();
            foreach (var p in references)
                Uses.Add(((p == book.Preset ? "当前穿戴  " : "预设引用  ") + p.name + " · " + entry.Slot.name, Ink.Heading));
            if (references.Length == 0) Uses.Add(("没有预设引用本件。", Ink.Text));
            else Uses.Add(("如需解除引用，请在仓库切换到对应预设并卸下。", Ink.Text));
            var mark = Profile.recipes.Find(m => m.outputInstanceId == id);
            if (mark != null)
            {
                Uses.Add(("工坊制作记录绑定本件，卸下也会保留记录。", Ink.Text));
                Sources.Add(($"本件记录  ·  工坊制作「{Catalog.Item(Catalog.Recipe(mark.recipeId).outputItem).name}」", Ink.Value));
            }
            else Sources.Add(("以下为同款获取途径，未记录本件的具体来处。", Ink.Text));
            if (entry.Recipe != null)
            {
                var r = entry.Recipe;
                Sources.Add(("工坊图纸  ·  " + (book.Gate(entry, null, null) ?? "可制作"), Ink.Heading));
                Sources.Add(("标准用料  " + Costs(r.materialCosts) + (r.goldCost > 0 ? $"   金币 ×{GoldText.Format(r.goldCost)}" : ""), Ink.Text));
            }
            foreach (var step in Catalog.Config.ascensions.Where(s => s.item == gear.itemId && s.fromRank == gear.rank))
            {
                Uses.Add(($"升阶 · {step.name}  攻击 +{step.attackDelta}  {book.Gate(entry, gear, step) ?? "可升阶"}", Ink.Heading));
                Uses.Add(("工坊用料  " + Costs(step.materialCosts), Ink.Text));
            }
            if (row.Def.slot == "weapon")
                Uses.Add((Shared ? "工坊强化提升本角色所有武器的共用炉阶。" : "在工坊强化本件武器。", Ink.Text));
        }

        void DescribeMaterial(Row row)
        {
            string id = row.Def.id;
            Info.Add(($"库存 ×{row.Stock}   ·   材料不占装备格", Ink.Value));
            if (id == ForgeTrail.Cord)
            {
                Info.Add((trail.CordNote(), Ink.Heading));
                Uses.Add((trail.CordNote(), Ink.Heading));
                Uses.Add(("修复消耗 1 根，桥与钟楼只能选一处。", Ink.Text));
                return;
            }
            service.MaterialBudget(id, out int reserved, out int free);
            bool forge = Catalog.Config.enhancements.Any(e => e.materialCosts.Any(c => c.itemId == id));
            if (forge)
            {
                Info.Add(($"强化前预留给制作 ×{reserved}   ·   其余 ×{free}", Ink.Text));
                int voucher = LegacyForge.Credit(Profile, Catalog, id);
                if (voucher != 0) Info.Add(($"旧炉凭单最多可抵 ×{voucher}，不计入库存。", Ink.Text));
            }
            int ready = 0, pending = 0;
            foreach (var g in trail.Goals)
            {
                var cost = Array.Find(g.Costs, c => c.itemId == id);
                if (cost == null) continue;
                string label = g.Step == null ? "制作" : "升阶";
                string state = g.Done ? "已完成" : g.Blocked ?? "可" + label;
                if (!g.Done) { ++pending; if (g.Blocked == null) ++ready; }
                Uses.Add(($"{label}  {g.Name}  ×{cost.quantity}   ·   {state}", g.Blocked == null ? Ink.Value : Ink.Text));
            }
            Info.Add(($"工坊  ·  未完成工艺 {pending} 项，现可进行 {ready} 项", Ink.Heading));
            if (forge)
            {
                foreach (var e in Catalog.Config.enhancements)
                {
                    var cost = Array.Find(e.materialCosts, c => c.itemId == id);
                    if (cost == null) continue;
                    string state = !Shared ? "" : e.toLevel <= Profile.weaponForge.level ? "  ·  已完成" :
                        e.fromLevel == Profile.weaponForge.level && Profile.weaponForge.guaranteed ? "  ·  下次免费" : "";
                    Uses.Add(($"武器强化  +{e.fromLevel} → +{e.toLevel}  ×{cost.quantity}" + state, Ink.Text));
                }
            }
            if (Uses.Count > 0) Uses.Insert(0, ("工坊标准用量  ·  凭单抵扣以工坊预览为准", Ink.Heading));
            else Uses.Add(("暂无工坊用途。", Ink.Text));
            var rooms = trail.Sources(id);
            int left = rooms.Where(s => s.CanStillEarn).Sum(s => s.Fixed);
            Info.Add(($"剩余首胜保底 ×{left}  ·  不含随机抽取", Ink.Value));
            var next = rooms.FirstOrDefault(s => s.CanStillEarn);
            if (next != null) Info.Add(($"{next.Room}  ·  {next.State}", Ink.Text));
        }

        void AddSources(string id)
        {
            if (id == CharacterClassCatalog.WeaponItemId(Profile.classId))
                Sources.Add((CharacterClassCatalog.Name(Profile.classId) + "启程时获得。", Ink.Heading));
            foreach (var room in trail.Sources(id))
            {
                Sources.Add(($"{room.Node}  {room.Room}  ·  {room.Region}", Ink.Heading));
                if (room.Fixed > 0) Sources.Add(($"首胜保底 ×{room.Fixed}", Ink.Value));
                if (!string.IsNullOrEmpty(room.Random)) Sources.Add(("首胜抽取  " + room.Random, Ink.Text));
                Sources.Add((room.State, room.Inconsistent ? Ink.Loss : Ink.Text));
            }
        }
    }
}
