using System;
using System.IO;
using DnfPixel.Adventure;
using DnfPixel.MirrorHall;
using DnfPixel.SideAdventures;

namespace DnfPixel.Expedition
{
    // J30 retains its original greeting and seat factory for every non-mirror room.
    internal sealed partial class ExpeditionHall
    {
        const string PairHello = "DuskHall1.mirror.1.";
        SideStore pairStore;
        byte[] pairMask;
        WardrobeLook localLook;
        float reconnectIn;
        bool verified;
        internal MirrorPair Pair { get; private set; }
        internal WardrobeLook PeerLook { get; private set; }
        internal bool RecoveryOnly { get; private set; }
        internal bool MirrorRoom => pairStore != null;
        string Greeting => !MirrorRoom ? Hello : PairHello + (pairStore.PairPending ? "1" : "0") +
            (char)('0'+localLook.Bits) + (char)('0'+localLook.Tone);

        bool AcceptRoom(string value)
        {
            if (!MirrorRoom) return value == Hello;
            int n = PairHello.Length;
            if (value.Length != n + 3 || !value.StartsWith(PairHello,StringComparison.Ordinal) ||
                (value[n] != '1' && value[n] != '0') || (uint)(value[n+1]-'0') > 3 ||
                (uint)(value[n+2]-'0') >= WardrobeLook.Ids.Length) return false;
            RecoveryOnly = pairStore.PairPending || value[n]=='1';
            PeerLook = new WardrobeLook(value[n+1]-'0', value[n+2]-'0');
            return true;
        }

        internal bool OpenMirror(bool create, string ip, string portText, SideStore sides, byte[] mask,
            WardrobeLook look, bool twoDeviceVerified = false)
        {
            if (Active || !MirrorPair.Available(twoDeviceVerified) || mask?.Length != 640*360 ||
                sides == null || sides.Pending && !sides.PairPending) return false;
            Open(create,ip,portText);
            if (pending == null) return false;
            if (Owner.CharacterId != sides.State.CharacterId) { Fail("请核对当前演武角色。"); return false; }
            verified = twoDeviceVerified;
            pairStore = sides; pairMask = mask; localLook = look;
            status = host ? $"双影馆 · 端口 {Port} · 等待队友" : "正在加入双影馆…";
            return true;
        }

        // A host with a durable pending request can finish just that request offline. Do not
        // allocate a replacement identity or issue a ticket from the request file itself.
        internal bool RecoverMirrorHost(SideStore sides)
        {
            if (Active || sides?.PairPending!=true) return false;
            try
            {
                var directory=Path.GetDirectoryName(service.StorageDescription);
                if (!File.Exists(Path.Combine(directory,"expedition.id"))) return false;
                var owner=ExpeditionIdentity.Selected(root,service);
                foreach (var row in MirrorClaim.Recover(Path.Combine(root,"Expedition"),owner))
                    if (row.CompleteRecovery(service,sides)) return true;
            }
            catch (Exception e) when (e is IOException || e is InvalidDataException || e is UnauthorizedAccessException || e is ArgumentException)
            { return false; }
            return false;
        }

        void AdmitMirror(ExpeditionOwner partner, int hostSeat)
        {
            try
            {
                Pair = new MirrorPair(host,hostSeat,room,Version,campaign,config,keys,service,Owner,partner,
                    pairMask,host ? Path.Combine(root,"Expedition") : null,verified,pairStore);
                Pair.Controls.LocalAction = action;
                if (!Pair.Link.Adopt(pending,address,room)) { Fail(Pair.Message); return; }
                pending = null;
                status = "正在核对演武名册…";
            }
            catch (Exception e) when (e is IOException || e is InvalidDataException || e is UnauthorizedAccessException)
            { Fail("双影凭据暂不可读。请核对原房主和存档后重试。"); }
        }

        void PollMirror(float seconds, bool focused, bool menu)
        {
            var side = Pair;
            side.Poll(seconds,focused,menu);
            if (side.Closed) { Fail(side.Message); return; }
            if (side.Reconnecting)
            {
                status = "演武连接中断，正在恢复原席…";
                if (!side.Host && (reconnectIn -= seconds) <= 0)
                { reconnectIn = .5f; side.Reconnect(); }
                return;
            }
            reconnectIn = .2f;
            if (side.Joined || side.Detached) status = null;
        }

        void CloseMirror()
        {
            Pair?.Dispose(); Pair = null;
            pairStore = null; pairMask = null; RecoveryOnly = verified = false;
            localLook = PeerLook = default; reconnectIn = .2f;
        }
    }
}
