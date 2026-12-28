using System;
using System.Collections.Generic;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace DnfPixel.Progression
{
    public static partial class ProfileCodec
    {
        public static string Encode(GameProfile profile)
        {
            Validate(profile);
            if (profile.weaponForge.origin == ForgeOrigin.Pending)
                throw new ArgumentException("请先完成旧炉迁移");
            return "{"
                + "\"classId\":" + SaveJson.Quote(profile.classId)
                + ",\"level\":" + SaveJson.Number(profile.level)
                + ",\"experience\":" + SaveJson.Number(profile.experience)
                + ",\"echo\":" + EncodeEcho(profile.echo)
                + ",\"market\":" + EncodeMarket(profile.market)
                + ",\"inventoryCapacity\":" + SaveJson.Number(profile.inventoryCapacity)
                + ",\"gold\":" + SaveJson.Number(profile.gold)
                + ",\"seed\":" + SaveJson.Number(profile.seed)
                + ",\"encounterCounter\":" + SaveJson.Number(profile.encounterCounter)
                + ",\"itemSequence\":" + SaveJson.Number(profile.itemSequence)
                + ",\"activePresetId\":" + SaveJson.Quote(profile.activePresetId)
                + ",\"skills\":" + Strings(profile.unlockedSkills)
                + profile.skillLoadout.EncodeField()
                + ",\"features\":" + Strings(profile.unlockedFeatures)
                + ",\"claimedRewards\":" + Strings(profile.claimedRewards)
                + ",\"processedRequests\":" + Strings(profile.processedRequestIds)
                + ",\"inventory\":" + Instances(profile.inventory, true)
                + ",\"materials\":" + Materials(profile.materials)
                + ",\"recipes\":" + Recipes(profile.recipes)
                + ",\"presets\":" + Presets(profile.presets, EquipmentPreset.Slots)
                + ",\"refining\":" + EncodeSeals(profile)
                + ",\"weaponForge\":" + Forge(profile.weaponForge)
                + ",\"world\":" + World(profile.world)
                + "}";
        }

        public static string EncodeLegacyV0(GameProfile profile)
        {
            if (profile == null) throw new ArgumentNullException(nameof(profile));
            return "{\"classId\":" + SaveJson.Quote(profile.classId)
                + ",\"level\":" + SaveJson.Number(profile.level)
                + ",\"experience\":" + SaveJson.Number(profile.experience)
                + ",\"skills\":" + Strings(profile.unlockedSkills)
                + ",\"backpack\":" + Instances(profile.inventory)
                + ",\"materials\":" + Materials(profile.materials) + "}";
        }

        public static string EncodeLegacyV1(GameProfile profile) => EncodeLegacy(profile, false);
        public static string EncodeLegacyV2(GameProfile profile) => EncodeLegacy(profile, true);

        // Fixture writers only. ProfileStorage emits the current version exclusively.
        private static string EncodeLegacy(GameProfile profile, bool includeWorld)
        {
            if (profile == null) throw new ArgumentNullException(nameof(profile));
            return "{"
                + "\"classId\":" + SaveJson.Quote(profile.classId)
                + ",\"level\":" + SaveJson.Number(profile.level)
                + ",\"experience\":" + SaveJson.Number(profile.experience)
                + ",\"gold\":" + SaveJson.Number(profile.gold)
                + ",\"seed\":" + SaveJson.Number(profile.seed)
                + ",\"encounterCounter\":" + SaveJson.Number(profile.encounterCounter)
                + ",\"itemSequence\":" + SaveJson.Number(profile.itemSequence)
                + ",\"activePresetId\":" + SaveJson.Quote(profile.activePresetId)
                + ",\"skills\":" + Strings(profile.unlockedSkills)
                + ",\"features\":" + Strings(profile.unlockedFeatures)
                + ",\"claimedRewards\":" + Strings(profile.claimedRewards)
                + ",\"processedRequests\":" + Strings(profile.processedRequestIds)
                + ",\"inventory\":" + Instances(profile.inventory)
                + ",\"materials\":" + Materials(profile.materials)
                + ",\"recipes\":" + Recipes(profile.recipes)
                + ",\"presets\":" + Presets(profile.presets, LegacySlots)
                + (includeWorld ? ",\"world\":" + World(profile.world) : "")
                + "}";
        }

        public static GameProfile Decode(string payload, int version)
        {
            if (version < 0 || version > SaveEnvelope.CurrentVersion)
                throw new ArgumentException($"Unsupported save version: {version}");
            var root = SaveJson.Parse(payload) as Dictionary<string, object>;
            if (root == null) throw new ArgumentException("Save payload must be an object");
            if (version == 0) return DecodeV0(root, LegacyForgeState(payload));

            var profile = new GameProfile {
                classId = ReadClass(root, version),
                level = RequiredInt(root, "level"),
                experience = RequiredInt(root, "experience"),
                gold = RequiredLong(root, "gold"),
                seed = RequiredLong(root, "seed"),
                encounterCounter = RequiredInt(root, "encounterCounter"),
                itemSequence = RequiredInt(root, "itemSequence"),
                activePresetId = RequiredString(root, "activePresetId"),
            };
            profile.unlockedSkills = RequiredStrings(root, "skills");
            if (version >= 2) profile.skillLoadout = SkillLoadout.Decode(root);
            if (version >= 5) profile.echo = RequiredEcho(root);
            profile.weaponForge = version < 4 ? LegacyForgeState(payload) : RequiredForge(root);
            profile.unlockedFeatures = RequiredStrings(root, "features");
            profile.claimedRewards = RequiredStrings(root, "claimedRewards");
            profile.processedRequestIds = RequiredStrings(root, "processedRequests");
            profile.inventory = RequiredItems(root, "inventory", version > 2);
            profile.inventoryCapacity = version <= 2 ? MigratedCapacity(root, profile.inventory.Count)
                : RequiredInt(root, "inventoryCapacity");
            profile.materials = RequiredMaterials(root, "materials");
            profile.recipes = RequiredRecipes(root, "recipes");
            profile.presets = RequiredPresets(root, "presets", version <= 2 ? LegacySlots : EquipmentPreset.Slots);
            if (version >= 2) profile.world = RequiredWorld(root, "world");
            if (version >= 5) DecodeSeals(profile, root);
            if (version < 6) MigrateLevels(profile);
            profile.market = version >= 7 ? RequiredMarket(root) : MarketBook.Start(profile);
            Validate(profile);
            return profile;
        }

        private static string ReadClass(Dictionary<string, object> root, int version) =>
            version < 6 && !root.ContainsKey("classId") ? CharacterClassCatalog.Swordsman
                : CharacterClassCatalog.Require(RequiredString(root, "classId"));

        private static int MigratedCapacity(Dictionary<string, object> root, int count)
        {
            // Released v0-v2 had a fixed limit of 20. Preserve a larger explicit test limit if present.
            int previous = root.ContainsKey("inventoryCapacity") ? RequiredInt(root, "inventoryCapacity") : 20;
            if (previous < 0) throw new ArgumentException("Invalid legacy capacity");
            return Math.Max(GameProfile.DefaultCapacity, Math.Max(previous, checked(count + 22)));
        }

        private static GameProfile DecodeV0(Dictionary<string, object> root, WeaponForgeState forge)
        {
            var profile = new GameProfile {
                weaponForge = forge,
                classId = ReadClass(root, 0),
                level = RequiredInt(root, "level"),
                experience = RequiredInt(root, "experience"),
            };
            profile.unlockedSkills = RequiredStrings(root, "skills");
            profile.inventory = RequiredItems(root, "backpack");
            profile.inventoryCapacity = MigratedCapacity(root, profile.inventory.Count);
            profile.materials = RequiredMaterials(root, "materials");
            var reserved = new HashSet<string>(StringComparer.Ordinal);
            foreach (var item in profile.inventory)
                if (!string.IsNullOrEmpty(item.instanceId)) reserved.Add(item.instanceId);
            int sequence = 0;
            foreach (var item in profile.inventory)
            {
                if (!string.IsNullOrEmpty(item.instanceId)) continue;
                do { item.instanceId = "migrated_" + (++sequence).ToString(CultureInfo.InvariantCulture); }
                while (!reserved.Add(item.instanceId));
            }
            profile.itemSequence = sequence;
            string weapon = null;
            foreach (var item in profile.inventory)
                if (item.itemId == CharacterClassCatalog.WeaponItemId(profile.classId)) { weapon = item.instanceId; break; }
            profile.presets.Add(new EquipmentPreset { id = "build_a", name = "预设 A", weapon = weapon });
            profile.presets.Add(new EquipmentPreset { id = "build_b", name = "预设 B", weapon = weapon });
            MigrateLevels(profile);
            Validate(profile);
            return profile;
        }

        public static void Validate(GameProfile profile)
        {
            if (profile == null) throw new ArgumentException("Profile is null");
            CharacterClassCatalog.Require(profile.classId);
            if (profile.level < 1 || profile.level > ProgressionCatalog.MaxLevel)
                throw new ArgumentException("Level out of range");
            if (profile.experience < 0) throw new ArgumentException("Experience cannot be negative");
            if (profile.level == ProgressionCatalog.MaxLevel && profile.experience != 0)
                throw new ArgumentException("Experience must be zero at max level");
            if (profile.inventoryCapacity < GameProfile.DefaultCapacity)
                throw new ArgumentException("Invalid inventory capacity");
            if (profile.gold < 0 || profile.itemSequence < 0 || profile.encounterCounter < 0)
                throw new ArgumentException("Negative profile counter");
            if (profile.unlockedSkills == null || profile.unlockedFeatures == null ||
                profile.inventory == null || profile.materials == null || profile.recipes == null ||
                profile.claimedRewards == null || profile.processedRequestIds == null || profile.presets == null ||
                profile.world == null)
                throw new ArgumentException("Missing profile collection");
            Unique(profile.unlockedSkills, "skill");
            if (profile.skillLoadout == null) throw new ArgumentException("Missing skill loadout");
            profile.skillLoadout.Validate(profile.unlockedSkills.Contains);
            Unique(profile.unlockedFeatures, "feature");
            DigitStyles.Validate(profile);
            Unique(profile.claimedRewards, "claimed reward");
            Unique(profile.processedRequestIds, "request");
            var itemIds = new HashSet<string>(StringComparer.Ordinal);
            foreach (var item in profile.inventory)
            {
                if (item == null || string.IsNullOrEmpty(item.instanceId) || string.IsNullOrEmpty(item.itemId))
                    throw new ArgumentException("Invalid item instance");
                if (!itemIds.Add(item.instanceId)) throw new ArgumentException("Duplicate item instance");
                if (CharacterClassCatalog.ForClass(profile.classId, item.itemId) != item.itemId)
                    throw new ArgumentException("武器与角色职业不符：" + item.itemId);
                if (item.rank < 0 || item.rank > 2) throw new ArgumentException("Rank out of range");
                if (item.enhancement < 0 || item.enhancement > 3) throw new ArgumentException("Enhancement out of range");
            }
            var materialIds = new HashSet<string>(StringComparer.Ordinal);
            foreach (var material in profile.materials)
            {
                if (material == null || string.IsNullOrEmpty(material.itemId) || material.quantity <= 0 ||
                    !materialIds.Add(material.itemId)) throw new ArgumentException("Invalid material stack");
            }
            var recipeIds = new HashSet<string>(StringComparer.Ordinal);
            foreach (var recipe in profile.recipes)
                if (recipe == null || string.IsNullOrEmpty(recipe.recipeId) || !recipeIds.Add(recipe.recipeId))
                    throw new ArgumentException("Invalid recipe mark");
            var presetIds = new HashSet<string>(StringComparer.Ordinal);
            foreach (var preset in profile.presets)
            {
                if (preset == null || string.IsNullOrEmpty(preset.id) || !presetIds.Add(preset.id))
                    throw new ArgumentException("Invalid equipment preset");
                var equipped = new HashSet<string>(StringComparer.Ordinal);
                foreach (string slot in EquipmentPreset.Slots)
                {
                    string id = preset.Get(slot);
                    if (string.IsNullOrEmpty(id)) continue;
                    if (!itemIds.Contains(id)) throw new ArgumentException("Unknown preset instance: " + id);
                    if (!equipped.Add(id)) throw new ArgumentException("Duplicate instance in preset: " + preset.id);
                }
            }
            if (!presetIds.Contains(profile.activePresetId)) throw new ArgumentException("Active preset is missing");
            if (profile.echo == null) throw new ArgumentException("Missing echo ledger");
            profile.echo.Validate(profile);
            if (profile.market == null) throw new ArgumentException("Missing market ledger");
            profile.market.Validate(profile);
            ValidateWorld(profile.world);
            Refining.Validate(profile);
            if (profile.weaponForge == null) throw new ArgumentException("Missing weapon forge");
            profile.weaponForge.Validate(profile);
            Unique(profile.weaponForge.requests, "forge request");
        }

        private static void ValidateWorld(WorldState world)
        {
            if (world.landmarkChoice != "unselected" && world.landmarkChoice != "bridge" &&
                world.landmarkChoice != "clock")
                throw new ArgumentException("Invalid landmark choice");
            if (string.IsNullOrEmpty(world.questStage)) throw new ArgumentException("Missing quest stage");
            if (world.worldFlags == null || world.openedRoutes == null || world.teleports == null ||
                world.discoveredEvents == null || world.claimedWorldRewards == null ||
                world.facilities == null) throw new ArgumentException("Missing world collection");
            Unique(world.worldFlags, "world flag");
            Unique(world.openedRoutes, "opened route");
            Unique(world.teleports, "teleport");
            Unique(world.discoveredEvents, "discovered event");
            Unique(world.claimedWorldRewards, "world reward");
            var facilityIds = new HashSet<string>(StringComparer.Ordinal);
            foreach (var facility in world.facilities)
            {
                if (facility == null || string.IsNullOrEmpty(facility.id) ||
                    string.IsNullOrEmpty(facility.state) || !facilityIds.Add(facility.id))
                    throw new ArgumentException("Invalid facility state");
            }
        }

        private static void Unique(List<string> values, string label)
        {
            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (var value in values)
                if (string.IsNullOrEmpty(value) || !seen.Add(value)) throw new ArgumentException($"Invalid {label}");
        }

        private static string Strings(List<string> values)
        {
            var parts = new List<string>();
            foreach (var value in values) parts.Add(SaveJson.Quote(value));
            return "[" + string.Join(",", parts) + "]";
        }

        private static string Instances(List<ItemInstance> items, bool includeRank = false)
        {
            var parts = new List<string>();
            foreach (var item in items)
                parts.Add("{\"instanceId\":" + SaveJson.Quote(item.instanceId)
                    + ",\"itemId\":" + SaveJson.Quote(item.itemId)
                    + ",\"enhancement\":" + SaveJson.Number(item.enhancement)
                    + (includeRank ? ",\"rank\":" + SaveJson.Number(item.rank) : "") + "}");
            return "[" + string.Join(",", parts) + "]";
        }

        private static string Materials(List<MaterialStack> materials)
        {
            var parts = new List<string>();
            foreach (var item in materials)
                parts.Add("{\"itemId\":" + SaveJson.Quote(item.itemId)
                    + ",\"quantity\":" + SaveJson.Number(item.quantity) + "}");
            return "[" + string.Join(",", parts) + "]";
        }

        private static string Recipes(List<RecipeMark> recipes)
        {
            var parts = new List<string>();
            foreach (var item in recipes)
                parts.Add("{\"recipeId\":" + SaveJson.Quote(item.recipeId)
                    + ",\"outputInstanceId\":" + SaveJson.Quote(item.outputInstanceId) + "}");
            return "[" + string.Join(",", parts) + "]";
        }

        private static readonly string[] LegacySlots = { "weapon", "top", "boots", "accessory" };

        private static string Presets(List<EquipmentPreset> presets, IReadOnlyList<string> slots)
        {
            var parts = new List<string>();
            foreach (var item in presets)
            {
                var fields = new List<string> {
                    "\"id\":" + SaveJson.Quote(item.id), "\"name\":" + SaveJson.Quote(item.name)
                };
                foreach (string slot in slots) fields.Add(SaveJson.Quote(slot) + ":" + SaveJson.Quote(item.Get(slot)));
                parts.Add("{" + string.Join(",", fields) + "}");
            }
            return "[" + string.Join(",", parts) + "]";
        }

        private static string Forge(WeaponForgeState f) =>
            "{\"level\":" + SaveJson.Number(f.level)
            + ",\"guaranteed\":" + (f.guaranteed ? "true" : "false")
            + ",\"salt\":" + SaveJson.Number(f.salt)
            + ",\"requests\":" + Strings(f.requests)
            + ",\"origin\":" + SaveJson.Number((int)f.origin)
            + ",\"ore\":" + SaveJson.Number(f.ore)
            + ",\"wood\":" + SaveJson.Number(f.wood)
            + ",\"shard\":" + SaveJson.Number(f.shard) + "}";

        private static WeaponForgeState LegacyForgeState(string payload)
        {
            // Reopening the same source (including failed migration retries) cannot reroll a forge.
            using (var sha = SHA256.Create())
                return new WeaponForgeState { origin = ForgeOrigin.Pending,
                    salt = BitConverter.ToInt64(sha.ComputeHash(Encoding.UTF8.GetBytes(payload)), 0) };
        }

        private static WeaponForgeState RequiredForge(Dictionary<string, object> root)
        {
            var row = Object(Required(root, "weaponForge"), "weaponForge");
            var origin = (ForgeOrigin)RequiredInt(row, "origin");
            if (origin == ForgeOrigin.Pending || !(Required(row, "guaranteed") is bool guaranteed))
                throw new ArgumentException("Invalid forge state");
            return new WeaponForgeState {
                level = RequiredInt(row, "level"), guaranteed = guaranteed,
                salt = RequiredLong(row, "salt"), requests = RequiredStrings(row, "requests"),
                origin = origin, ore = RequiredInt(row, "ore"), wood = RequiredInt(row, "wood"),
                shard = RequiredInt(row, "shard")
            };
        }

        private static string World(WorldState world)
        {
            var facilities = new List<string>();
            foreach (var item in world.facilities)
                facilities.Add("{\"id\":" + SaveJson.Quote(item.id)
                    + ",\"state\":" + SaveJson.Quote(item.state) + "}");
            return "{\"landmarkChoice\":" + SaveJson.Quote(world.landmarkChoice)
                + ",\"questStage\":" + SaveJson.Quote(world.questStage)
                + ",\"worldFlags\":" + Strings(world.worldFlags)
                + ",\"openedRoutes\":" + Strings(world.openedRoutes)
                + ",\"teleports\":" + Strings(world.teleports)
                + ",\"discoveredEvents\":" + Strings(world.discoveredEvents)
                + ",\"claimedWorldRewards\":" + Strings(world.claimedWorldRewards)
                + ",\"facilities\":[" + string.Join(",", facilities) + "]}";
        }

        private static Dictionary<string, object> Object(object value, string name)
        {
            var result = value as Dictionary<string, object>;
            if (result == null) throw new ArgumentException($"Field {name} must be an object");
            return result;
        }

        private static List<object> Array(Dictionary<string, object> root, string name)
        {
            object value;
            if (!root.TryGetValue(name, out value) || !(value is List<object>))
                throw new ArgumentException($"Missing array field: {name}");
            return (List<object>)value;
        }

        private static object Required(Dictionary<string, object> root, string name)
        {
            object value;
            if (!root.TryGetValue(name, out value)) throw new ArgumentException($"Missing field: {name}");
            return value;
        }

        private static string RequiredString(Dictionary<string, object> root, string name)
        {
            var value = Required(root, name) as string;
            if (value == null) throw new ArgumentException($"Field {name} must be a string");
            return value;
        }

        private static int RequiredInt(Dictionary<string, object> root, string name) =>
            checked((int)RequiredLong(root, name));

        private static long RequiredLong(Dictionary<string, object> root, string name)
        {
            object value = Required(root, name);
            if (!(value is long))
                throw new ArgumentException($"Field {name} must be an integer");
            return (long)value;
        }

        private static List<string> RequiredStrings(Dictionary<string, object> root, string name)
        {
            var result = new List<string>();
            foreach (var value in Array(root, name))
                if (!(value is string)) throw new ArgumentException($"Field {name} must contain strings");
                else result.Add((string)value);
            return result;
        }

        private static List<ItemInstance> RequiredItems(Dictionary<string, object> root, string name,
            bool requireRank = false)
        {
            var result = new List<ItemInstance>();
            foreach (var value in Array(root, name))
            {
                var row = Object(value, name);
                object id;
                row.TryGetValue("instanceId", out id);
                result.Add(new ItemInstance {
                    instanceId = id as string,
                    itemId = RequiredString(row, "itemId"),
                    enhancement = RequiredInt(row, "enhancement"),
                    rank = requireRank || row.ContainsKey("rank") ? RequiredInt(row, "rank") : 0,
                });
            }
            return result;
        }

        private static List<MaterialStack> RequiredMaterials(Dictionary<string, object> root, string name)
        {
            var result = new List<MaterialStack>();
            foreach (var value in Array(root, name))
            {
                var row = Object(value, name);
                result.Add(new MaterialStack {
                    itemId = RequiredString(row, "itemId"),
                    quantity = RequiredInt(row, "quantity"),
                });
            }
            return result;
        }

        private static List<RecipeMark> RequiredRecipes(Dictionary<string, object> root, string name)
        {
            var result = new List<RecipeMark>();
            foreach (var value in Array(root, name))
            {
                var row = Object(value, name);
                result.Add(new RecipeMark {
                    recipeId = RequiredString(row, "recipeId"),
                    outputInstanceId = RequiredString(row, "outputInstanceId"),
                });
            }
            return result;
        }

        private static List<EquipmentPreset> RequiredPresets(Dictionary<string, object> root, string name,
            IReadOnlyList<string> slots)
        {
            var result = new List<EquipmentPreset>();
            foreach (var value in Array(root, name))
            {
                var row = Object(value, name);
                if (row.Count != slots.Count + 2) throw new ArgumentException("Unexpected preset fields");
                var preset = new EquipmentPreset { id = RequiredString(row, "id"), name = RequiredString(row, "name") };
                foreach (string slot in slots) preset.Set(slot, RequiredString(row, slot));
                result.Add(preset);
            }
            return result;
        }

        private static WorldState RequiredWorld(Dictionary<string, object> root, string name)
        {
            var row = Object(Required(root, name), name);
            var result = new WorldState {
                landmarkChoice = RequiredString(row, "landmarkChoice"),
                questStage = RequiredString(row, "questStage"),
                worldFlags = RequiredStrings(row, "worldFlags"),
                openedRoutes = RequiredStrings(row, "openedRoutes"),
                teleports = RequiredStrings(row, "teleports"),
                discoveredEvents = RequiredStrings(row, "discoveredEvents"),
                claimedWorldRewards = RequiredStrings(row, "claimedWorldRewards"),
            };
            foreach (var value in Array(row, "facilities"))
            {
                var facility = Object(value, "facility");
                result.facilities.Add(new FacilityState {
                    id = RequiredString(facility, "id"),
                    state = RequiredString(facility, "state"),
                });
            }
            return result;
        }
    }

    public static class SaveEnvelope
    {
        public const int CurrentVersion = 7;
        public const string Format = "dnf_pixel_save";

        public static string Create(string payload, int version)
        {
            if (payload == null) throw new ArgumentNullException(nameof(payload));
            return "{\"format\":" + SaveJson.Quote(Format)
                + ",\"version\":" + SaveJson.Number(version)
                + ",\"checksum\":" + SaveJson.Quote(Checksum(payload))
                + ",\"payload\":" + SaveJson.Quote(payload) + "}";
        }

        public static GameProfile Decode(string text, out int version, out string payload)
        {
            var root = SaveJson.Parse(text) as Dictionary<string, object>;
            if (root == null) throw new ArgumentException("Save envelope must be an object");
            object format, versionValue, checksumValue, payloadValue;
            if (!root.TryGetValue("format", out format) || !(format is string) || (string)format != Format)
                throw new ArgumentException("Unknown save format");
            if (!root.TryGetValue("version", out versionValue) || !(versionValue is long))
                throw new ArgumentException("Missing save version");
            version = (long)versionValue > int.MaxValue ? int.MaxValue : checked((int)(long)versionValue);
            if (version > CurrentVersion) throw new ArgumentException("Save version is newer than this build");
            if (!root.TryGetValue("checksum", out checksumValue) || !(checksumValue is string))
                throw new ArgumentException("Missing save checksum");
            if (!root.TryGetValue("payload", out payloadValue) || !(payloadValue is string))
                throw new ArgumentException("Missing save payload");
            payload = (string)payloadValue;
            string expected = Checksum(payload);
            if (!string.Equals(expected, (string)checksumValue, StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("Save checksum does not match payload");
            return ProfileCodec.Decode(payload, version);
        }

        private static string Checksum(string payload)
        {
            using (var sha = SHA256.Create())
            {
                byte[] hash = sha.ComputeHash(Encoding.UTF8.GetBytes(payload));
                return BitConverter.ToString(hash).Replace("-", "").ToLowerInvariant();
            }
        }
    }
}
