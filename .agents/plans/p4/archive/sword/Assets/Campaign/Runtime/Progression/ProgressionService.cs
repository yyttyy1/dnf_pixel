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

    public sealed partial class ProgressionService
    {
        public const int InventoryCapacity = GameProfile.DefaultCapacity;
        internal const string ChapterFlag = "chapter:C1:active";
        // A failed migration must not fall back to a legacy grant during the same session.
        internal bool ChapterRequested { get; private set; }
        internal void RequireChapter() => ChapterRequested = true;
        internal bool ChapterActive => ChapterRequested || Profile.world.worldFlags.Contains(ChapterFlag) ||
            Profile.claimedRewards.Exists(key => key.StartsWith("c1_", StringComparison.Ordinal));
        private readonly ProgressionCatalog catalog;
        private readonly IProfileStore store;
        private readonly CombatBuildFactory buildFactory;

        public GameProfile Profile { get; private set; }
        public string LoadMessage { get; private set; }
        public ProgressionCatalog Catalog => catalog;
        public string StorageDescription => store.Description;

        public ProgressionService(CombatConfig config, IProfileStore store, string classId = null)
        {
            if (store == null) throw new ArgumentNullException(nameof(store));
            // The roster supplies the expected class. Standalone callers with an existing
            // file need a read-only preview before choosing the seat-local item catalog.
            var preview = store.Load();
            classId = CharacterClassCatalog.Require(classId ?? preview?.Profile?.classId ?? CharacterClassCatalog.Swordsman);
            if (preview?.Profile != null && preview.Profile.classId != classId)
                throw new ArgumentException("名册与存档职业不符，原件已保留。");
            catalog = new ProgressionCatalog(SummonGrowth.Project(config, classId));
            this.store = store is ProfileStorage disk ? disk.WithCatalog(catalog) : store;
            buildFactory = new CombatBuildFactory(catalog);
            var loaded = this.store is ProfileStorage slot ? slot.LoadForPlay() : preview;
            LoadMessage = loaded.Message;
            Profile = loaded.Profile ?? NewProfile(classId);
            if (Profile.classId != classId) throw new ArgumentException("名册与存档职业不符，原件已保留。");
            catalog.ValidateProgress(Profile);
        }

        public CharacterLevelData LevelData => catalog.Level(Profile.level);
        public CombatBuild CreateBuild() => buildFactory.Create(Profile);

        internal int ActiveAdventures { get; private set; }
        internal void SetBattleActive(bool entering)
        {
            lock (this) ActiveAdventures += entering ? 1 : -1;
        }

        // Only the session lifecycle controls the lock; a caller cannot pass a false combat flag.
        public bool TrySetSkill(DnfPixel.Input.InputActionId action, string expected, string next, out string message)
        {
            return TryCommitAtomic(candidate => {
                if (ActiveAdventures != 0) return "请先离开战斗再整备技能";
                string error = candidate.skillLoadout.Change(action, expected, next, buildFactory.Create(candidate),
                    out var changed);
                if (error == null) candidate.skillLoadout = changed;
                return error;
            }, out message);
        }

        public int MaterialCount(string itemId)
        {
            foreach (var stack in Profile.materials) if (stack.itemId == itemId) return stack.quantity;
            return 0;
        }

        public ProgressionResult Equip(string instanceId, string slot, string requestId = null)
        {
            return Commit(candidate => {
                if (Processed(candidate, requestId)) return Result(ProgressionCode.DuplicateRequest, "重复装备请求已忽略");
                if (ActiveAdventures != 0) return Result(ProgressionCode.Locked, "请先离开战斗再更换装备");
                var item = CombatBuildFactory.Find(candidate, instanceId);
                if (item == null) return Result(ProgressionCode.NotFound, "背包里没有这件装备");
                var definition = catalog.Item(item.itemId);
                var code = catalog.CheckEquipment(candidate, definition, slot, out string reason);
                if (code != ProgressionCode.Ok) return Result(code, reason);
                var preset = CombatBuildFactory.ActivePreset(candidate);
                if (preset.Get(slot) != instanceId && preset.Contains(instanceId))
                    return Result(ProgressionCode.InvalidSlot, "同一预设不能重复装备实例");
                preset.Set(slot, instanceId);
                MarkRequest(candidate, requestId);
                return Result(ProgressionCode.Ok, $"已装备 {definition.name}");
            });
        }

        public ProgressionResult Unequip(string slot, string requestId = null)
        {
            return Commit(candidate => {
                if (Processed(candidate, requestId)) return Result(ProgressionCode.DuplicateRequest, "重复卸装请求已忽略");
                if (ActiveAdventures != 0) return Result(ProgressionCode.Locked, "请先离开战斗再卸下装备");
                if (!catalog.TrySlot(slot, out _)) return Result(ProgressionCode.InvalidSlot, "未知装备槽");
                CombatBuildFactory.ActivePreset(candidate).Set(slot, null);
                MarkRequest(candidate, requestId);
                return Result(ProgressionCode.Ok, "已卸下并立即移除装备效果");
            });
        }

        public ProgressionResult SwitchPreset(string presetId)
        {
            return Commit(candidate => {
                if (ActiveAdventures != 0) return Result(ProgressionCode.Locked, "请先离开战斗再切换装备预设");
                foreach (var preset in candidate.presets)
                {
                    if (preset.id != presetId) continue;
                    try { catalog.ValidatePreset(candidate, preset); }
                    catch (ArgumentException ex) { return Result(ProgressionCode.InvalidSlot, ex.Message); }
                    candidate.activePresetId = presetId;
                    return Result(ProgressionCode.Ok, $"已切换 {preset.name}");
                }
                return Result(ProgressionCode.NotFound, "预设不存在");
            });
        }

        public ProgressionResult Craft(string recipeId, string requestId)
        {
            if (string.IsNullOrWhiteSpace(requestId)) return Result(ProgressionCode.InvalidSlot, "制作请求缺少请求号");
            return Commit(candidate => {
                var blocked = WorkshopGate(candidate, requestId);
                if (blocked != null) return blocked;
                var recipe = catalog.Recipe(recipeId);
                if (!recipe.repeatable && RecipeCrafted(candidate, recipeId))
                    return Result(ProgressionCode.AlreadyCrafted, "该图纸已经制作过");
                if (!catalog.HasBlueprint(candidate, recipe.unlockFlag))
                    return Result(ProgressionCode.Locked, "尚未解锁该配方");
                var payable = recipe.materialCosts;
                bool covered = ChapterActive
                    ? LegacyForge.TryQuote(candidate, catalog, recipe.id, out payable)
                    : HasMaterials(candidate, payable);
                if (!covered || candidate.gold < recipe.goldCost)
                    return Result(ProgressionCode.MaterialsInsufficient, "材料不足，未扣除任何资源");
                if (candidate.inventory.Count >= candidate.inventoryCapacity)
                    return Result(ProgressionCode.InventoryFull, "背包已满，未扣除任何资源");
                var definition = catalog.Item(recipe.outputItem);
                if (candidate.level < definition.requiredLevel)
                    return Result(ProgressionCode.LevelTooLow, $"需要 Lv.{definition.requiredLevel}");
                Consume(candidate, payable, recipe.goldCost);
                var item = CreateInstance(candidate, recipe.outputItem);
                candidate.recipes.Add(new RecipeMark { recipeId = recipe.id, outputInstanceId = item.instanceId });
                MarkWorkshop(candidate, requestId);
                return new ProgressionResult {
                    Ok = true, Code = ProgressionCode.Ok, Item = item,
                    Message = $"制作完成：{definition.name}"
                };
            });
        }

        public ProgressionResult Ascend(string instanceId, string stepId, string requestId)
        {
            if (string.IsNullOrWhiteSpace(requestId)) return Result(ProgressionCode.InvalidSlot, "升阶请求缺少请求号");
            return Commit(candidate => {
                var blocked = WorkshopGate(candidate, requestId);
                if (blocked != null) return blocked;
                var item = CombatBuildFactory.Find(candidate, instanceId);
                if (item == null) return Result(ProgressionCode.NotFound, "背包里没有这件装备");
                var step = catalog.Ascension(stepId);
                if (step.item != item.itemId) return Result(ProgressionCode.InvalidSlot, "装备与升阶工艺不符");
                if (step.fromRank != item.rank || step.toRank != item.rank + 1)
                    return Result(ProgressionCode.Locked, "前置阶数不符");
                if (candidate.level < step.requiredLevel)
                    return Result(ProgressionCode.LevelTooLow, $"需要 Lv.{step.requiredLevel}");
                if (!catalog.HasBlueprint(candidate, step.unlockFlag))
                    return Result(ProgressionCode.Locked, "尚未获得升阶图纸");
                if (!HasMaterials(candidate, step.materialCosts))
                    return Result(ProgressionCode.MaterialsInsufficient, "升阶材料不足");
                Consume(candidate, step.materialCosts, 0);
                item.rank = step.toRank;
                MarkWorkshop(candidate, requestId);
                return new ProgressionResult {
                    Ok = true, Code = ProgressionCode.Ok, Item = item, Message = $"升阶完成：{step.name}"
                };
            });
        }

        public void MaterialBudget(string itemId, out int reserved, out int available)
        {
            lock (this)
            {
                available = AvailableSurplus(Profile, itemId);
                reserved = MaterialCount(Profile, itemId) - available;
            }
        }

        // 仅章节模式预留强化共用的材料。旧楼层仍需强化 +1 才能进入第三层。
        private int AvailableSurplus(GameProfile profile, string itemId)
        {
            int stock = MaterialCount(profile, itemId);
            if (!ChapterActive || stock == 0 || !Array.Exists(catalog.Config.enhancements,
                row => Array.Exists(row.materialCosts, cost => cost.itemId == itemId))) return stock;
            foreach (var recipe in catalog.Config.recipes)
            {
                if (recipe.repeatable || RecipeCrafted(profile, recipe.id) ||
                    profile.inventory.Exists(item => item.itemId == recipe.outputItem)) continue;
                foreach (var cost in recipe.materialCosts)
                    if (cost.itemId == itemId) stock = Math.Max(0, stock - cost.quantity);
            }
            return stock;
        }

        private bool CanSpendSurplus(GameProfile profile, MaterialCostData[] costs)
        {
            foreach (var cost in costs)
                if (cost.quantity > AvailableSurplus(profile, cost.itemId)) return false;
            return true;
        }

        public ProgressionResult Enhance(string instanceId, long seed, string requestId)
        {
            if (string.IsNullOrWhiteSpace(requestId)) return Result(ProgressionCode.InvalidSlot, "强化请求缺少请求号");
            return Commit(candidate => {
                var blocked = WorkshopGate(candidate, requestId);
                if (blocked != null) return blocked;
                var item = CombatBuildFactory.Find(candidate, instanceId);
                if (item == null) return Result(ProgressionCode.NotFound, "装备不存在");
                var definition = catalog.Item(item.itemId);
                if (definition.kind != "equipment" || definition.slot != "weapon")
                    return Result(ProgressionCode.InvalidSlot, "只能强化武器");
                if (ChapterActive) return EnhanceWeapon(candidate, item, requestId);
                if (item.enhancement >= 3) return Result(ProgressionCode.MaxEnhancement, "武器已强化至 +3");
                EnhancementDefinition rule = catalog.Enhancement(item.enhancement);
                if (!HasMaterials(candidate, rule.materialCosts) || candidate.gold < rule.goldCost)
                    return Result(ProgressionCode.MaterialsInsufficient, "强化材料不足，装备与材料均未变化");
                if (!CanSpendSurplus(candidate, rule.materialCosts))
                    return Result(ProgressionCode.MaterialsInsufficient, "剩余材料已为工坊配方预留");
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
            if (ChapterActive) return Result(ProgressionCode.Locked, "已进入首章，请按章节节点结算");
            if (string.IsNullOrEmpty(requestId)) return Result(ProgressionCode.InvalidSlot, "首通结算缺少请求号");
            if (Processed(Profile, requestId)) return Result(ProgressionCode.DuplicateRequest, "重复结算已幂等忽略");
            string claimId = "floor:" + layer;
            if (Profile.claimedRewards.Contains(claimId) && !HasRepeatableDrops(layer))
                return Result(ProgressionCode.AlreadyClaimed, "该层首通奖励已经领取");
            return Commit(candidate => {
                if (ChapterActive) return Result(ProgressionCode.Locked, "已进入首章，请按章节节点结算");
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
            lock (this) return SaveCurrent(out message);
        }

        private bool SaveCurrent(out string message)
        {
            try
            {
                SaveCandidate(Profile.Clone());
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
            lock (this) return ResetProfile();
        }

        private ProgressionResult ResetProfile()
        {
            try
            {
                store.MoveToTrash();
                var fresh = NewProfile(Profile.classId);
                SaveCandidate(fresh);
                Profile = fresh;
                ChapterRequested = false;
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
                    bool mirror = store is ProfileStorage && candidate.market.Revision != Profile.market.Revision;
                    SaveCandidate(candidate);
                    Profile = candidate;
                    message = "";
                    // The primary is committed. Rotate this exact profile into the backup without
                    // replaying rewards. A competing writer cannot turn a paid receipt into a retry.
                    if (mirror && !SaveCurrent(out _)) message = "主档已保存，备份暂未同步";
                    return true;
                }
                catch (Exception exception)
                {
                    message = "原子结算未提交：" + exception.Message;
                    return false;
                }
            }
        }

        private void SaveCandidate(GameProfile candidate)
        {
            LegacyForge.Reconcile(candidate, catalog);
            // ProfileStorage 校验正式档/备份/临时档；其他 IProfileStore 也必须守住写入边界。
            if (!(store is ProfileStorage))
            {
                ProfileCodec.Validate(candidate);
                catalog.ValidateProgress(candidate);
            }
            store.Save(candidate);
        }

        private ProgressionResult Commit(Func<GameProfile, ProgressionResult> action)
        {
            lock (this) return CommitLocked(action);
        }

        private ProgressionResult CommitLocked(Func<GameProfile, ProgressionResult> action)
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
                SaveCandidate(candidate);
                Profile = candidate;
                return result;
            }
            catch (Exception exception)
            {
                return Result(ProgressionCode.SaveFailed, "原子结算未提交：" + exception.Message);
            }
        }

        // Shared weighted draw only. The legacy room and chapter own different guaranteed grants.
        internal static DropTableEntry PickDrop(IList<DropTableEntry> pool, long seed)
        {
            float total = 0;
            foreach (var row in pool) total += row.weight;
            ulong state = unchecked((ulong)seed);
            float roll = (float)(DeterministicRng.Next(ref state) % 1000000UL) / 1000000f * total;
            foreach (var row in pool)
            {
                if (roll < row.weight) return row;
                roll -= row.weight;
            }
            return pool[pool.Count - 1]; // Rounding at the upper bound still yields exactly one item.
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
            if (random.Count > 0) selected.Add(PickDrop(random, seed));
            long newEquipment = 0;
            foreach (var row in selected)
                if (row.entryKind == "item" && catalog.Item(row.entry).kind == "equipment")
                    newEquipment += row.quantity;
            if (newEquipment > 0 && newEquipment > candidate.inventoryCapacity - candidate.inventory.Count) return null;

            var summary = new RewardSummary { levelBefore = candidate.level };
            foreach (var row in selected)
            {
                if (row.entryKind == "xp") summary.experience += AddExperience(candidate, row.quantity);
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
            summary.levelAfter = candidate.level;
            return summary;
        }

        private bool HasRepeatableDrops(int layer)
        {
            foreach (var row in catalog.Config.dropTable ?? Array.Empty<DropTableEntry>())
                if (row.room == layer && !row.firstClearOnly) return true;
            return false;
        }

        // 仅对事务克隆结算；返回实际入账值，封顶溢出部分不显示为已获得。
        internal int AddExperience(GameProfile profile, int amount)
        {
            if (amount < 0) throw new ArgumentOutOfRangeException(nameof(amount));
            catalog.ValidateProgress(profile);
            int remaining = amount;
            while (remaining > 0 && profile.level < ProgressionCatalog.MaxLevel)
            {
                int needed = catalog.Level(profile.level).expToNext - profile.experience;
                if (remaining < needed)
                {
                    profile.experience += remaining;
                    return amount;
                }
                remaining -= needed;
                profile.experience = 0;
                profile.level++;
                RefreshUnlocks(profile);
            }
            return amount - remaining;
        }

        private void RefreshUnlocks(GameProfile profile)
        {
            foreach (string unlock in catalog.Level(profile.level).unlocks ?? Array.Empty<string>())
            {
                if (unlock.StartsWith("skill.", StringComparison.Ordinal))
                {
                    string skill = unlock.Substring("skill.".Length);
                    if (catalog.Config.Skill(skill).@class == profile.classId && !profile.unlockedSkills.Contains(skill))
                        profile.unlockedSkills.Add(skill);
                }
                else if (!profile.unlockedFeatures.Contains(unlock))
                    profile.unlockedFeatures.Add(unlock);
            }
        }

        private GameProfile NewProfile(string classId)
        {
            var profile = new GameProfile { classId = CharacterClassCatalog.Require(classId) };
            RefreshUnlocks(profile);
            var starter = CreateInstance(profile, CharacterClassCatalog.WeaponItemId(classId));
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
            if (costs == null || costs.Length == 0) return false;
            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (var cost in costs)
                if (cost.itemId == "bell_cord" || cost.quantity <= 0 || !seen.Add(cost.itemId) ||
                    MaterialCount(profile, cost.itemId) < cost.quantity) return false;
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
