using System;
using DnfPixel.Progression;
using DnfPixel.World;

namespace M4.SoloTrial
{
    // Review-only extension to the isolated gate. Ending still reports PendingReview.
    public sealed partial class TrialGate
    {
        public const string CompletionFlag = "ending:" + ChapterGraph.Trial;

        private GameProfile sourceProfile;
        private string sourcePayload, pendingEnding;

        // Active includes the exact ChapterStep instance. Leaving by the route also revokes ownership.
        private bool OwnsVictory => Active && visit.NodeId == ChapterGraph.Trial &&
            visit.Action == ChapterAction.EnterTrial && room.State == TrialState.Cleared && room.BossHp == 0 &&
            service.ActiveAdventures == 1 && service.Profile == sourceProfile;

        public string PendingEndingId => OwnsVictory ? pendingEnding : null;

        // Called only from this gate's TryDrain, immediately after the private room dequeues an event.
        private void ObserveEnding(string signal)
        {
            if (pendingEnding == null && OwnsVictory && signal == room.Elapsed + ":Victory:" + ChapterGraph.Trial &&
                !sourceProfile.world.worldFlags.Contains(CompletionFlag))
                pendingEnding = Guid.NewGuid().ToString("N");
        }

        // The request is a handle to this visit, never evidence by itself. Only the flag survives reload.
        public bool TryRecordEnding(string requestId, out string message)
        {
            if (string.IsNullOrEmpty(requestId) || requestId != PendingEndingId)
            {
                message = "本次试炼没有对应的待保存胜利";
                return false;
            }
            bool saved = service.TryCommitAtomic(candidate => {
                // Check again under the service lock. The source is mutable even if the reference is unchanged.
                if (requestId != PendingEndingId || candidate.world.worldFlags.Contains(CompletionFlag) ||
                    ProfileCodec.Encode(candidate) != sourcePayload)
                    return "试炼或档案已变更，请重新进入";
                candidate.world.worldFlags.Add(CompletionFlag);
                return null;
            }, out message);
            if (saved) pendingEnding = null;
            return saved;
        }
    }
}
