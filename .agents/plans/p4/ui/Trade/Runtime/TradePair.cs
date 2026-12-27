using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    public sealed partial class ProgressionService
    {
        // A separate, host-owned pair of characters. Never join two independent solo saves:
        // neither sequential saves nor a compensating refund are a two-character commit.
        internal sealed class TradePair
        {
            sealed class Slot : IProfileStore
            {
                readonly TradePair pair;
                readonly int index;
                internal Slot(TradePair pair, int index) { this.pair = pair; this.index = index; }
                public string Description => pair.path + "#" + index;
                public ProfileLoad Load() => new ProfileLoad {
                    Profile = pair.saved[index]?.Clone(),
                    Status = pair.saved[index] == null ? ProfileLoadStatus.New : ProfileLoadStatus.Current,
                    Message = "双人角色档"
                };
                public void Save(GameProfile profile)
                {
                    lock (pair.disk)
                        pair.Write(index == 0 ? profile : pair.saved[0], index == 1 ? profile : pair.saved[1], pair.Receipt);
                }
                public void MoveToTrash() => throw new IOException("双人档不支持单独删除角色");
            }

            readonly string path;
            readonly object disk = new object();
            readonly string[] ids;
            readonly GameProfile[] saved = new GameProfile[2];
            readonly ProgressionService[] seats = new ProgressionService[2];
            static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);
            string observed;
            long generation;
            internal string Receipt { get; private set; } = "";
            internal ProgressionService Left => seats[0];
            internal ProgressionService Right => seats[1];
            internal string LeftId => ids[0];
            internal string RightId => ids[1];

            internal static TradePair Create(CombatConfig config, string path, string a, string b,
                string classA, string classB) => new TradePair(config, path, a, b, new[] { classA, classB });

            internal static TradePair Open(CombatConfig config, string path, string a, string b) =>
                new TradePair(config, path, a, b, null);

            TradePair(CombatConfig config, string file, string a, string b, string[] classes)
            {
                if (Path.GetExtension(file) != ".duo" || string.IsNullOrWhiteSpace(a) || string.IsNullOrWhiteSpace(b)
                    || a == b || a.Length > 64 || b.Length > 64) throw new ArgumentException("需要两位不同的双人档角色");
                path = Path.GetFullPath(file);
                ids = new[] { a, b };
                if (classes == null)
                {
                    observed = File.ReadAllText(path, Utf8);
                    Decode(observed, out generation, out var receipt, out saved[0], out saved[1]);
                    Receipt = receipt;
                    classes = new[] { saved[0].classId, saved[1].classId };
                }
                for (int i = 0; i < 2; ++i)
                    seats[i] = new ProgressionService(config, new Slot(this, i), classes[i]);
                if (observed == null) Write(Left.Profile, Right.Profile, "");
            }

            static string Checksum(string value)
            {
                using (var hash = SHA256.Create()) return Convert.ToBase64String(hash.ComputeHash(Utf8.GetBytes(value)));
            }

            // The outer checksum binds both complete role snapshots to the ordered IDs and receipt.
            string Encode(long serial, string receipt, GameProfile a, GameProfile b)
            {
                string data = "{\"format\":\"town-duo-v1\",\"a\":" + SaveJson.Quote(ids[0]) + ",\"b\":" + SaveJson.Quote(ids[1])
                    + ",\"serial\":" + SaveJson.Number(serial) + ",\"receipt\":" + SaveJson.Quote(receipt)
                    + ",\"left\":" + SaveJson.Quote(SaveEnvelope.Create(ProfileCodec.Encode(a), SaveEnvelope.CurrentVersion))
                    + ",\"right\":" + SaveJson.Quote(SaveEnvelope.Create(ProfileCodec.Encode(b), SaveEnvelope.CurrentVersion)) + "}";
                return Checksum(data) + "\n" + data;
            }

            void Decode(string text, out long serial, out string receipt, out GameProfile a, out GameProfile b)
            {
                int split = text.IndexOf('\n');
                string data = text.Substring(split + 1);
                if (split < 0 || Checksum(data) != text.Substring(0, split)) throw new IOException("双人档校验失败");
                var entry = (Dictionary<string, object>)SaveJson.Parse(data);
                if ((string)entry["format"] != "town-duo-v1" || (string)entry["a"] != ids[0] || (string)entry["b"] != ids[1])
                    throw new IOException("双人档角色或席位不匹配");
                serial = (long)entry["serial"];
                receipt = (string)entry["receipt"];
                if (serial < 1 || receipt == null || (receipt != "" && !Guid.TryParseExact(receipt, "N", out _)))
                    throw new IOException("双人档交易记录无效");
                a = SaveEnvelope.Decode((string)entry["left"], out _, out _);
                b = SaveEnvelope.Decode((string)entry["right"], out _, out _);
            }

            void Write(GameProfile a, GameProfile b, string receipt)
            {
                long serial = checked(generation + 1);
                string next = Encode(serial, receipt, a, b);
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                using (new FileStream(path + ".writer", FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None,
                    1, FileOptions.DeleteOnClose))
                {
                    if (observed != (File.Exists(path) ? File.ReadAllText(path, Utf8) : null))
                        throw new IOException("双人档已变化，请两人重新载入");
                    string temp = path + ".tmp";
                    ProfileStorage.WriteComplete(temp, Utf8.GetBytes(next));
                    string check = File.ReadAllText(temp, Utf8);
                    if (check != next) throw new IOException("双人档写入不完整");
                    Decode(check, out _, out _, out var left, out var right);
                    Left.catalog.ValidateProgress(left);
                    Right.catalog.ValidateProgress(right);
                    if (observed == null) File.Move(temp, path);
                    else File.Replace(temp, path, null, true);
                    saved[0] = left;
                    saved[1] = right;
                    generation = serial;
                    Receipt = receipt;
                    observed = next;
                }
            }

            // Caller holds both service locks in seat order. A quote is never committed to one slot alone.
            internal void Settle(string receipt, MarketQuote a, MarketQuote b)
            {
                lock (disk)
                {
                    if (Receipt == receipt || !a.Ok || !b.Ok || ProfileCodec.Encode(Left.Profile) != ProfileCodec.Encode(saved[0])
                        || ProfileCodec.Encode(Right.Profile) != ProfileCodec.Encode(saved[1]))
                        throw new IOException("双人档已变化，请重新报价");
                    var left = Left.Profile.Clone();
                    var right = Right.Profile.Clone();
                    string invalid = a.Apply(Left, left) ?? b.Apply(Right, right);
                    if (invalid != null) throw new IOException(invalid);
                    LegacyForge.Reconcile(left, Left.catalog);
                    LegacyForge.Reconcile(right, Right.catalog);
                    Write(left, right, receipt);
                    Left.Profile = left;
                    Right.Profile = right;
                }
            }
        }
    }
}
