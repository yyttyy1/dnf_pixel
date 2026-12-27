using System;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    // Construct a seat-local view once, before building the progression and reward catalogs.
    // Prices, recipe identifiers, item stats, XP and slot gates stay on the shared campaign rows.
    public static class SummonGrowth
    {
        const string Class = "summoner";

        static SkillDefinition Action(string key, string name, int mp, int ticks) => new SkillDefinition {
            id = "summoner_" + key, name = name, @class = Class, kind = "command", mp = mp,
            cooldown = ticks / 120f, charges = 1, segments = Array.Empty<SkillSegment>(),
            overrideSlots = Array.Empty<string>()
        };

        // Command prices only. Initial pact / renewal / bond costs live in SummonBattle.
        static SkillDefinition[] Actions() => new[] {
            Action("basic", "手击", 0, 40), Action("ember", "火狐·追令", 20, 480),
            Action("mist", "铃鸮·截令", 25, 960), Action("stone", "矿甲犰·冲撞", 0, 240),
            Action("ward", "护阵", 0, 600), Action("rally", "共鸣合击", 0, 0),
            Action("wind", "风跃", 0, 1680), Action("blink", "瞬移", 0, 384), Action("jump", "跳跃", 0, 0)
        };

        public static string PlannedChoice(int level)
        {
            for (int i = 0; i < SummonPact.ChoiceCount; ++i)
                if (SummonPact.ChoiceLevel(i) == level) return SummonPact.ChoiceId(i);
            return null;
        }

        static string Map(string id) => CharacterClassCatalog.ForClass(Class, id);

        public static string Caption(GameProfile profile, string label) => profile.classId != Class ? label :
            label.Replace("普攻", "手击").Replace("追斩", "追令").Replace("精挡", "精拦").Replace("破势", "截令");

        static ItemDefinition Item(ItemDefinition src)
        {
            if (src.slot != "weapon") return src;
            string id = Map(src.id);
            string name = id switch {
                "worn_staff" => "练习短杖", "watchman_staff" => "巡林短杖",
                "tempered_staff" => "暮铁杖", "gatebreaker_staff" => "断门杖",
                _ => throw new ArgumentException("未配置召唤师武器：" + src.id)
            };
            return new ItemDefinition { id = id, name = name, kind = src.kind, slot = src.slot,
                rarity = src.rarity, requiredLevel = src.requiredLevel, baseStats = src.baseStats,
                effectIds = src.effectIds, recipeId = src.recipeId };
        }

        static CharacterLevelData Level(CharacterLevelData src, SkillDefinition[] actions)
        {
            var unlocks = new List<string>();
            foreach (string token in src.unlocks ?? Array.Empty<string>())
                if (!token.StartsWith("skill.", StringComparison.Ordinal)) unlocks.Add(token);
            if (src.level == 1)
                foreach (var skill in actions) unlocks.Add("skill." + skill.id);
            string choice = PlannedChoice(src.level);
            if (choice != null) unlocks.Add("skill." + choice);
            return new CharacterLevelData { id = src.id, level = src.level, expToNext = src.expToNext,
                baseHp = src.baseHp, baseMp = src.baseMp, baseAttack = src.baseAttack,
                unlocks = unlocks.ToArray() };
        }

        public static CombatConfig Project(CombatConfig source, string classId)
        {
            if (source == null) throw new ArgumentNullException(nameof(source));
            bool projected = Array.Exists(source.items ?? Array.Empty<ItemDefinition>(), x => x.id == "worn_staff");
            if (classId != Class)
            {
                if (projected) throw new ArgumentException("切换职业时请从共享战役表重新建立目录");
                return source;
            }
            if (projected) return source;
            var actions = Actions();
            // Sword timelines remain available to the shared simulation constructor, never to the loadout.
            var skills = new List<SkillDefinition>(source.skills);
            skills.RemoveAll(s => SwordForms.Includes(s.id)); // Preserve the pre-1.1 command indices.
            skills.AddRange(actions);
            for (int i = 0; i < SummonPact.ChoiceCount; ++i)
                skills.Add(Action(SummonPact.ChoiceId(i).Substring("summoner_".Length),
                    SummonPact.ChoiceName(i), SummonPact.ChoiceCost(i), SummonPact.ChoiceRest(i)));
            return new CombatConfig {
                animations = source.animations, skills = skills.ToArray(), enemies = source.enemies,
                enemyAttacks = source.enemyAttacks, equipmentSlots = source.equipmentSlots,
                modifiers = source.modifiers, ascensions = source.ascensions, dungeons = source.dungeons,
                chapterRooms = source.chapterRooms, riftRules = source.riftRules, enhancements = source.enhancements,
                worldAreas = source.worldAreas, worldInteractables = source.worldInteractables,
                worldRoutes = source.worldRoutes,
                progression = Array.ConvertAll(source.progression, row => Level(row, actions)),
                items = Array.ConvertAll(source.items, Item),
                recipes = Array.ConvertAll(source.recipes, r => new RecipeDefinition {
                    id = r.id, outputItem = Map(r.outputItem), unlockFlag = r.unlockFlag,
                    materialCosts = r.materialCosts, goldCost = r.goldCost, repeatable = r.repeatable }),
                firstClears = Array.ConvertAll(source.firstClears, r => new FirstClearDefinition {
                    nodeId = r.nodeId, rewardId = r.rewardId, blueprints = r.blueprints, optionalPool = r.optionalPool,
                    grants = Array.ConvertAll(r.grants, g => new MaterialCostData {
                        itemId = Map(g.itemId), quantity = g.quantity }) }),
                dropTable = Array.ConvertAll(source.dropTable, r => new DropTableEntry {
                    id = r.id, room = r.room, entryKind = r.entryKind,
                    entry = r.entryKind == "item" ? Map(r.entry) : r.entry, quantity = r.quantity,
                    weight = r.weight, guarantee = r.guarantee, firstClearOnly = r.firstClearOnly })
            };
        }
    }
}
