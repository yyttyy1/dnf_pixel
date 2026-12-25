#if DEVELOPMENT_BUILD && !UNITY_EDITOR
using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.World;

namespace DnfPixel.Progression
{
    // Same assembly as the service: reuse its transaction, unlock, stack and instance rules.
    public sealed partial class ProgressionService
    {
        private int? devJumpLayer;

        internal sealed class DevSandbox
        {
            private sealed class MemoryStore : IProfileStore
            {
                private GameProfile saved;
                public string Description => "开发内存档 · 退出即清空";
                public ProfileLoad Load() => new ProfileLoad {
                    Status = saved == null ? ProfileLoadStatus.New : ProfileLoadStatus.Current,
                    Profile = saved?.Clone(), Message = Description
                };
                public void Save(GameProfile profile)
                {
                    ProfileCodec.Validate(profile);
                    saved = profile.Clone();
                }
                public void MoveToTrash() => saved = null;
            }

            private readonly MemoryStore memory = new MemoryStore();
            internal readonly ProgressionService Service;
            internal readonly WorldService World;
            internal readonly AdventureSession Session;
            internal CombatConfig Config => Service.Catalog.Config;
            internal const int MaxSamples = 1000;
            internal const int MaxGrant = 9999;

            // Deliberately no path, IProfileStore, existing profile or player service parameter.
            internal DevSandbox(CombatConfig config)
            {
                Service = new ProgressionService(config, memory);
                World = new WorldService(Service);
                Session = new AdventureSession(config, Service, true, World);
            }

            internal ProgressionService Reopen() => new ProgressionService(Config, memory);

            private bool ValidLayer(int layer) => layer >= 1 && layer <= BattleSimulation.RoomCount &&
                Array.Exists(Config.dungeons, room => room.layer == layer);

            internal bool Jump(int layer, out string message)
            {
                if (!ValidLayer(layer)) { message = "该关未接入战斗"; return false; }
                if (Session.Active) { message = "请先返回城镇"; return false; }
                // Only this synchronous Enter may bypass the gate; no level, flags or rewards changed.
                Service.devJumpLayer = layer;
                try { return Session.Enter(layer, out message); }
                finally { Service.devJumpLayer = null; }
            }

            private string Edit(Func<GameProfile, string> edit, string success)
            {
                if (Session.Active) return "请先返回城镇";
                return Service.TryCommitAtomic(edit, out string message) ? success : message;
            }

            internal string SetLevel(int target)
            {
                if (target < 1 || target > Config.progression.Length)
                    return "等级范围：1–" + Config.progression.Length;
                return Edit(p => {
                    // Remove only unlocks granted by the level table, preserving enhancements, etc.
                    foreach (var row in Config.progression)
                        foreach (var key in row.unlocks ?? Array.Empty<string>())
                            if (key.StartsWith("skill.", StringComparison.Ordinal))
                                p.unlockedSkills.Remove(key.Substring("skill.".Length));
                            else p.unlockedFeatures.Remove(key);
                    p.experience = 0;
                    for (int level = 1; level <= target; level++)
                    {
                        p.level = level;
                        Service.RefreshUnlocks(p);
                    }
                    foreach (var preset in p.presets)
                        foreach (string slot in new[] { "weapon", "top", "boots", "accessory" })
                        {
                            var item = CombatBuildFactory.Find(p, preset.Get(slot));
                            if (item != null && (Service.Catalog.Item(item.itemId).requiredLevel > target ||
                                (slot == "accessory" && !p.unlockedFeatures.Contains("equipment.accessory"))))
                                preset.Set(slot, null);
                        }
                    return null;
                }, $"已设为 Lv.{target}，当前级经验归零，超出等级的装备已卸下");
            }

            internal string Give(string id, int quantity)
            {
                if (quantity < 1 || quantity > MaxGrant) return "数量范围：1–" + MaxGrant;
                var item = Array.Find(Config.items, i => i.id == id);
                if (item == null) return "未知物品";
                return Edit(p => {
                    if (item.kind == "equipment")
                    {
                        if (quantity > InventoryCapacity - p.inventory.Count) return "背包空间不足，整批未发放";
                        if (p.itemSequence > int.MaxValue - quantity) return "装备编号已满";
                        for (int n = 0; n < quantity; n++) Service.CreateInstance(p, id);
                    }
                    else if (item.kind == "material")
                    {
                        if (MaterialCount(p, id) > int.MaxValue - quantity) return "材料数量溢出";
                        AddMaterial(p, id, quantity);
                    }
                    else return "不支持该物品类型";
                    return null;
                }, $"已发放 {item.name} ×{quantity}");
            }

            internal string ToggleDiscovery(string id)
            {
                if (string.IsNullOrEmpty(id) || !Array.Exists(World.Interactables,
                    row => row.outcomeKind == "clue" && row.outcomeValue == id)) return "事件未配置";
                bool wasFound = World.HasEvent(id);
                return Edit(p => {
                    if (!p.world.discoveredEvents.Remove(id)) p.world.discoveredEvents.Add(id);
                    return null;
                }, (wasFound ? "已取消发现：" : "已发现：") + id + " · 不改奖励、任务或灯光");
            }

            internal string Preview(int layer, long seed, int count, bool repeat)
            {
                if (!ValidLayer(layer)) return "该关未接入战斗";
                if (count < 1 || count > MaxSamples) return "次数范围：1–" + MaxSamples;
                if (seed > long.MaxValue - (count - 1)) return "种子范围溢出";
                var totals = new SortedDictionary<string, long>(StringComparer.Ordinal);
                int noDrops = 0;
                for (int i = 0; i < count; i++)
                {
                    // Each seed has a fresh bag and independent claim ledger. Never writes to memory.
                    var sample = new ProgressionService(Config, new MemoryStore());
                    if (repeat) sample.Profile.claimedRewards.Add("floor:" + layer);
                    int initialItems = sample.Profile.inventory.Count;
                    var roll = sample.GrantRoomClear(layer, seed + i, "preview");
                    if (roll.Code == ProgressionCode.AlreadyClaimed) { noDrops++; continue; }
                    if (!roll.Ok) return "模拟失败：" + roll.Message;
                    void Add(string name, int amount)
                    {
                        totals.TryGetValue(name, out long old);
                        totals[name] = old + amount;
                    }
                    Add("经验", roll.Reward.experience);
                    foreach (var stack in sample.Profile.materials) Add(World.ItemName(stack.itemId), stack.quantity);
                    for (int j = initialItems; j < sample.Profile.inventory.Count; j++)
                        Add(World.ItemName(sample.Profile.inventory[j].itemId), 1);
                }
                var parts = new List<string>();
                if (noDrops > 0) parts.Add("已领无重复掉落 ×" + noDrops);
                foreach (var pair in totals) parts.Add(pair.Key + " ×" + pair.Value);
                return $"第 {layer} 层 · {(repeat ? "重复" : "首通")} {count} 次 · 起始种子 {seed}：" + string.Join("，", parts);
            }
        }
    }
}
#endif
