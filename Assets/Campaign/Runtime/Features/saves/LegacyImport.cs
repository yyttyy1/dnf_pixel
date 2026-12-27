using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using DnfPixel.Progression;
using M4.Integration;

namespace DnfPixel.Adventure
{
    // Inspect only the chosen file. Never run ProfileStorage.Load against a source:
    // fallback to a sibling backup, or a fresh character, would import the wrong save.
    internal sealed class LegacyImport
    {
        const int Limit = 1024 * 1024;
        readonly ProgressionCatalog catalog;
        readonly string path, snapshot, migrated;
        internal readonly GameProfile Before, After;

        sealed class PreviewStore : IProfileStore
        {
            public GameProfile State;
            public string Description => "旧档预览";
            public ProfileLoad Load() => new ProfileLoad { Profile = State.Clone(), Status = ProfileLoadStatus.Current };
            public void Save(GameProfile value) => State = value.Clone();
            public void MoveToTrash() => throw new NotSupportedException();
        }

        internal LegacyImport(string raw, ProgressionCatalog levels)
        {
            catalog = levels;
            string input = (raw ?? "").Trim().Trim('"');
            if (input.Length < 4 || input[1] != ':' || (input[2] != '\\' && input[2] != '/') ||
                input.IndexOf(':', 2) >= 0 || !char.IsLetter(input[0]))
                throw new InvalidOperationException("请粘贴本机文件的完整路径，包含盘符和文件名。");
            path = Path.GetFullPath(input);
            if (!path.EndsWith(".json", StringComparison.OrdinalIgnoreCase) &&
                !path.EndsWith(".json.bak", StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("请选择旧版 .json 存档，或明确指定 .json.bak 备份。");
            snapshot = Read();
            CheckDepth(snapshot);
            var envelope = SaveJson.Parse(snapshot) as Dictionary<string, object>;
            if (envelope == null || !envelope.TryGetValue("version", out var version) || !(version is long n) || n != 2)
                throw new InvalidOperationException("这里只接受暮铃镇旧版 v2 存档。当前版本的剑士请从名册切换。");
            if (!envelope.TryGetValue("payload", out var content) || !(content is string payload))
                throw new InvalidDataException();
            CheckDepth(payload);
            Before = SaveEnvelope.Decode(snapshot, out _, out _);
            if (Before.classId != "swordsman" || Before.level > 10 || Before.inventory.Count > 20 ||
                Before.world.worldFlags.Contains(ProgressionService.ChapterFlag))
                throw new InvalidOperationException("这不是受支持的旧版剑士进度。");
            var candidate = Before.Clone();
            catalog.BackfillLegacySlots(candidate);
            catalog.ValidateProgress(candidate);
            foreach (var item in candidate.inventory) catalog.Item(item.itemId);
            foreach (var material in candidate.materials) catalog.Item(material.itemId);
            var store = new PreviewStore { State = candidate };
            var service = new ProgressionService(catalog.Config, store);
            var ledger = CampaignTables.Ledger.Where(x => x.RewardId.StartsWith("c1_", StringComparison.Ordinal)).ToArray();
            service.RequireChapter();
            if (!LegacyBridge.Prepare(service, ledger, out _))
                throw new InvalidOperationException("首章记录不完整，无法安全继承，请检查原档或选择备份。");
            After = store.State;
            catalog.ValidateProgress(After);
            migrated = ProfileCodec.Encode(After);
        }

        static void CheckDepth(string json)
        {
            // SaveJson is recursive; bound both the envelope and its escaped payload before parsing.
            bool quoted = false;
            int depth = 0;
            for (int i = 0; i < json.Length; i++)
            {
                char c = json[i];
                if (quoted && c == '\\') { i++; continue; }
                if (c == '"') quoted = !quoted;
                if (quoted) continue;
                if ((c == '{' || c == '[') && ++depth > 32) throw new InvalidDataException();
                if (c == '}' || c == ']') depth--;
            }
        }

        string Read()
        {
            if (new DriveInfo(Path.GetPathRoot(path)).DriveType == DriveType.Network)
                throw new InvalidOperationException("请先将旧档复制到本机。");
            for (string part = path; !string.IsNullOrEmpty(part); part = Path.GetDirectoryName(part))
                if ((File.GetAttributes(part) & FileAttributes.ReparsePoint) != 0)
                    throw new InvalidOperationException("请选择直接保存在本机的文件，不能使用链接。");
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                if (stream.Length < 1 || stream.Length > Limit) throw new InvalidDataException();
                using (var reader = new StreamReader(stream, new UTF8Encoding(false, true), false))
                    return reader.ReadToEnd();
            }
        }

        internal void Publish(CharacterRoster roster, string name)
        {
            if (Read() != snapshot) throw new InvalidOperationException("预览后旧档已改变，请重新检查。");
            roster.Create(name, file => {
                // The roster only publishes a new ID once this callback succeeds. No existing
                // character is our destination, even if the original slot has never been played.
                var disk = new ProfileStorage(file).WithCatalog(catalog);
                if (disk.Load().Status != ProfileLoadStatus.New || File.Exists(file) || File.Exists(disk.BackupPath))
                    throw new IOException();
                disk.Save(ProfileCodec.Decode(migrated, SaveEnvelope.CurrentVersion));
                var verified = disk.Load();
                if (verified.Status != ProfileLoadStatus.Current || ProfileCodec.Encode(verified.Profile) != migrated)
                    throw new IOException();
                var reopened = new Campaign(catalog.Config, file);
                if (ProfileCodec.Encode(reopened.P) != migrated) throw new InvalidOperationException("重新载入与预览不符，已取消入册。");
            });
        }
    }
}
