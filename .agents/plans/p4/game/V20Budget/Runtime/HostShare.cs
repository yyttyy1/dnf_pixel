using System;
using System.IO;
using DnfPixel.P101;
using M4.SoloTrial;

namespace DnfPixel.Expedition
{
    // Opt-in synthetic observer only. Snapshot BOTH tickets at the first settlement
    // boundary, before either ACK. Never derive seeds from a reconnected client's view.
    public sealed partial class ExpeditionSession
    {
        internal WinStamp[] ReadBudgetPair(bool synthetic = false)
        {
            if (!synthetic || ledger.IsMirror || Party.Phase != QuayPhase.Settlement || JournalBlocked ||
                host.RunId != Party.RunId || Frame?.State != TrialState.Cleared || Frame.Step != 5 ||
                Frame.BossHp != 0 || pending.Length != 2) return null;
            var result = new WinStamp[2];
            try
            {
                for (int i = 0; i < result.Length; i++)
                {
                    var receipt = ExpeditionReceipt.Read(pending[i]);
                    if (receipt == null || receipt.Owner.Key != owners[i].Key || receipt.RunId != host.RunId ||
                        ledger.Pending(host.RunId, owners[i]) != pending[i]) return null;
                    result[i] = new WinStamp(owners[i], receipt.RunId, unchecked((long)seed), pending[i]);
                }
            }
            catch (Exception e) when (e is IOException || e is InvalidDataException || e is UnauthorizedAccessException)
            { return null; }
            return result;
        }
    }
}
