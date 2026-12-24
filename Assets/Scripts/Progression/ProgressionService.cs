using System;
using System.Collections.Generic;
using System.IO;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    public enum ProgressionCode
    {
        Ok,
        DuplicateRequest,
        AlreadyClaimed,
        AlreadyCrafted,
        Locked,
        NotFound,
        InvalidSlot,
        LevelTooLow,
        MaterialsInsufficient,
        InventoryFull,
        MaxEnhancement,
        EnhancementFailed,
        SaveFailed,
    }

    public sealed class RewardSummary
    {
        public int experience;
        public int levelBefore, levelAfter;
        public readonly List<string> materials = new List<string>();
        public readonly List<string> items = new List<string>();
        public string Describe()
        {
            var parts = new List<string>();
            if (experience > 0) parts.Add($"经验 +{experience}");
            parts.AddRange(materials);
            parts.AddRange(items);
            if (levelAfter > levelBefore) parts.Add($"升级 Lv.{levelBefore} → Lv.{levelAfter}");
            return parts.Count == 0 ? "无新的首通奖励" : string.Join("，", parts);
        }
    }

    public sealed class ProgressionResult
    {
        public bool Ok;
        public ProgressionCode Code;
        public string Message;
        public ItemInstance Item;
        public RewardSummary Reward;
        public bool EnhancementSucceeded;
    }

    public sealed class ProgressionService
    {
        public const int InventoryCapacity = 20;
        private readonly ProgressionCatalog catalog;
        private readonly IProfileStore store;
        private readonly CombatBuildFactory buildFactory;

        public GameProfile Profile { get; private set; }
        public string LoadMessage { get; private set; }
        public ProgressionCatalog Catalog => catalog;
        public string StorageDescription => store.Description;

        public ProgressionService(CombatConfig config, IProfileStore store)
        {
            catalog = new ProgressionCatalog(config);
            this.store = store ?? throw new ArgumentNullException(nameof(store));
            buildFactory = new CombatBuildFactory(catalog);
            var loaded = store.Load();
            LoadMessage = loaded.Message;
            Profile = loaded.Profile ?? NewProfile();
        }

        public CharacterLevelData LevelData => catalog.Level(Profile.level);
        public CombatBuild CreateBuild() => buildFactory.Create(Profile);
        public int MaterialCount(string itemId)
        {
            foreach (var stack in Profile.materials) if (stack.itemId == itemId) return stack.quantity;
            return 0;
        }

        public ProgressionResult Equip(string instanceId, string slot, string requestId = null)
        {
            if (!string.IsNullOrEmpty(requestId) && Processed(Profile, requestId))
                return Result(ProgressionCode.DuplicateRequest, "重复装备请求已忽略");
            return Commit(candidate => {
                var item = CombatBuildFactory.Find(candidate, instanceId);
                if (item == null) return Result(ProgressionCode.NotFound, "背包里没有这件装备");
                var definition = catalog.Item(item.itemId);
                if (definition.kind != "equipment") return Result(ProgressionCode.InvalidSlot, "材料不能装备");
                if (definition.slot != slot) return Result(ProgressionCode.InvalidSlot, "装备槽不匹配");
                if (candidate.level < definition.requiredLevel)
                    return Result(ProgressionCode.LevelTooLow, $"需要 Lv.{definition.requiredLevel}");
                if (slot == "accessory" && !candidate.unlockedFeatures.Contains("equipment.accessory"))
                    return Result(ProgressionCode.Locked, "Lv.2 解锁饰品槽");
                CombatBuildFactory.ActivePreset(candidate).Set(slot, instanceId);
                MarkRequest(candidate, requestId);
                return Result(ProgressionCode.Ok, $"已装备 {definition.name}");
            });
        }

        public ProgressionResult Unequip(string slot, string requestId = null)
        {
            if (!string.IsNullOrEmpty(requestId) && Processed(Profile, requestId))
                return Result(ProgressionCode.DuplicateRequest, "重复卸装请求已忽略");
            return Commit(candidate => {
                if (slot != "weapon" && slot != "top" && slot != "boots" && slot != "accessory")
                    return Result(ProgressionCode.InvalidSlot, "M2 只开放四个装备槽");
                CombatBuildFactory.ActivePreset(candidate).Set(slot, null);
                MarkRequest(candidate, requestId);
                return Result(ProgressionCode.Ok, "已卸下并立即移除装备效果");
            });
        }

        public ProgressionResult SwitchPreset(string presetId)
        {
            return Commit(candidate => {
                foreach (var preset in candidate.presets)
                {
                    if (preset.id != presetId) continue;
                    candidate.activePresetId = presetId;
                    return Result(ProgressionCode.Ok, $"已切换 {preset.name}");
                }
                return Result(ProgressionCode.NotFound, "预设不存在");
            });
        }

        public ProgressionResult Craft(string recipeId, string requestId)
        {
            if (string.IsNullOrEmpty(requestId)) return Result(ProgressionCode.InvalidSlot, "制作请求缺少请求号");
            if (Processed(Profile, requestId)) return Result(ProgressionCode.DuplicateRequest, "重复制作请求已忽略");
            RecipeDefinition recipe;
            try { recipe = catalog.Recipe(recipeId); }
            catch { return Result(ProgressionCode.NotFound, "配方不存在"); }
            if (catalog.Config == null) return Result(ProgressionCode.NotFound, "配置缺失");
            if (!recipe.repeatable && RecipeCrafted(Profile, recipeId))
                return Result(ProgressionCode.AlreadyCrafted, "该图纸已经制作过");
            return Commit(candidate => {
                if (!recipe.repeatable && RecipeCrafted(candidate, recipeId))
                    return Result(ProgressionCode.AlreadyCrafted, "该图纸已经制作过");
                if (!string.IsNullOrEmpty(recipe.unlockFlag) &&
                    !candidate.unlockedFeatures.Contains(recipe.unlockFlag))
                    return Result(ProgressionCode.Locked, "等级尚未解锁该配方");
                if (!HasMaterials(candidate, recipe.materialCosts) || candidate.gold < recipe.goldCost)
                    return Result(ProgressionCode.MaterialsInsufficient, "材料不足，未扣除任何资源");
                if (candidate.inventory.Count >= InventoryCapacity)
                    return Result(ProgressionCode.InventoryFull, "背包已满，未扣除任何资源");
                var definition = catalog.Item(recipe.outputItem);
                if (candidate.level < definition.requiredLevel)
                    return Result(ProgressionCode.LevelTooLow, $"需要 Lv.{definition.requiredLevel}");
                Consume(candidate, recipe.materialCosts, recipe.goldCost);
                var item = CreateInstance(candidate, recipe.outputItem);
                candidate.recipes.Add(new RecipeMark { recipeId = recipe.id, outputInstanceId = item.instanceId });
                MarkRequest(candidate, requestId);
                return new ProgressionResult {
                    Ok = true, Code = ProgressionCode.Ok, Item = item,
                    Message = $"制作完成：{definition.name}"
                };
            });
        }

        public ProgressionResult Enhance(string instanceId, long seed, string requestId)
        {
            if (string.IsNullOrEmpty(requestId)) return Result(ProgressionCode.InvalidSlot, "强化请求缺少请求号");
            if (Processed(Profile, requestId)) return Result(ProgressionCode.DuplicateRequest, "重复强化请求已忽略");
            return Commit(candidate => {
                var item = CombatBuildFactory.Find(candidate, instanceId);
                if (item == null) return Result(ProgressionCode.NotFound, "装备不存在");
                var definition = catalog.Item(item.itemId);
                if (definition.kind != "equipment" || definition.slot != "weapon")
                    return Result(ProgressionCode.InvalidSlot, "M2 只强化武器");
                if (item.enhancement >= 3) return Result(ProgressionCode.MaxEnhancement, "武器已强化至 +3");
                EnhancementDefinition rule = catalog.Enhancement(item.enhancement);
                if (!HasMaterials(candidate, rule.materialCosts) || candidate.gold < rule.goldCost)
                    return Result(ProgressionCode.MaterialsInsufficient, "强化材料不足，装备与材料均未变化");
                Consume(candidate, rule.materialCosts, rule.goldCost);
                bool success = DeterministicRng.Chance(seed, rule.successChance);
                if (success)
                {
                    item.enhancement++;
                    string flag = "weapon.enhancement." + item.enhancement;
                    if (!candidate.unlockedFeatures.Contains(flag)) candidate.unlockedFeatures.Add(flag);
                }
                MarkRequest(candidate, requestId);
                var result = new ProgressionResult {
                    Ok = true,
                    Code = success ? ProgressionCode.Ok : ProgressionCode.EnhancementFailed,
                    EnhancementSucceeded = success,
                    Item = item,
                    Message = success
                        ? $"强化成功：{definition.name} +{item.enhancement}"
                        : "强化失败：只损失本次材料，装备未碎、未掉级"
                };
                result.Reward = new RewardSummary();
                result.Reward.materials.Add("本次强化材料已消耗");
                return result;
            });
        }

        public ProgressionResult GrantRoomClear(int layer, long seed, string requestId)
        {
            if (string.IsNullOrEmpty(requestId)) return Result(ProgressionCode.InvalidSlot, "首通结算缺少请求号");
            if (Processed(Profile, requestId)) return Result(ProgressionCode.DuplicateRequest, "重复结算已幂等忽略");
            string claimId = "floor:" + layer;
            if (Profile.claimedRewards.Contains(claimId) && !HasRepeatableDrops(layer))
                return Result(ProgressionCode.AlreadyClaimed, "该层首通奖励已经领取");
            return Commit(candidate => {
                if (Processed(candidate, requestId)) return Result(ProgressionCode.DuplicateRequest, "重复结算已幂等忽略");
                if (candidate.claimedRewards.Contains(claimId) && !HasRepeatableDrops(layer))
                    return Result(ProgressionCode.AlreadyClaimed, "该层首通奖励已经领取");
                var reward = ResolveDrops(candidate, layer, seed, !candidate.claimedRewards.Contains(claimId));
                if (reward == null) return Result(ProgressionCode.InventoryFull, "背包已满；整次结算未写档，请留出装备位");
                if (!candidate.claimedRewards.Contains(claimId)) candidate.claimedRewards.Add(claimId);
                candidate.encounterCounter++;
                MarkRequest(candidate, requestId);
                var result = new ProgressionResult {
                    Ok = true, Code = ProgressionCode.Ok, Reward = reward,
                    Message = reward.Describe()
                };
                return result;
            });
        }

        public bool CanEnterLayer(int layer, out string reason)
        {
            DungeonRoomDefinition room;
            try { room = catalog.Dungeon(layer); }
            catch { reason = "地下城层不存在"; return false; }
            if (Profile.level < room.requiredLevel)
            {
                reason = $"需要 Lv.{room.requiredLevel}";
                return false;
            }
            if (!string.IsNullOrEmpty(room.requiredFlag) && !Profile.unlockedFeatures.Contains(room.requiredFlag))
            {
                reason = layer == 3 ? "需要把武器强化到 +1" : "尚未解锁";
                return false;
            }
            reason = "可进入";
            return true;
        }

        public long NextEncounterSeed(int layer)
        {
            return unchecked(Profile.seed + Profile.encounterCounter * 104729L + catalog.Dungeon(layer).seedSalt);
        }

        public bool SaveNow(out string message)
        {
            try
            {
                store.Save(Profile.Clone());
                message = "进度已保存";
                return true;
            }
            catch (Exception exception)
            {
                message = "保存失败：" + exception.Message;
                return false;
            }
        }

        public ProgressionResult DeleteSave()
        {
            try
            {
                store.MoveToTrash();
                var fresh = NewProfile();
                store.Save(fresh);
                Profile = fresh;
                LoadMessage = "已删除旧档并创建新角色；旧文件保留在 deleted 后缀中";
                return Result(ProgressionCode.Ok, LoadMessage);
            }
            catch (Exception exception)
            {
                return Result(ProgressionCode.SaveFailed, "删档失败：" + exception.Message);
            }
        }

        // 世界交互与长期进度共用同一份克隆、校验、写盘提交；回调返回 null 表示成功。
        internal bool TryCommitAtomic(Func<GameProfile, string> action, out string message)
        {
            lock (this)
            {
                var candidate = Profile.Clone();
                string error;
                try { error = action(candidate); }
                catch (Exception exception)
                {
                    message = "世界事务失败：" + exception.Message;
                    return false;
                }
                if (!string.IsNullOrEmpty(error))
                {
                    message = error;
                    return false;
                }
                try
                {
                    store.Save(candidate);
                    Profile = candidate;
                    message = "";
                    return true;
                }
                catch (Exception exception)
                {
                    message = "原子结算未提交：" + exception.Message;
                    return false;
                }
            }
        }

        private ProgressionResult Commit(Func<GameProfile, ProgressionResult> action)
        {
            var candidate = Profile.Clone();
            ProgressionResult result;
            try { result = action(candidate); }
            catch (Exception exception)
            {
                return Result(ProgressionCode.NotFound, exception.Message);
            }
            if (!result.Ok) return result;
            try
            {
                store.Save(candidate);
                Profile = candidate;
                return result;
            }
            catch (Exception exception)
            {
                return Result(ProgressionCode.SaveFailed, "原子结算未提交：" + exception.Message);
            }
        }

        private RewardSummary ResolveDrops(GameProfile candidate, int layer, long seed, bool firstClear)
        {
            var guaranteed = new List<DropTableEntry>();
            var random = new List<DropTableEntry>();
            foreach (var row in catalog.Config.dropTable ?? Array.Empty<DropTableEntry>())
            {
                if (row.room != layer || (row.firstClearOnly && !firstClear)) continue;
                if (row.guarantee) guaranteed.Add(row);
                else if (!random.Contains(row)) random.Add(row);
            }
            var selected = new List<DropTableEntry>(guaranteed);
            if (random.Count > 0)
            {
                float total = 0;
                foreach (var row in random) total += row.weight;
                ulong state = unchecked((ulong)seed);
                float roll = (float)(DeterministicRng.Next(ref state) % 1000000UL) / 1000000f * total;
                foreach (var row in random)
                {
                    if (roll < row.weight) { selected.Add(row); break; }
                    roll -= row.weight;
                }
            }
            int newEquipment = 0;
            foreach (var row in selected)
                if (row.entryKind == "item" && catalog.Item(row.entry).kind == "equipment") newEquipment++;
            if (candidate.inventory.Count + newEquipment > InventoryCapacity) return null;

            var summary = new RewardSummary { levelBefore = candidate.level };
            foreach (var row in selected)
            {
                if (row.entryKind == "xp") summary.experience += row.quantity;
                else
                {
                    var definition = catalog.Item(row.entry);
                    if (definition.kind == "equipment")
                    {
                        for (int i = 0; i < row.quantity; i++)
                        {
                            var instance = CreateInstance(candidate, definition.id);
                            summary.items.Add(definition.name);
                        }
                    }
                    else
                    {
                        AddMaterial(candidate, definition.id, row.quantity);
                        summary.materials.Add($"{definition.name} ×{row.quantity}");
                    }
                }
            }
            AddExperience(candidate, summary.experience);
            summary.levelAfter = candidate.level;
            return summary;
        }

        private bool HasRepeatableDrops(int layer)
        {
            foreach (var row in catalog.Config.dropTable ?? Array.Empty<DropTableEntry>())
                if (row.room == layer && !row.firstClearOnly) return true;
            return false;
        }

        private void AddExperience(GameProfile profile, int amount)
        {
            if (amount <= 0) return;
            profile.experience += amount;
            while (profile.level < 10)
            {
                var current = catalog.Level(profile.level);
                if (profile.experience < current.expToNext) break;
                profile.experience -= (int)current.expToNext;
                profile.level++;
                RefreshUnlocks(profile);
            }
            if (profile.level >= 10) profile.experience = 0;
        }

        private void RefreshUnlocks(GameProfile profile)
        {
            for (int level = 1; level <= profile.level; level++)
            {
                foreach (string unlock in catalog.Level(level).unlocks ?? Array.Empty<string>())
                {
                    if (unlock.StartsWith("skill.", StringComparison.Ordinal))
                    {
                        string skill = unlock.Substring("skill.".Length);
                        if (!profile.unlockedSkills.Contains(skill)) profile.unlockedSkills.Add(skill);
                    }
                    else if (!profile.unlockedFeatures.Contains(unlock))
                        profile.unlockedFeatures.Add(unlock);
                }
            }
        }

        private GameProfile NewProfile()
        {
            var profile = new GameProfile();
            RefreshUnlocks(profile);
            var starter = CreateInstance(profile, "worn_sword");
            profile.presets.Add(new EquipmentPreset {
                id = "build_a", name = "预设 A · 基础", weapon = starter.instanceId
            });
            profile.presets.Add(new EquipmentPreset {
                id = "build_b", name = "预设 B · 备用", weapon = starter.instanceId
            });
            profile.activePresetId = "build_a";
            return profile;
        }

        private ItemInstance CreateInstance(GameProfile profile, string itemId)
        {
            var instance = new ItemInstance {
                instanceId = "item_" + (++profile.itemSequence).ToString("D4"),
                itemId = itemId,
                enhancement = 0,
            };
            profile.inventory.Add(instance);
            return instance;
        }

        private bool HasMaterials(GameProfile profile, MaterialCostData[] costs)
        {
            foreach (var cost in costs ?? Array.Empty<MaterialCostData>())
                if (MaterialCount(profile, cost.itemId) < cost.quantity) return false;
            return true;
        }

        private void Consume(GameProfile profile, MaterialCostData[] costs, int gold)
        {
            foreach (var cost in costs ?? Array.Empty<MaterialCostData>())
                AddMaterial(profile, cost.itemId, -cost.quantity);
            profile.gold -= gold;
        }

        private static int MaterialCount(GameProfile profile, string itemId)
        {
            foreach (var stack in profile.materials) if (stack.itemId == itemId) return stack.quantity;
            return 0;
        }

        private static void AddMaterial(GameProfile profile, string itemId, int amount)
        {
            MaterialStack target = null;
            foreach (var stack in profile.materials) if (stack.itemId == itemId) { target = stack; break; }
            if (target == null)
            {
                if (amount <= 0) return;
                profile.materials.Add(new MaterialStack { itemId = itemId, quantity = amount });
                return;
            }
            target.quantity += amount;
            if (target.quantity <= 0) profile.materials.Remove(target);
        }

        private static bool RecipeCrafted(GameProfile profile, string recipeId)
        {
            foreach (var mark in profile.recipes) if (mark.recipeId == recipeId) return true;
            return false;
        }

        private static bool Processed(GameProfile profile, string requestId) =>
            !string.IsNullOrEmpty(requestId) && profile.processedRequestIds.Contains(requestId);

        private static void MarkRequest(GameProfile profile, string requestId)
        {
            if (string.IsNullOrEmpty(requestId)) return;
            profile.processedRequestIds.Add(requestId);
            while (profile.processedRequestIds.Count > 128) profile.processedRequestIds.RemoveAt(0);
        }

        private static ProgressionResult Result(ProgressionCode code, string message) =>
            new ProgressionResult { Ok = code == ProgressionCode.Ok, Code = code, Message = message };
    }
}
