using System;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.Expedition
{
    public enum ExpeditionDestination { Lobby, Town }

    // J30 assembly adapter. All arguments are local except the other admitted public identity.
    // The two sides choose their fixed roster seats in the hall before opening the formal link.
    public sealed class ExpeditionSeat : IDisposable
    {
        const string Tables = "fef2fe99704eec11c01cd0d8021d086b512cc5c8adb60f93ffd50d4f25f740f3";
        readonly ProgressionService local;
        readonly ProgressionCatalog shared;
        readonly string room, rules, build;
        readonly GuestBuildGate guestGuard;
        bool released, routed;
        ExpeditionView remote;

        public ExpeditionLink Link { get; }
        public ExpeditionControls Controls { get; }
        public ExpeditionSession Authority { get; }
        public ExpeditionView View => Link.Closed ? null : Link.Host ? Authority.Local : Link.Joined ? remote : null;
        // Only the renderer may use the last sample when disconnected. Never act on an old ticket.
        public ExpeditionView HudView => Link.Reconnecting && !Link.Host ? remote : View;
        string failure;
        public string Message => failure ?? (Link.Reconnecting ? "连接中断，可重连、返回大厅或返回本镇。" : Link.Error);
        // A TCP close can race a farewell. Both recovery paths must work immediately in either case.
        public bool CanReturn => !routed && (Link.Closed || Link.Reconnecting);

        // J26's original character is called "default" on every machine. It is never a player ID.
        internal static ExpeditionOwner Selected(CharacterRoster roster, string stablePlayerId, ProgressionService service)
        {
            if (roster == null || roster.Locked || service == null) throw new ArgumentException("请先确认本机角色。");
            var slot = roster.Get(roster.Selected);
            if (slot.Archived || slot.ClassId != service.Profile.classId ||
                !string.Equals(roster.SavePath(slot.Id), service.StorageDescription, StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("请切回本机已选择的角色。");
            return new ExpeditionOwner(stablePlayerId, slot.Id);
        }

        // Compare raw shared table bytes, not a local profession projection. Length-prefixed
        // fields also bind the same room and both ordered identities (including character IDs).
        static string Rules(byte[] campaign, string room, ExpeditionOwner first, ExpeditionOwner second)
        {
            if (campaign == null || campaign.Length == 0 || string.IsNullOrWhiteSpace(room))
                throw new ArgumentException("缺少远征规则或房间。");
            using var sha = SHA256.Create();
            using var fields = new MemoryStream();
            using var writer = new BinaryWriter(fields, Encoding.UTF8, true);
            writer.Write(sha.ComputeHash(campaign));
            writer.Write(Tables);
            writer.Write(room);
            writer.Write(first.Key);
            writer.Write(second.Key);
            writer.Flush();
            return Convert.ToBase64String(sha.ComputeHash(fields.ToArray()));
        }

        public ExpeditionSeat(bool host, int hostSeat, string roomId, string gameVersion, byte[] campaignBytes,
            CombatConfig commonConfig, InputRouter router, ProgressionService service, ExpeditionOwner owner,
            ExpeditionOwner partner, ExpeditionLedger journal = null, ulong seed = 0)
        {
            if (owner == null || partner == null || owner.PlayerId == partner.PlayerId || !owner.Matches(service) ||
                (host && journal == null)) throw new ArgumentException("双人名册、角色或远征账簿不完整。");
            room = roomId;
            local = service;
            shared = new ProgressionCatalog(commonConfig);
            bool localFirst = host == (hostSeat == 0);
            rules = Rules(campaignBytes, room, localFirst ? owner : partner, localFirst ? partner : owner);
            build = RaidBuildLock.Pack(service.Profile);
            Link = new ExpeditionLink(host, gameVersion, rules, owner.PlayerId, build,
                ExpeditionIntent.Mask, ExpeditionIntent.Taps, hostSeat);
            Controls = new ExpeditionControls(Link, router, service.Profile.classId == CharacterClassCatalog.Summoner,
                (command, held, slots) => ExpeditionIntent.Encode(new RaidPress(command, held), slots));
            if (host) Authority = new ExpeditionSession(Link, room, rules, seed, commonConfig, service, owner, partner, journal);
            else
            {
                guestGuard = new GuestBuildGate(Link, rules, shared, build);
                Link.SnapshotReceived = _ => Receive(partner);
            }
        }

        public bool Listen(int port = 0, string bindAddress = "127.0.0.1") => Link.Listen(room, port, bindAddress);
        public bool Join(string address, int port) => Link.Join(address, port);

        void Receive(ExpeditionOwner partner)
        {
            var view = ExpeditionView.FromGuest(Link);
            if (Link.PeerId != partner.PlayerId || view == null || view.Quay.Ticket.RoomId != room ||
                (view.Quay.Phase == QuayPhase.Battle && view.Battle == null))
            {
                failure = "远征快照或名册不匹配，请返回大厅。";
                Link.Leave();
                return;
            }
            if (!guestGuard.Sync(view, local))
            {
                failure = "入场构筑已改变，请返回大厅重新准备。";
                Link.Leave();
                return;
            }
            remote = view;
        }

        public bool Send(QuayCommand command) => Send(View, command);

        public bool Send(QuayTicket ticket, QuayCommand command)
        {
            var view = View;
            return view != null && ticket.Equals(view.Quay.Ticket) && Send(view, command);
        }

        bool Send(ExpeditionView view, QuayCommand command)
        {
            if (!Link.Joined || Link.WaitingRelease || view == null) return false;
            return guestGuard != null && (command == QuayCommand.Open || command == QuayCommand.Retry)
                ? guestGuard.Send(view, command, local) : view.Send(Link, command);
        }

        // J44 owns the world router outside combat. Poll it only once per frame.
        public void Poll(double seconds, bool focused, bool settings)
        {
            if (View?.Quay.Phase == QuayPhase.Battle) Frame(seconds, focused, settings);
            else
            {
                Controls.WorldFrame(seconds, focused, settings);
                if (Link.Closed) Dispose();
            }
        }

        public void Frame(double seconds, bool focused, bool settings)
        {
            var view = View;
            bool fighting = view != null && view.Quay.Phase == QuayPhase.Battle &&
                view.Quay.Arrived && view.Battle?.State == TrialState.Fighting;
            Controls.Frame(seconds, focused, settings, fighting, view?.Slots);
            if (Link.Closed) Dispose();
        }

        public bool Return(ExpeditionDestination destination, Action<ExpeditionDestination> navigate)
        {
            if (routed || navigate == null || (destination != ExpeditionDestination.Lobby &&
                destination != ExpeditionDestination.Town)) return false;
            routed = true;
            Dispose();
            navigate(destination);
            return true;
        }

        public void Dispose()
        {
            if (released) return;
            released = true;
            Link.Leave();
            Controls.Clear();
            Authority?.Dispose();
            guestGuard?.Dispose();
            remote = null;
        }
    }
}
