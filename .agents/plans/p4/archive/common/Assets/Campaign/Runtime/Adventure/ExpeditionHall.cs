using System;
using System.IO;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    // A legacy slot called "default" exists on every installation. Allocate a persistent public
    // identifier in the selected character's directory on first formal use, never in practice.
    internal static class ExpeditionIdentity
    {
        internal static ExpeditionOwner Selected(string root, ProgressionService service)
        {
            var roster = new CharacterRoster(root);
            var path = Path.Combine(Path.GetDirectoryName(roster.SavePath(roster.Selected)), "expedition.id");
            ExpeditionSeat.Selected(roster, "check", service);
            if (!File.Exists(path))
            {
                using var writer = new FileStream(path + ".writer", FileMode.OpenOrCreate, FileAccess.Write,
                    FileShare.None, 1, FileOptions.DeleteOnClose);
                if (!File.Exists(path))
                {
                    var bytes = ExpeditionOwner.Utf8.GetBytes(Guid.NewGuid().ToString("N"));
                    ProfileStorage.WriteComplete(path + ".tmp", bytes);
                    File.Move(path + ".tmp", path);
                }
            }
            string id = File.ReadAllText(path);
            if (!Valid(id)) throw new InvalidDataException("角色远征编号损坏，已保留原件。请恢复编号后再试。");
            return ExpeditionSeat.Selected(roster, id, service);
        }

        internal static bool Valid(string id) => Guid.TryParseExact(id,"N",out var guid) &&
            guid != Guid.Empty && guid.ToString("N") == id;
    }

    // The lobby owns only the public names and slot assignment. Keep the original connected
    // socket, including unread E2 bytes; reconnects keep using E2's session and build checks.
    internal sealed class ExpeditionHall : IQuayRoom
    {
        internal const string Version = "0.9-J30";
        const string Hello = "DuskHall1";
        readonly string root, bind;
        readonly byte[] campaign;
        readonly CombatConfig config;
        readonly ProgressionService service;
        readonly InputRouter keys;
        readonly Action<InputActionId> action;
        LanPeer pending;
        QuaySeat active;
        string address, room, status;
        bool host, sent;
        float elapsed;
        public ExpeditionOwner Owner { get; private set; }
        internal string Nickname, RoomName;
        internal string PartnerName { get; private set; }
        public ExpeditionSeat Seat => active?.Seat;
        public bool Active => pending != null || active?.Active == true;
        public string Status => active?.Status ?? status;
        internal int Port => pending?.Port ?? Seat?.Link.Port ?? 0;
        internal string AddressHint => bind == "0.0.0.0" ? string.Join("   /   ",LanPeer.LocalAddresses()) : bind;

        internal ExpeditionHall(string root, byte[] raw, CombatConfig config, ProgressionService service,
            InputRouter keys, Action<InputActionId> action, string bind = "0.0.0.0")
        {
            this.root = root;
            campaign = raw;
            this.config = config;
            this.service = service;
            this.keys = keys;
            this.action = action;
            this.bind = bind;
        }

        public void Open(bool host, string address, string port)
        {
            Close();
            if (!int.TryParse(port, out var number) || number < 0 || number > 65535 || !host && number == 0)
            { status = "请核对端口。"; return; }
            try { Owner = ExpeditionIdentity.Selected(root, service); }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException || e is ArgumentException || e is InvalidDataException)
            { status = e is InvalidDataException || e is ArgumentException ? e.Message : "角色远征编号不可读写，请稍后重试。"; return; }
            this.host = host;
            Nickname = Nickname?.Trim(); RoomName = RoomName?.Trim();
            if (!LobbySession.LabelValid(Nickname,12) || host && !LobbySession.LabelValid(RoomName,16))
            { status = "请填写有效昵称和房名。"; return; }
            this.address = host ? bind : address;
            room = host ? Guid.NewGuid().ToString("N") : "";
            pending = new LanPeer();
            if (!(host ? pending.Host(number, bind) : pending.Join(address, number))) { Fail(pending.Error); return; }
            status = host ? $"等待队友加入 · 端口 {Port}" : "正在加入远征…";
        }

        public void Poll(float seconds, bool focused, bool menu)
        {
            if (pending == null) { active?.Poll(seconds, focused, menu); return; }
            pending.Tick();
            if (!pending.Connected)
            {
                if (!pending.Connecting && !pending.Listening) Fail(pending.Error);
                return;
            }
            if ((elapsed += seconds) >= 6) { Fail("确认远征名册超时，请重新组队。"); return; }
            if (!sent)
            {
                sent = pending.Send(string.Join("|", Hello, Version, room, Owner.PlayerId, Owner.CharacterId, Nickname, host ? RoomName : ""));
                if (!sent) { Fail("未能发送远征名册。"); return; }
            }
            if (!pending.TryReceive(out var packet)) return;
            var fields = packet.Split('|');
            if (fields.Length != 7 || fields[0] != Hello || fields[1] != Version ||
                !LobbySession.LabelValid(fields[5],12) || !(host ? fields[6] == "" : LobbySession.LabelValid(fields[6],16)) ||
                !(host ? fields[2] == "" : ExpeditionIdentity.Valid(fields[2])) ||
                !ExpeditionIdentity.Valid(fields[3]) || fields[3] == Owner.PlayerId)
            { Fail("请核对远征版本、房间类型与双方角色。"); return; }
            PartnerName = fields[5];
            if (!host) { room = fields[2]; RoomName = fields[6]; }
            try
            {
                var partner = new ExpeditionOwner(fields[3], fields[4]);
                int localSeat = string.CompareOrdinal(Owner.PlayerId, partner.PlayerId) < 0 ? 0 : 1;
                int hostSeat = host ? localSeat : 1 - localSeat;
                var ledger = host ? new ExpeditionLedger(Path.Combine(root, "Expedition")) : null;
                ulong seed = BitConverter.ToUInt64(Guid.ParseExact(room, "N").ToByteArray(), 0);
                var seat = new ExpeditionSeat(host, hostSeat, room, Version, campaign, config, keys, service,
                    Owner, partner, ledger, seed);
                seat.Controls.LocalAction = action;
                if (!seat.Link.Adopt(pending, address, room))
                { var reason = seat.Message; seat.Dispose(); Fail(reason); return; }
                pending = null;
                active = new QuaySeat(seat);
                status = null;
            }
            catch (ArgumentException) { Fail("远征名册或构筑不完整，请重新选择角色。"); }
        }
        public bool Read(out QuaySnapshot snapshot)
        {
            snapshot = default;
            return active != null && active.Read(out snapshot);
        }
        public void Send(QuayTicket ticket, QuayCommand command) => active?.Send(ticket, command);
        void Fail(string reason) { Close(); status = reason; }
        public void Close()
        {
            pending?.Dispose(); pending = null;
            if (active != null) { status = active.Status; active.Close(); active = null; }
            sent = false;
            elapsed = 0;
        }
    }
}
