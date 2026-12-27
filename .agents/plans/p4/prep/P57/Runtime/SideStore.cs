using System;
using System.IO;
using System.Linq;
using System.Text;
using DnfPixel.Progression;

namespace DnfPixel.SideAdventures
{
    // One instance per character. Match and mirror authority remain with the room owners.
    public sealed class SideStore : ISideKeepsakes
    {
        readonly ProgressionService service;
        readonly string id, root, path, journal;
        readonly int version;
        SideRequest pending;

        public SideStore(ProgressionService service, string characterId, int version = 15)
        {
            this.service = service ?? throw new ArgumentNullException(nameof(service));
            if (version < 13 || version > 15) throw new ArgumentOutOfRangeException(nameof(version));
            this.version = version;
            id = characterId;
            path = service.StorageDescription;
            if (string.IsNullOrWhiteSpace(path) || !Path.IsPathRooted(path) || Path.GetFileName(path) != "save.json")
                throw new ArgumentException("请选择名册中的角色存档。", nameof(service));
            var dir = Directory.GetParent(path);
            bool extra = dir?.Parent?.Name == "Characters";
            if (dir == null || (extra ? !SideRequest.GuidId(id) || dir.Name != id : id != "default"))
                throw new ArgumentException("角色编号与存档不符。", nameof(characterId));
            root = extra ? dir.Parent.Parent.FullName : dir.FullName;
            journal = path + ".side.pending";
            CheckVersion();
            Read(service.Profile, id, version);
            pending = SideRequest.Load(journal, id, service.Profile, version);
        }

        public bool Pending => pending != null;
        public bool PairPending => pending?.Ticket != null;
        public SideState State { get { lock (service) return Read(service.Profile, id, version); } }

        // A missing key is the pre-adventure default. No legacy story flag is a keepsake.
        internal const string Prefix = "cosmetic.adventure.";
        const string Sail = "mist_crossing.first", Festival = "lantern_walk.first", Badge = "mirror_hall.first";
        const string Copper = "lantern_walk.copper", Kite = "lantern_walk.kite", Dress = "lantern_walk.06A";
        string Key(string flag) => Prefix + id + "." + flag;

        internal static SideState Read(GameProfile profile, string characterId, int version)
        {
            string head = Prefix + characterId + ".";
            bool sail = false, festival = false, badge = false, dress = false;
            var scene = LanternScene.Off;
            foreach (string value in profile.unlockedFeatures)
            {
                if (!value.StartsWith(Prefix, StringComparison.Ordinal)) continue;
                if (!value.StartsWith(head, StringComparison.Ordinal)) throw new InvalidDataException("支线纪念不属于当前角色。");
                switch (value.Substring(head.Length))
                {
                    case Sail: sail = true; break;
                    case Festival when version >= 14: festival = true; break;
                    case Badge when version >= 15: badge = true; break;
                    case Dress when version >= 14: dress = true; break;
                    case Copper when version >= 14 && scene == LanternScene.Off: scene = LanternScene.CopperLeaf; break;
                    case Kite when version >= 14 && scene == LanternScene.Off: scene = LanternScene.PaperKite; break;
                    default: throw new InvalidDataException("无法识别支线版本或布景，原档已保留。");
                }
            }
            if (!festival && (dress || scene != LanternScene.Off)) throw new InvalidDataException("未解锁灯会布景。");
            return new SideState(characterId, sail, festival, badge, scene, dress);
        }

        void CheckVersion()
        {
            string marker = Path.Combine(root, "adventures.version");
            if (File.Exists(marker) && File.ReadAllText(marker) != "v" + version)
                throw new InvalidDataException("支线版本已改变，请使用对应的迁前副本。");
        }

        bool Busy => service.ActiveAdventures != 0 || service.Profile.echo.Pending != null;

        public SideResult FinishSolo(SideActivity activity, string runId, bool cleared, bool practice)
        {
            if (!cleared || practice || !SideRequest.Valid(activity, runId, version)) return SideResult.Rejected;
            return Submit(new SideRequest(activity, runId), null);
        }

