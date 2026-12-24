using System;
using System.Collections.Generic;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace DnfPixel.Progression
{
    public static class ProfileCodec
    {
        public static string Encode(GameProfile profile)
        {
            Validate(profile);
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
                + ",\"presets\":" + Presets(profile.presets)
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

        public static string EncodeLegacyV1(GameProfile profile)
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
                + ",\"presets\":" + Presets(profile.presets)
                + "}";
        }

        public static GameProfile Decode(string payload, int version)
        {
            if (version != 0 && version != 1 && version != 2)
                throw new ArgumentException($"Unsupported save version: {version}");
            var root = SaveJson.Parse(payload) as Dictionary<string, object>;
            if (root == null) throw new ArgumentException("Save payload must be an object");
            if (version == 0) return DecodeV0(root);

            var profile = new GameProfile {
                classId = RequiredString(root, "classId"),
                level = RequiredInt(root, "level"),
                experience = RequiredInt(root, "experience"),
                gold = RequiredLong(root, "gold"),
                seed = RequiredLong(root, "seed"),
                encounterCounter = RequiredInt(root, "encounterCounter"),
                itemSequence = RequiredInt(root, "itemSequence"),
                activePresetId = RequiredString(root, "activePresetId"),
            };
            profile.unlockedSkills = RequiredStrings(root, "skills");
            profile.unlockedFeatures = RequiredStrings(root, "features");
            profile.claimedRewards = RequiredStrings(root, "claimedRewards");
            profile.processedRequestIds = RequiredStrings(root, "processedRequests");
            profile.inventory = RequiredItems(root, "inventory");
            profile.materials = RequiredMaterials(root, "materials");
            profile.recipes = RequiredRecipes(root, "recipes");
            profile.presets = RequiredPresets(root, "presets");
            if (version >= 2) profile.world = RequiredWorld(root, "world");
            Validate(profile);
            return profile;
        }

        private static GameProfile DecodeV0(Dictionary<string, object> root)
        {
            var profile = new GameProfile {
                classId = RequiredString(root, "classId"),
                level = RequiredInt(root, "level"),
                experience = RequiredInt(root, "experience"),
            };
            profile.unlockedSkills = RequiredStrings(root, "skills");
            profile.inventory = RequiredItems(root, "backpack");
            profile.materials = RequiredMaterials(root, "materials");
            int sequence = 0;
            foreach (var item in profile.inventory)
            {
                if (string.IsNullOrEmpty(item.instanceId)) item.instanceId = "migrated_" + (++sequence);
                if (sequence > 0) profile.itemSequence = Math.Max(profile.itemSequence, sequence);
            }
            string weapon = null;
            foreach (var item in profile.inventory)
                if (item.itemId == "worn_sword") { weapon = item.instanceId; break; }
            profile.presets.Add(new EquipmentPreset { id = "build_a", name = "预设 A", weapon = weapon });
            profile.presets.Add(new EquipmentPreset { id = "build_b", name = "预设 B", weapon = weapon });
            Validate(profile);
            return profile;
        }

        public static void Validate(GameProfile profile)
        {
            if (profile == null) throw new ArgumentException("Profile is null");
            if (string.IsNullOrEmpty(profile.classId)) throw new ArgumentException("Missing classId");
            if (profile.level < 1 || profile.level > 10) throw new ArgumentException("Level out of range");
            if (profile.experience < 0) throw new ArgumentException("Experience cannot be negative");
            if (profile.gold < 0 || profile.itemSequence < 0 || profile.encounterCounter < 0)
                throw new ArgumentException("Negative profile counter");
            if (profile.unlockedSkills == null || profile.unlockedFeatures == null ||
                profile.inventory == null || profile.materials == null || profile.recipes == null ||
                profile.claimedRewards == null || profile.processedRequestIds == null || profile.presets == null ||
                profile.world == null)
                throw new ArgumentException("Missing profile collection");
            Unique(profile.unlockedSkills, "skill");
            Unique(profile.unlockedFeatures, "feature");
            Unique(profile.claimedRewards, "claimed reward");
            Unique(profile.processedRequestIds, "request");
            var itemIds = new HashSet<string>(StringComparer.Ordinal);
            foreach (var item in profile.inventory)
            {
                if (item == null || string.IsNullOrEmpty(item.instanceId) || string.IsNullOrEmpty(item.itemId))
                    throw new ArgumentException("Invalid item instance");
                if (!itemIds.Add(item.instanceId)) throw new ArgumentException("Duplicate item instance");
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
                if (preset == null || string.IsNullOrEmpty(preset.id) || !presetIds.Add(preset.id))
                    throw new ArgumentException("Invalid equipment preset");
            if (!presetIds.Contains(profile.activePresetId)) throw new ArgumentException("Active preset is missing");
            ValidateWorld(profile.world);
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

        private static string Instances(List<ItemInstance> items)
        {
            var parts = new List<string>();
            foreach (var item in items)
                parts.Add("{\"instanceId\":" + SaveJson.Quote(item.instanceId)
                    + ",\"itemId\":" + SaveJson.Quote(item.itemId)
                    + ",\"enhancement\":" + SaveJson.Number(item.enhancement) + "}");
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

        private static string Presets(List<EquipmentPreset> presets)
        {
            var parts = new List<string>();
            foreach (var item in presets)
                parts.Add("{\"id\":" + SaveJson.Quote(item.id)
                    + ",\"name\":" + SaveJson.Quote(item.name)
                    + ",\"weapon\":" + SaveJson.Quote(item.weapon)
                    + ",\"top\":" + SaveJson.Quote(item.top)
                    + ",\"boots\":" + SaveJson.Quote(item.boots)
                    + ",\"accessory\":" + SaveJson.Quote(item.accessory) + "}");
            return "[" + string.Join(",", parts) + "]";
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
            if (!(value is double) || Math.Floor((double)value) != (double)value)
                throw new ArgumentException($"Field {name} must be an integer");
            return checked((long)(double)value);
        }

        private static List<string> RequiredStrings(Dictionary<string, object> root, string name)
        {
            var result = new List<string>();
            foreach (var value in Array(root, name))
                if (!(value is string)) throw new ArgumentException($"Field {name} must contain strings");
                else result.Add((string)value);
            return result;
        }

        private static List<ItemInstance> RequiredItems(Dictionary<string, object> root, string name)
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

        private static List<EquipmentPreset> RequiredPresets(Dictionary<string, object> root, string name)
        {
            var result = new List<EquipmentPreset>();
            foreach (var value in Array(root, name))
            {
                var row = Object(value, name);
                result.Add(new EquipmentPreset {
                    id = RequiredString(row, "id"), name = RequiredString(row, "name"),
                    weapon = RequiredString(row, "weapon"), top = RequiredString(row, "top"),
                    boots = RequiredString(row, "boots"), accessory = RequiredString(row, "accessory"),
                });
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
        public const int CurrentVersion = 2;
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
            if (!root.TryGetValue("version", out versionValue) || !(versionValue is double) ||
                Math.Floor((double)versionValue) != (double)versionValue)
                throw new ArgumentException("Missing save version");
            if (!root.TryGetValue("checksum", out checksumValue) || !(checksumValue is string))
                throw new ArgumentException("Missing save checksum");
            if (!root.TryGetValue("payload", out payloadValue) || !(payloadValue is string))
                throw new ArgumentException("Missing save payload");
            version = checked((int)(double)versionValue);
            payload = (string)payloadValue;
            string expected = Checksum(payload);
            if (!string.Equals(expected, (string)checksumValue, StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("Save checksum does not match payload");
            if (version > CurrentVersion) throw new ArgumentException("Save version is newer than this build");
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
