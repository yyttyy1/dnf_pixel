using System;
using DnfPixel.SideAdventures;

namespace DnfPixel.LanternWalk
{
    // A commission is a suggestion for the next ferry menu. Only Choose writes a display preference.
    internal sealed class LanternTown
    {
        readonly ISideKeepsakes store;
        readonly string owner;
        string retryRun;
        bool draftKite, failed;
        LanternScene draftScene;
        bool draftSuit;

        internal LanternTown(ISideKeepsakes store)
        {
            this.store = store ?? throw new ArgumentNullException(nameof(store));
            owner = store.State.CharacterId;
        }

        internal bool Owns(ISideKeepsakes current) => current == store && owner == store.State.CharacterId;
        internal bool Open { get; private set; }
        internal bool Decorating { get; private set; }
        internal bool Accepted { get; private set; }
        internal bool KiteFirst { get; private set; }
        internal bool DraftKite => draftKite;
        internal bool Unlocked => store.State.LanternUnlocked;
        internal bool Failed => failed;
        internal LanternScene Scene => !Open || failed ? store.State.Scene : draftScene;
        internal bool Suit => !Open || failed ? store.State.QingTang06A : draftSuit;
        internal string Target => KiteFirst ? "纸鸢 → 铜叶" : "铜叶 → 纸鸢";

        internal bool Begin()
        {
            if (store.Pending || !Owns(store)) return false;
            Open = true;
            Decorating = failed = false;
            draftKite = KiteFirst;
            draftScene = draftKite ? LanternScene.PaperKite : LanternScene.CopperLeaf;
            draftSuit = store.State.QingTang06A;
            return true;
        }

        internal void Close() => Open = Decorating = failed = false;

        internal void ToggleOrder()
        {
            if (!Open || Decorating) return;
            draftKite = !draftKite;
            draftScene = draftKite ? LanternScene.PaperKite : LanternScene.CopperLeaf;
        }

        internal bool Accept()
        {
            if (!Open || Decorating || !Owns(store) || store.Pending) return false;
            Accepted = true;
            KiteFirst = draftKite;
            Close();
            return true;
        }

        internal bool Decorate()
        {
            if (!Open || !Unlocked || !Owns(store) || store.Pending) return false;
            Decorating = true;
            ResetDraft();
            return true;
        }

        void ResetDraft()
        {
            failed = false;
            draftScene = store.State.Scene;
            draftSuit = store.State.QingTang06A;
        }

        internal void CycleScene()
        {
            if (!Open || !Decorating) return;
            if (failed) ResetDraft();
            draftScene = draftScene switch {
                LanternScene.Off => LanternScene.CopperLeaf,
                LanternScene.CopperLeaf => LanternScene.PaperKite,
                _ => LanternScene.Off
            };
        }

        internal void ToggleSuit()
        {
            if (!Open) return;
            if (failed) ResetDraft();
            draftSuit = !draftSuit;
        }

        internal string Draft => Name(draftScene) + " · " + Outfit(draftSuit);
        internal static string Name(LanternScene scene) => scene switch {
            LanternScene.CopperLeaf => "铜叶", LanternScene.PaperKite => "纸鸢", _ => "关灯"
        };
        internal static string Outfit(bool suit) => suit ? "节装" : "常装";

        internal bool Save()
        {
            if (!Open || !Decorating || !Owns(store) || !Unlocked || store.Pending) return false;
            var result = store.Choose(draftScene, draftSuit);
            if (result != SideResult.Applied && result != SideResult.AlreadyApplied)
            {
                // Show the last saved look. Confirm again to retry exactly the proposed pair.
                failed = true;
                return false;
            }
            Close();
            return true;
        }

        internal bool Finish(LanternEnding ending, string run, bool practice, out string message)
        {
            message = "巡灯记录不符，请保留本局。";
            if (!Owns(store) || string.IsNullOrWhiteSpace(run) || Open ||
                (ending != LanternEnding.Guarded && ending != LanternEnding.Reclaimed && ending != LanternEnding.Uncovered))
                return false;
            // The common recovery screen can finish the same persisted receipt after a forced evacuation.
            if (retryRun != null && !store.Pending && Unlocked) retryRun = null;
            if (retryRun != null && (run != retryRun || practice)) return false;
            if (store.Pending && retryRun == null) return false;
            if (practice) { message = "练习结束，本次不记入灯会。"; return true; }
            var result = retryRun != null && store.Pending ? store.Retry()
                : store.FinishSolo(SideActivity.LanternWalk, run, true, false);
            if (result == SideResult.Retry)
            {
                retryRun = run;
                message = "未能记下巡灯结果，请再次举灯保存后返程。";
                return false;
            }
            if ((result != SideResult.Applied && result != SideResult.AlreadyApplied) || !Unlocked) return false;
            retryRun = null;
            Accepted = KiteFirst = false;
            message = "举灯归来！回暮铃镇公告栏，可布置铜叶、纸鸢，也可为青棠换装。";
            return true;
        }
    }
}