        public SideResult FinishPair(string runId, string ticket, Func<string, string, string, bool> confirms)
        {
            if (version < 15 || confirms == null || !SideRequest.MirrorTicket(runId, id, ticket)) return SideResult.Rejected;
            return Submit(new SideRequest(SideActivity.MirrorHall, runId, ticket), confirms);
        }

        public SideResult Retry()
        {
            lock (service)
            {
                if (!Pending) return SideResult.Rejected;
                // The host must present and confirm the original receipt again after reconnect.
                return PairPending ? SideResult.Retry : Submit(pending, null);
            }
        }

        bool Current(bool allowBackup = false)
        {
            var disk = new ProfileStorage(path).WithCatalog(service.Catalog).Load();
            return (disk.Status == ProfileLoadStatus.Current || allowBackup && disk.Status == ProfileLoadStatus.RecoveredBackup) &&
                   ProfileCodec.Encode(disk.Profile) == ProfileCodec.Encode(service.Profile);
        }

        FileStream Fence() => new FileStream(journal + ".writer", FileMode.OpenOrCreate,
            FileAccess.ReadWrite, FileShare.None, 1, FileOptions.DeleteOnClose);

        SideResult Submit(SideRequest request, Func<string, string, string, bool> confirms)
        {
            lock (service)
            try
            {
                if (!EchoLedger.Open(service.Profile) || Pending && !pending.Same(request)) return SideResult.Rejected;
                if (request.Ticket != null && !confirms(request.Run, id, request.Ticket)) return SideResult.Rejected;
                string flag = Key(request.Activity == SideActivity.MistCrossing ? Sail :
                    request.Activity == SideActivity.LanternWalk ? Festival : Badge);
                using (Fence())
                {
                    CheckVersion();
                    var saved = SideRequest.Load(journal, id, service.Profile, version);
                    if (saved != null && !saved.Same(request)) { pending = saved; return SideResult.Rejected; }
                    bool first = !service.Profile.unlockedFeatures.Contains(flag);
                    if (!first && !Pending && saved == null && Current()) return SideResult.AlreadyApplied;
                    pending = request;
                    if (!Current(true)) return SideResult.Retry;
                    if (saved == null) pending.Store(journal, id, service.Profile);
                    if (Busy) return SideResult.Retry;
                    if (first && !service.TryCommitAtomic(p => { p.unlockedFeatures.Add(flag); return null; }, out _))
                        return SideResult.Retry;
                    // Keep the request until both copies can prove the grant, even if the process
                    // stopped between the atomic replacement and clearing its request.
                    var backup = new ProfileStorage(path + ".bak").WithCatalog(service.Catalog).Load();
                    if (!Current() || backup.Status != ProfileLoadStatus.Current || !backup.Profile.unlockedFeatures.Contains(flag))
                    {
                        if (!service.SaveNow(out _) || !Current()) return SideResult.Retry;
                    }
                    File.Delete(journal);
                    pending = null;
                    return first ? SideResult.Applied : SideResult.AlreadyApplied;
                }
            }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)
            {
                // If even the request file is locked, keep the terminal frame in this process.
                pending ??= request;
                return SideResult.Retry;
            }
        }

        public SideResult Choose(LanternScene scene, bool qingTang06A)
        {
            lock (service)
            try
            {
                if (version < 14 || !Enum.IsDefined(typeof(LanternScene), scene) || Pending || Busy ||
                    !State.LanternUnlocked || !EchoLedger.Open(service.Profile)) return SideResult.Rejected;
                using (Fence())
                {
                    CheckVersion();
                    if (File.Exists(journal) || !Current(true)) return SideResult.Retry;
                    if (State.Scene == scene && State.QingTang06A == qingTang06A) return SideResult.AlreadyApplied;
                    return service.TryCommitAtomic(p => {
                        var flags = p.unlockedFeatures;
                        flags.Remove(Key(Copper)); flags.Remove(Key(Kite)); flags.Remove(Key(Dress));
                        if (scene != LanternScene.Off) flags.Add(Key(scene == LanternScene.CopperLeaf ? Copper : Kite));
                        if (qingTang06A) flags.Add(Key(Dress));
                        return null;
                    }, out _) ? SideResult.Applied : SideResult.Retry;
                }
            }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { return SideResult.Retry; }
        }
    }
}
