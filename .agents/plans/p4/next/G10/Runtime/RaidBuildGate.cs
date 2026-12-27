using System;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    public sealed partial class RaidBuildLock
    {
        // Lobby copies are immutable. Never substitute a fresh client panel or reorder these
        // indexes by transport role. The remote vote carries the digest of a held local build.
        readonly string[] wires = new string[2];

        public bool TryFreeze(string runId, int count, int localSeat, ProgressionService local,
            out RaidBuildLock frozen, out RaidBuildSeat[] roster, out string reason)
        {
            lock (gate)
            {
                frozen = null;
                roster = null;
                reason = "请重新确认入场席位";
                if (closed || started || string.IsNullOrWhiteSpace(runId) || runId == run || count < 1 || count > 2 ||
                    localSeat < 0 || localSeat >= count || local == null || seats[0] == null ||
                    (seats[1] != null) != (count == 2)) return false;
                var candidate = new RaidBuildLock(shared, version, runId);
                try
                {
                    var current = new RaidBuildSeat[count];
                    for (int i = 0; i < count; ++i)
                    {
                        if (!candidate.TryEnterWire(i, seats[i].PlayerId, version, wires[i], out current[i], out reason))
                            return false;
                        if (current[i].Fingerprint != seats[i].Fingerprint)
                        { reason = "构筑已变化，请重新进入大厅"; return false; }
                    }
                    if (!candidate.BindLocal(localSeat, local) || !candidate.Seal(count))
                    { reason = "角色正在战斗或构筑已变化，请重新进入大厅"; return false; }
                    roster = current;
                    frozen = candidate;
                    reason = "";
                    return true;
                }
                finally { if (frozen == null) candidate.Dispose(); }
            }
        }

        // The guest owns this guard from the instant it requests Open/Retry until the first
        // combat snapshot adopts the same service lock, or the map request is cancelled.
        public sealed class Hold : IDisposable
        {
            readonly string room, player;
            readonly int seat;
            readonly long epoch;
            ProgressionService service;
            public string Fingerprint { get; }

            Hold(string room, long epoch, int seat, string player, ProgressionService service, string digest)
            {
                this.room = room;
                this.epoch = epoch;
                this.seat = seat;
                this.player = player;
                this.service = service;
                Fingerprint = digest;
                service.SetBattleActive(true);
            }

            public static bool TryReserve(string room, long epoch, int seat, string player, ProgressionService service,
                string admission, out Hold hold)
            {
                hold = null;
                if (string.IsNullOrWhiteSpace(room) || string.IsNullOrWhiteSpace(player) || seat < 0 || seat > 1 ||
                    epoch < 0 || service == null || service.ActiveAdventures != 0) return false;
                try
                {
                    if (Pack(service.Profile) != admission) return false;
                    hold = new Hold(room, epoch, seat, player, service, Digest(admission));
                    return true;
                }
                catch (Exception e) when (Invalid(e)) { return false; }
            }

            public bool Waiting(string roomId, long currentEpoch) =>
                service != null && room == roomId && epoch == currentEpoch;

            // Game thread only. Transfer the existing +1, with no unlocked frame or second +1.
            public bool Adopt(RaidBuildLock target, string roomId, int localSeat, ProgressionService local)
            {
                if (target == null || service == null || service != local || room != roomId || seat != localSeat) return false;
                lock (target.gate)
                {
                    var entry = target.seats[seat];
                    if (target.closed || target.started || target.services[seat] != null || entry == null ||
                        entry.PlayerId != player || entry.Fingerprint != Fingerprint || service.ActiveAdventures != 1)
                        return false;
                    try { if (Pack(service.Profile) != target.wires[seat]) return false; }
                    catch (Exception e) when (Invalid(e)) { return false; }
                    target.services[seat] = service;
                    service = null;
                    return true;
                }
            }

            public void Dispose()
            {
                service?.SetBattleActive(false);
                service = null;
            }
        }
    }
}
