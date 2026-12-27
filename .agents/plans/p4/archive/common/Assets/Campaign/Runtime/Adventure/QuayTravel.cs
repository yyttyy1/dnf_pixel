using System;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    // Neither the selected entrance nor the current map belongs to the character profile.
    internal sealed partial class WorldDriver
    {
        internal QuayWalk Quay { get; private set; }
        internal string MapId => Quay?.Map.mapId ?? "dusk_town";
        internal Func<QuayWalk> LoadQuay;
        internal Func<bool,TownWalkV02> LoadTown;
        internal Action TravelFence, TitleRetry;
        internal Action<bool> SouthGate;
        internal int Destination { get; private set; } = -1;
        internal int Prompt { get; private set; } = -1;
        internal int Option { get; private set; }
        internal bool AtQuay => Quay != null;
        internal bool SouthRingOpen => EchoLedger.Open(game.P) || game.ReadSummit().Ready;
        internal bool TravelOpen => Prompt >= 0 || Departing;
        internal bool Animate = true, HasLight;
        internal bool Departing => departure >= 0;
        internal double Millis { get; private set; }
        internal int DepartureFrame => 40 + (int)(elapsed / 50);
        internal int ArrivalFrame => arrived && elapsed < 600 ? 52 + (int)(elapsed / 50) : -1;
        int departure = -1;
        double elapsed;
        bool arrived;
        internal bool DoorResult => AtQuay && entered >= 0 && !game.Pending && game.Cleared && (!game.InTrial || game.Ended);
        internal bool CanRescue => controls.Paused && game.Walking && !TravelOpen && Panel == 0;
        int entered = -1;
        bool waitRelease;
        bool Free => game.Walking && Panel == 0 && !controls.Paused;
        int NearDoor()
        {
            if (!Free) return -1;
            if (AtQuay) return Quay.Nearby();
            double x = Nav.X - 846, y = Nav.Y - 602;
            return x*x + y*y < 1600 && SouthRingOpen ? QuayMap.South : -1;
        }
        internal bool MarkDoor(int target)
        {
            if (!Free || TravelOpen || AtQuay || target < 0 || target > QuayMap.Summit || !SouthRingOpen) return false;
            game.StopTracking(); Destination = target;
            game.Message = "先到南街传送阵，去候钟埠后再沿金点走。";
            return true;
        }
        internal void UnmarkDoor()
        {
            Destination = -1; Quay?.PointTo(-1);
        }
        void BlockTravelInput()
        {
            waitRelease = keys.IsHeld(Interact);
            controls.Flush(); TravelFence?.Invoke();
        }
        internal void Touch(string id)
        {
            if (!Free || TravelOpen || waitRelease || id == null || id != Near) return;
            int gate = NearDoor();
            if (Party != null && (!Party.MayWalk || gate < QuayMap.Summit))
            {
                game.Message = AtQuay ? "单人回响，退组后可进。" : "集结中。请先前往南街阵，或离开队伍。";
                return;
            }
            if (gate < 0) { if (!AtQuay) game.OpenSite(id); return; }
            Prompt = gate; Option = 0; Motion.Reset(); BlockTravelInput();
        }
        internal void Decide(bool yes)
        {
            if (Prompt < 0 || waitRelease) return;
            int gate = Prompt; Prompt = -1;
            BlockTravelInput();
            if (Party != null) { Party.Decide(gate,yes && gate == NearDoor()); return; }
            if (!yes || gate != NearDoor()) return;
            if (gate >= QuayMap.Home && Animate && HasLight)
            {
                departure = gate; elapsed = 0; arrived = false;
                return;
            }
            Traverse(gate);
        }
        void Traverse(int gate)
        {
            if (gate != NearDoor()) return;
            if (gate == QuayMap.South)
            {
                try
                {
                    Nav.ValidateRing();
                    var next = LoadQuay();
                    next.PointTo(Destination);
                    Quay = next;
                }
                catch (Exception) { game.Message = "栈桥未接通，仍在南街。靠近阵心重试。"; return; }
                game.StopTracking(); FaceLanding(1); BlockTravelInput();
                arrived = true; elapsed = 0;
                game.Message = "南边的铜圈可随时回镇。";
            }
            else if (gate == QuayMap.Home) ReturnTown(false,false);
            else StartDoor(gate);
        }
        void StartDoor(int gate)
        {
            if (!Free || !AtQuay) return;
            if (gate == QuayMap.Summit)
            {
                var pass = game.ReadSummit();
                if (!pass.Ready) { game.Message = pass.Hint; return; }
                if (!game.StartSoloTrial()) return;
            }
            else if (!game.EnterEcho(gate)) { game.Message = "回响未开放，请回镇核对主线交付和角色。"; return; }
            entered = gate; Option = 1; UnmarkDoor(); Sync();
        }
        // All retries/withdrawals still go through Campaign. This is only the return address.
        void FaceLanding(int face)
        {
            Motion.Reset(face);
            SummonMotion?.Reset(face);
        }
        void AfterRoom()
        {
            if (AtQuay && entered >= 0)
            {
                Quay.Land(entered); FaceLanding(entered < 2 ? -1 : 1);
                entered = -1; BlockTravelInput();
            }
            else if (!AtQuay) { Nav.Reset(); Motion.Reset(1); }
        }
        internal void OnHomecoming(bool first)
        {
            if (!AtQuay) { SouthGate?.Invoke(first); return; }
            if (!first) return; // already cleared: ChooseExit owns the selected return address
            Sync();
            if (ReturnTown(true,true)) SouthGate?.Invoke(true);
        }
        internal void ChooseExit(int choice)
        {
            if (!DoorResult || controls.Paused || (uint)choice > 2) return;
            int gate = entered;
            game.Confirm(); // existing trial confirmation or LeaveEcho; never pays a new receipt
            Sync();
            if (!Free || !AtQuay) return;
            if (choice == 0) StartDoor(gate);
            if (choice == 2 && ReturnTown(false,false) && gate == QuayMap.Summit) SouthGate?.Invoke(false);
        }
        internal void Rescue()
        {
            if (!CanRescue || Party != null) return;
            controls.SetPaused(false);
            ReturnTown(true,true);
        }
        internal bool LeaveQuay() => Party == null && (!AtQuay || ReturnTown(false,false));
        bool ReturnTown(bool spawn, bool titleOnFailure)
        {
            if (!Free) return false;
            BlockTravelInput();
            try
            {
                var next = LoadTown(spawn);
                if (next == null) throw new InvalidOperationException();
                Nav = next;
            }
            catch (Exception)
            {
                game.Message = "暮铃镇暂时无法载入。可原地重试，或暂停后脱困。";
                if (titleOnFailure) TitleRetry?.Invoke();
                return false;
            }
            entered = -1; Quay = null; UnmarkDoor(); game.StopTracking();
            arrived = !spawn; elapsed = 0;
            FaceLanding(spawn ? 1 : -1);
            game.Message = spawn ? "已回到暮铃镇南门。" : "已回到南街。";
            return true;
        }
        bool TravelFrame(float ms)
        {
            if (!controls.Paused && game.Walking)
            {
                Millis += ms; elapsed += ms;
                if (game.TrackedSite != null && Destination >= 0) UnmarkDoor();
                if (Departing)
                {
                    if (elapsed >= 600)
                    {
                        int target = departure; departure = -1;
                        Traverse(target);
                    }
                    return true;
                }
            }
            if (waitRelease)
            {
                waitRelease = keys.IsHeld(Interact);
                if (waitRelease) { controls.Flush(); return true; }
            }
            if ((!TravelOpen && !DoorResult) || controls.Paused) return false;
            keys.Poll();
            try
            {
                int count = TravelOpen ? 2 : 3;
                if (keys.IsPressed(Pause)) { if (TravelOpen) Decide(false); else ChooseExit(1); }
                else if (keys.IsPressed(Interact)) { if (TravelOpen) Decide(Option == 0); else ChooseExit(Option); }
                else if (keys.IsPressed(MoveLeft) || keys.IsPressed(MoveUp)) Option = (Option + count - 1)%count;
                else if (keys.IsPressed(MoveRight) || keys.IsPressed(MoveDown)) Option = (Option + 1)%count;
                else if (keys.IsPressed(Mute)) controls.ToggleSound?.Invoke();
                return true;
            }
            finally { keys.ClearUnconsumed(); }
        }
    }
}
