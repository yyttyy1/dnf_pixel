using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using DnfPixel.Adventure;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    // A bounded admission description, never a save file. No prices, stats, identity, seed,
    // key bindings, materials, settlement history or world state outside the unlock proofs.
    internal static class RaidBuildWire
    {
        internal const int Limit = 10000;
        const byte Format = 1;
        static readonly Encoding Utf8 = new UTF8Encoding(false, true);

        static void WriteList(BinaryWriter writer, IEnumerable<string> values)
        {
            var rows = values.OrderBy(v => v, StringComparer.Ordinal).ToArray();
            writer.Write(checked((byte)rows.Length));
            foreach (string value in rows) writer.Write(value);
        }

        static List<string> ReadList(BinaryReader reader)
        {
            int count = reader.ReadByte();
            var rows = new List<string>(count);
            for (int i = 0; i < count; i++) rows.Add(reader.ReadString());
            return rows;
        }

        static bool Feature(string id) => id.StartsWith("equipment.", StringComparison.Ordinal);

        internal static string Pack(GameProfile profile)
        {
            ProfileCodec.Validate(profile);
            if (profile.weaponForge.origin == ForgeOrigin.Pending || profile.echo.Pending != null)
                throw new ArgumentException("请先回镇处理尚未完成的结算");
            var trial = CampaignTables.Rules[0];
            using var stream = new MemoryStream();
            using var w = new BinaryWriter(stream, Utf8, true);
            w.Write(Format);
            w.Write(profile.classId);
            w.Write(profile.level);
            w.Write(profile.activePresetId);
            w.Write(profile.weaponForge.level);
            w.Write((int)profile.refining);
            WriteList(w, profile.unlockedSkills);
            w.Write(profile.skillLoadout.EncodeField());
            WriteList(w, profile.unlockedFeatures.Where(Feature));
            WriteList(w, profile.world.worldFlags.Where(f => f == ProgressionService.ChapterFlag ||
                f.StartsWith("clear:C", StringComparison.Ordinal)));
            WriteList(w, profile.claimedRewards.Where(id => id == trial.CloseReward || id == trial.ClearReward ||
                Refining.Plans.Any(r => r.Reward == id)));

            // Keep every referenced instance, including dormant reverse faces, but no spare bag.
            w.Write(profile.echo.Wins);
            w.Write(profile.echo.Rewarded);
            WriteList(w, profile.echo.Found);
            WriteList(w, profile.echo.Bought);
            var keep = new HashSet<string>(StringComparer.Ordinal);
            w.Write(checked((byte)profile.presets.Count));
            foreach (var preset in profile.presets.OrderBy(x => x.id, StringComparer.Ordinal))
            {
                w.Write(preset.id);
                w.Write((int)preset.frontSeal);
                w.Write((int)preset.backSeal);
                foreach (var slot in EquipmentPreset.Slots)
                {
                    string instance = preset.Get(slot) ?? "";
                    w.Write(instance);
                    if (instance.Length != 0) keep.Add(instance);
                }
                profile.echo.Faces.TryGetValue(preset.id, out var faces);
                WriteList(w, faces ?? Enumerable.Empty<string>());
                if (faces != null)
                    foreach (var item in faces)
                        keep.Add(profile.inventory.Where(i => i.itemId == item)
                            .OrderBy(i => i.instanceId, StringComparer.Ordinal).First().instanceId);
            }
            w.Write(checked((byte)keep.Count));
            foreach (var id in keep.OrderBy(x => x, StringComparer.Ordinal))
            {
                var item = CombatBuildFactory.Find(profile, id);
                w.Write(id);
                w.Write(item.itemId);
                w.Write(item.rank);
                w.Write(item.enhancement);
            }
            w.Flush();
            string wire = Convert.ToBase64String(stream.ToArray());
            if (wire.Length > Limit) throw new ArgumentException("构筑数据超长");
            return wire;
        }

        internal static GameProfile Read(string wire)
        {
            if (string.IsNullOrEmpty(wire) || wire.Length > Limit) throw new ArgumentException("构筑长度无效");
            using var stream = new MemoryStream(Convert.FromBase64String(wire), false);
            using var r = new BinaryReader(stream, Utf8);
            if (r.ReadByte() != Format) throw new ArgumentException("构筑格式版本不一致");
            var p = new GameProfile { classId = r.ReadString(), level = r.ReadInt32(), activePresetId = r.ReadString() };
            p.weaponForge.level = r.ReadInt32();
            p.refining = (ForgeSeal)r.ReadInt32();
            p.unlockedSkills = ReadList(r);
            string bindings = r.ReadString();
            if (bindings != "")
            {
                if (!bindings.StartsWith(",\"skillLoadout\":", StringComparison.Ordinal))
                    throw new ArgumentException("技能栏格式不符");
                var root = SaveJson.Parse("{" + bindings.Substring(1) + "}") as Dictionary<string, object>;
                p.skillLoadout = SkillLoadout.Decode(root);
            }
            p.unlockedFeatures = ReadList(r);
            p.world.worldFlags = ReadList(r);
            p.claimedRewards = ReadList(r);
            p.echo.Wins = r.ReadInt64();
            p.echo.Rewarded = r.ReadInt64();
            p.echo.Found = ReadList(r);
            p.echo.Bought = ReadList(r);
            int count = r.ReadByte();
            if (count != FixedOutfit.Plans.Count) throw new ArgumentException("预设数量不符");
            for (int n = 0; n < count; n++)
            {
                var preset = new EquipmentPreset { id = r.ReadString(), frontSeal = (ForgeSeal)r.ReadInt32(),
                    backSeal = (ForgeSeal)r.ReadInt32() };
                if (!FixedOutfit.Plans.Any(plan => plan.Id == preset.id)) throw new ArgumentException("未知预设");
                foreach (var slot in EquipmentPreset.Slots) preset.Set(slot, r.ReadString());
                var faces = ReadList(r);
                if (faces.Count != 0) p.echo.Faces.Add(preset.id, faces);
                p.presets.Add(preset);
            }
            int items = r.ReadByte();
            for (int n = 0; n < items; n++) p.inventory.Add(new ItemInstance {
                instanceId = r.ReadString(), itemId = r.ReadString(), rank = r.ReadInt32(), enhancement = r.ReadInt32() });
            // Pack reuses the save rules for both sides. Canonical order also rejects trailing
            // fields, unreferenced instances and alternate encodings of a previously locked build.
            if (stream.Position != stream.Length || Pack(p) != wire) throw new ArgumentException("构筑内容不完整或含额外字段");
            return p;
        }
    }
}
