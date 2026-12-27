namespace DnfPixel.SideAdventures
{
    public enum SideActivity { MistCrossing = 13, LanternWalk = 14, MirrorHall = 15 }
    public enum LanternScene { Off, CopperLeaf, PaperKite }
    public enum SideResult { Rejected, Retry, Applied, AlreadyApplied }

    // Display consumers only see confirmed choices on the active character.
    public readonly struct SideState
    {
        public readonly string CharacterId;
        public readonly bool MistSail, LanternUnlocked, MirrorBadge, QingTang06A;
        public readonly LanternScene Scene;
        public bool FerryLamp => MistSail;

        public SideState(string characterId, bool mistSail, bool lanternUnlocked, bool mirrorBadge,
            LanternScene scene, bool qingTang06A)
        {
            CharacterId = characterId;
            MistSail = mistSail;
            LanternUnlocked = lanternUnlocked;
            MirrorBadge = mirrorBadge;
            Scene = lanternUnlocked ? scene : LanternScene.Off;
            QingTang06A = lanternUnlocked && qingTang06A;
        }
    }

    public interface ISideKeepsakes
    {
        SideState State { get; }
        bool Pending { get; }
        SideResult FinishSolo(SideActivity activity, string runId, bool cleared, bool practice);
        SideResult Choose(LanternScene scene, bool qingTang06A);
        SideResult Retry();
    }
}
