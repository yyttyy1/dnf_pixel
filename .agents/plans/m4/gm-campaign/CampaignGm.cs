#if DEVELOPMENT_BUILD && !UNITY_EDITOR
using System;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;

namespace DnfPixel.Adventure
{
    // No disk session, path, external service or existing character can be injected here.
    internal sealed class CampaignGm
    {
        readonly CombatConfig config;
        internal Campaign Game { get; private set; }
        internal string Feedback { get; private set; }
        internal readonly (string id, string name)[] Discoveries;
        internal CampaignGm(CombatConfig config)
        {
            this.config = config;
            Game = new Campaign(config, null);
            Discoveries = new WorldService(Game.Service).Interactables
                .Where(r => r.outcomeKind == "clue" && !string.IsNullOrEmpty(r.outcomeValue))
                .Select(r => (r.outcomeValue, r.name))
                .Concat(CampaignTables.Nodes.Where(n => n.EncounterKind == "hidden").Select(n => (n.NodeId, n.Name)))
                .ToArray();
        }

        internal bool Ready => Game.Walking && !Game.First.Active && Game.Service.ActiveAdventures == 0;
        bool Fail(string reason) { Feedback = reason; return false; }
        const string Busy = "请先结束战斗、结算或对话，再回到街上。";

        bool Change(Func<GameProfile, string> apply, string message)
        {
            if (!Ready) return Fail(Busy);
            if (!Game.Service.TryCommitAtomic(apply, out string error)) return Fail(error);
            Game.Refresh();
            Feedback = Game.Message = message;
            return true;
        }

        internal bool SetLevel(int level)
        {
            if (level < 1 || level > config.progression.Length) return Fail("等级范围：1–" + config.progression.Length);
            return Change(p => Game.Service.GmLevel(p, level), $"已设为 Lv.{level}，当前级经验归零。" +
                (level < Game.P.level ? "降级已清空技能栏，卸下不满足条件的装备。" : ""));
        }

        internal bool Give(string id, int count)
        {
            var item = Array.Find(config.items, i => i.id == id);
            if (item == null) return Fail("未配置该物品。");
            if (count < 1 || count > 9999) return Fail("发放数量范围：1–9999。");
            return Change(p => Game.Service.GmGrant(p, item, count), $"已发放 {item.name} ×{count}");
        }

        internal bool ToggleDiscovery(string id)
        {
            var clue = Array.Find(Discoveries, c => c.id == id);
            if (string.IsNullOrEmpty(clue.id)) return Fail("未配置该事件。");
            bool found = Game.P.world.discoveredEvents.Contains(id);
            return Change(p => {
                if (!p.world.discoveredEvents.Remove(id)) p.world.discoveredEvents.Add(id);
                return null;
            }, (found ? "已取消发现：" : "已发现：") + clue.name + "。只改标记，不结算任务与奖励。");
        }

        internal bool Reset() => Reset(false, null);
        internal bool Reset(bool discardPending, Action<Campaign> prepare)
        {
            if (discardPending ? !Game.Pending : !Ready) return Fail(Busy);
            try
            {
                var next = new Campaign(config, null);
                prepare?.Invoke(next);
                Game = next;
            }
            catch (Exception e) { return Fail("无法重建测试角色，已保留原进度：" + e.Message); }
            Feedback = Game.Message = "已重置测试角色。";
            return true;
        }

        internal bool Jump(string node, string fork)
        {
            if (!Ready) return Fail(Busy);
            try { Game.EnterGm(this, node, fork); }
            catch (ArgumentException e) { return Fail("无法进房：" + e.Message); }
            Feedback = Game.Message;
            return true;
        }

        internal string Preview(string node, string fork, long seed, int count, bool repeat, CombatEvent? signal = null) =>
            Feedback = Ready ? GmPreview.Roll(config, node, fork, seed, count, repeat, signal) : Busy;
    }

    internal sealed partial class Campaign
    {
        internal bool GmPractice { get; private set; }
        internal void EnterGm(CampaignGm owner, string node, string fork)
        {
            if (owner == null || owner.Game != this || !owner.Ready) throw new ArgumentException("不是当前测试角色。");
            // StartEncounter validates the node and branch. Publish only after the snapshot succeeds.
            var battle = ChapterBattle.Start(Service, node, fork);
            var skills = P.skillLoadout.Snapshot(battle.Build);
            regionalBuild = battle.Build;
            regionalSkills = skills;
            Battle = battle;
            GmPractice = true;
            Service.SetBattleActive(true);
            Message = "GM 练习 · " + node + " " + fork + " · 不结算";
        }

        void TickGm(CombatCommand command)
        {
            Battle.Tick(command);
            while (Battle.TryDrainEvent(out var signal))
            {
                Signal?.Invoke(signal);
                if (signal.Type == CombatEventType.RoomCleared)
                    Message = Battle.EncounterId + " 练习完成。未写入首胜、进度或奖励。";
            }
        }
    }
}

namespace DnfPixel.Progression
{
    internal sealed class GmMemoryStore : IProfileStore
    {
        GameProfile saved;
        public string Description => "GM 测试角色 · 仅存内存，退出即清空";
        public ProfileLoad Load() => new ProfileLoad {
            Status = saved == null ? ProfileLoadStatus.New : ProfileLoadStatus.Current,
            Profile = saved?.Clone(), Message = Description
        };
        public void Save(GameProfile profile) => saved = profile.Clone();
        public void MoveToTrash() => saved = null;
    }

    // The same clone/validate/commit path as ordinary inventory and world actions.
    public sealed partial class ProgressionService
    {
        internal string GmLevel(GameProfile p, int level)
        {
            if (!(store is GmMemoryStore) || ActiveAdventures != 0) return "仅限空闲测试角色。";
            foreach (var row in Catalog.Config.progression)
                foreach (var key in row.unlocks ?? Array.Empty<string>())
                    if (key.StartsWith("skill.", StringComparison.Ordinal)) p.unlockedSkills.Remove(key.Substring(6));
                    else p.unlockedFeatures.Remove(key);
            if (level < p.level) p.skillLoadout = SkillLoadout.Empty;
            p.experience = 0;
            for (int step = 1; step <= level; step++) { p.level = step; RefreshUnlocks(p); }
            foreach (var preset in p.presets)
                foreach (string slot in EquipmentPreset.Slots)
                {
                    var item = CombatBuildFactory.Find(p, preset.Get(slot));
                    if (item != null && Catalog.CheckEquipment(p, Catalog.Item(item.itemId), slot, out _) != ProgressionCode.Ok)
                        preset.Set(slot, null);
                }
            return null;
        }

        internal string GmGrant(GameProfile p, ItemDefinition item, int count)
        {
            if (!(store is GmMemoryStore) || ActiveAdventures != 0) return "仅限空闲测试角色。";
            if (item.kind == "equipment")
            {
                if (count > p.inventoryCapacity - p.inventory.Count) return "背包空间不足，整批未发放。";
                if (p.itemSequence > int.MaxValue - count) return "装备编号已满。";
                for (int i = 0; i < count; i++) CreateInstance(p, item.id);
            }
            else if (item.kind == "material")
            {
                if (MaterialCount(p, item.id) > int.MaxValue - count) return "材料数量溢出。";
                AddMaterial(p, item.id, count);
            }
            else return "只能发放装备和材料。";
            return null;
        }
    }
}
#endif
