using System;
using System.IO;
using DnfPixel.Combat;
using DnfPixel.P102;
using DnfPixel.P103;
using DnfPixel.P104;
using DnfPixel.P106;

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        internal WorkshopSession Stones;
    }

    // One instance per V15 campaign, never per pause window. The sample reader is
    // explicitly rooted outside CampaignProfile, including the lock and backup.
    internal sealed class WorkshopSession : IDisposable
    {
        const string Marker = "V15-P89-synthetic-only";
        readonly Campaign game;
        readonly string owner;
        internal readonly StoneStore Store;
        internal BattleLock Room { get; private set; }
        StoneState locked;
        long sequence;

        internal static string OpenSandbox(string sandbox, out string notice)
        {
            if (string.IsNullOrWhiteSpace(sandbox) || !Path.IsPathFullyQualified(sandbox))
                throw new InvalidOperationException("护石样品需要单独的合成档目录。");
            var dir = new DirectoryInfo(sandbox);
            if (dir.Parent?.Parent?.Name != "p4-game-v20workshop" || dir.Parent.Parent.Parent?.Name != "tmp" ||
                dir.Parent.Parent.Parent.Parent?.Name != ".agents" || dir.Name != "Synthetic")
                throw new InvalidOperationException("护石样品目录不符。");
            for (var p = dir; p != null; p = p.Parent)
                if ((p.Attributes & FileAttributes.ReparsePoint) != 0) throw new InvalidDataException("目录不可重定向。");
            if (File.ReadAllText(Path.Combine(dir.FullName, "sandbox.txt")) != Marker ||
                !File.Exists(Path.Combine(dir.FullName, "User", "CampaignProfile", "characters.json")))
                throw new InvalidDataException("合成名册缺失。");
            return CampaignDataFolder.Open(Path.Combine(dir.FullName, "Install", "Campaign_Data"),
                Path.Combine(dir.FullName, "User"), false, out notice);
        }

        internal static void Attach(Campaign game, CharacterRoster roster, string data)
        {
            if (roster.Locked || game.Stones != null || game.InRoom || game.P.classId != roster.Get(roster.Selected).ClassId)
                return;
            var file = roster.SavePath(roster.Selected);
            var sandbox = Directory.GetParent(data).Parent.FullName;
            if (Path.GetFullPath(data) != Path.Combine(sandbox,"User","CampaignProfile") ||
                Path.GetFullPath(file) != new CharacterRoster(data).SavePath(roster.Selected) ||
                File.ReadAllText(Path.Combine(sandbox,"sandbox.txt")) != Marker) throw new InvalidDataException("合成档路径不符。");
            try
            {
                var player = File.ReadAllText(Path.Combine(Path.GetDirectoryName(file), "expedition.id"));
                var current = new CharacterRoster(data);
                if (current.Locked || current.Selected != roster.Selected) throw new InvalidDataException("名册已变化。");
                string samples = Path.Combine(sandbox, "Samples");
                if (Directory.Exists(samples) && (File.GetAttributes(samples) & FileAttributes.ReparsePoint) != 0)
                    throw new InvalidDataException("样品目录不可重定向。");
                var store = StoneMigration.FromLegacy(File.ReadAllText(Path.Combine(data,"characters.json")),
                    roster.Selected, player, File.ReadAllText(file), samples:true, directory:samples);
                if (store.Read().Job != game.P.classId || !Readable(store))
                {
                    store.Dispose();
                    throw new InvalidDataException("样品归属或版本不符。");
                }
                game.Stones = new WorkshopSession(game, roster.Selected, store);
            }
            catch (Exception e) when (e is IOException || e is InvalidDataException || e is UnauthorizedAccessException ||
                e is NotSupportedException || e is FormatException || e is ArgumentException)
            {
                game.Message = "此角色缺少可用的合成档或样品，护石工坊未开启。";
            }
        }

        static bool Readable(StoneStore s) => s.Status is "new" or "current" or "single_copy" or "recovered";

        WorkshopSession(Campaign game, string owner, StoneStore store)
        { this.game = game; this.owner = owner; Store = store; }

        internal bool Available(string selected) => selected == owner && !game.Pending && !game.Trail.Active &&
            (game.InRoom ? game.Running && Room != null : game.Walking && Room == null);

        internal void BeginRound()
        {
            // Retry starts a new round with the original pair, retaining the lease throughout.
            if (locked == null)
            {
                if (Store.SetRoom(true) != "ok") return; // no switches if the store is unavailable
                locked = Store.Read();
            }
            Room?.Close();
            Room = BattleLock.Open(Guid.NewGuid().ToString("N"), locked, samples:true);
            sequence = 0;
        }

        internal void Leave()
        {
            if (locked == null) return;
            Room.Close(); Room = null;
            locked = null;
            Store.SetRoom(false);
        }

        bool Busy()
        {
            if (game.InTrial && game.Trial.Action != CombatAction.None) return true;
            var b = game.InTrial ? game.Trial.Caster : game.Battle;
            if (b == null) return false;
            if (b.Action != CombatAction.None || b.IsJumping || b.HurtMs > 0) return true;
            var s = b.Summon;
            return s != null && (s.Hand > 0 || s.Cast > 0 || s.Blink > 0 || s.Orders.ArcWindup > 0 || s.Orders.WallWindup > 0);
        }

        internal StoneWorkshop Open(string selected)
        {
            if (!Available(selected)) return null;
            var state = Store.Read();
            if (!Readable(Store) || state.Locked != game.InRoom) return null;
            var panel = new StonePanel(Store, new StoneExchange(Store, samples:true), samples:true);
            panel.Inspect(game.P.level, game.P.unlockedSkills.Contains("swordsman_edge_storm"),
                game.P.skillLoadout.Snapshot(game.Service.CreateBuild()));
            if (state.Locked)
            {
                var original = Room;
                string Switch(int row) => !game.Running || original != Room ? "locked" :
                    Busy() ? "busy" : Room.TrySwitch(0, row, ++sequence);
                if (panel.BindBattle(() => original.Active(0), () => original.Remaining(0), Switch) != "ok") return null;
            }
            return new StoneWorkshop(Store, panel);
        }

        public void Dispose()
        {
            Leave();
            Store.Dispose();
            if (game.Stones == this) game.Stones = null;
        }
    }
}

#if UNITY_2022_3 && !NET5_0_OR_GREATER
namespace System.Runtime.CompilerServices { internal static class IsExternalInit { } }
#endif
