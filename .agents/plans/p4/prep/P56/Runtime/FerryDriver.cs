using System;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class WorldDriver
    {
        internal readonly FerryRoutes Ferries = new FerryRoutes();
        internal Func<bool> PreferKite;
        internal bool FerryMenu { get; private set; }
        internal bool FerryAway => Ferries.Current != null;
        internal int FerryRow { get; private set; }
        internal int FerryOption { get; private set; }
        internal bool FerrySign => AtQuay && Quay.FerryConnected && Ferries.Count != 0 &&
            FerrySolo && EchoLedger.Open(game.P);
        bool FerryNear => Free && FerrySign && Quay.CanTouchFerry();
        bool kiteFirst, drawFailed;

        void OpenFerryMenu()
        {
            if (!FerryNear || TravelOpen) return;
            FerryMenu = true;
            try { kiteFirst = PreferKite?.Invoke() == true; }
            catch (Exception) { kiteFirst = false; }
            PickFerry(0);
            FaceLanding(Motion.Frame.Face);
            BlockTravelInput();
        }

        internal void PickFerry(int index)
        {
            if (!FerryMenu || waitRelease || (uint)index >= Ferries.Count) return;
            FerryRow = index;
            FerryOption = Ferries[index].Id == FerryBoard.Lantern && kiteFirst ? 1 : 0;
        }

        internal void PickFerryOption(int option)
        {
            if (!FerryMenu || waitRelease || (uint)option >= Ferries[FerryRow].Options.Length) return;
            FerryOption = option;
            if (Ferries[FerryRow].Id == FerryBoard.Lantern) kiteFirst = option == 1;
        }

        internal void DecideFerry(bool accept)
        {
            if (!FerryMenu || waitRelease) return;
            FerryMenu = false;
            BlockTravelInput();
            if (!accept || !FerryNear) return;
            if (!Ferries.TryOpen(FerryRow, FerryOption))
            {
                game.Message = "这趟船暂时停航，请留在埠内，稍后再试。";
                return;
            }
            UnmarkDoor();
            arrived = false;
        }

        internal void DrawFerry()
        {
            if (drawFailed) return;
            try { Ferries.Visit.Draw(); }
            catch (Exception) { drawFailed = true; } // Only Update may switch maps.
        }

        void VisitFrame(float ms)
        {
            FerryExit exit = FerryExit.Quay;
            bool failed = drawFailed;
            if (!failed)
            {
                try { exit = Ferries.Visit.Step(ms); }
                catch (Exception) { failed = true; }
            }
            if (exit == FerryExit.Stay) return;
            drawFailed = false;
            Ferries.Close();
            // Keep the loaded pier until town is fully staged, even on a forced evacuation.
            Quay.Land(QuayMap.Home);
            FaceLanding(1);
            BlockTravelInput();
            if (exit == FerryExit.Town) { ReturnTown(false, false); return; }
            game.Message = failed || exit != FerryExit.Quay ? "航程中断，已安全返埠。" : "已返埠。南栈桥可回暮铃镇。";
        }

        void FerryFrame(float ms)
        {
            keys.Poll();
            try
            {
                if (keys.IsPressed(Mute)) controls.ToggleSound?.Invoke();
                if (FerryAway) { VisitFrame(ms); return; }
                int n = Ferries.Count, m = Ferries[FerryRow].Options.Length;
                if (keys.IsPressed(Pause)) DecideFerry(false);
                else if (keys.IsPressed(Interact)) DecideFerry(true);
                else if (keys.IsPressed(MoveUp)) PickFerry((FerryRow + n - 1) % n);
                else if (keys.IsPressed(MoveDown)) PickFerry((FerryRow + 1) % n);
                else if (keys.IsPressed(MoveLeft)) PickFerryOption((FerryOption + m - 1) % m);
                else if (keys.IsPressed(MoveRight)) PickFerryOption((FerryOption + 1) % m);
            }
            finally { keys.ClearUnconsumed(); }
        }
    }
}
