using System;
using System.IO;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.MistCrossing;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;
using static DnfPixel.MistCrossing.PilotEncounter;
using Signal = DnfPixel.MistCrossing.Signal;

static class MapReplay
{
    const string Maps = "Assets/Resources/TownV02/Mist/";
    static void Require(bool ok, string message) { if (!ok) throw new Exception(message); }
    static void Press(MistVoyage v) { v.Input(false,false); v.Input(true,true); }
    static void Tick(MistVoyage v, MistRooms rooms, int x=0, int y=0, bool hit=false, bool light=false)
    {
        bool Down(InputActionId key) => key == BasicAttack && hit || key == Interact && light;
        bool Held(InputActionId key) => key == MoveLeft && x<0 || key == MoveRight && x>0 ||
            key == MoveUp && y<0 || key == MoveDown && y>0 || Down(key);
        rooms.Step(v,CombatFrameClock.TickMs, Down, Held);
    }
    static void WinCrew(MistVoyage v, MistRooms rooms)
    {
        var c = rooms.Crew;
        for (int t=0; t<10000 && v.Fighting; t++)
        {
            int x = (int)(c.Foe.X - rooms.Room.X);
            int y = (int)(c.Foe.Y - rooms.Room.Y);
            bool near = Math.Abs(x)<50 && Math.Abs(y)<10;
            Tick(v, rooms, Math.Abs(x)>44 || Math.Sign(x)!=rooms.Room.Facing ? Math.Sign(x):0,
                Math.Abs(y)>4 ? Math.Sign(y):0,near && t%14==0);
        }
        Require(c.Won && v.Signal != Signal.None,"crew never won: "+c.Name+" hp="+c.Foe.Health);
    }
    // P44's opening-window strategy, driving the actual map input dispatcher.
    static void WinPilot(MistVoyage v, MistRooms rooms, bool summoner)
    {
        var p=rooms.Pilot.Pilot;
        var room=rooms.Room;
        for (int t=0; t<18000 && v.Fighting; t++)
        {
            int a=p.Age-p.OpenAt;
            bool locked=p.Age>=LockAt+18 && a<0;
            int to=locked || p.Stage==PilotStage.Open ? BossX-68*p.Facing : BossX+68*p.Facing;
            int lane=locked && p.GapVisible ? p.GapY : locked && p.ShowLane ? (p.LaneY<BossY?557:449) : BossY;
            int dx=Math.Abs(room.X-to)>4 ? Math.Sign(to-room.X) : 0;
            if (a>=0 && a<Opening && room.Facing!=p.Facing) dx=p.Facing;
            Tick(v,rooms,dx,Math.Abs(room.Y-lane)>2 ? Math.Sign(lane-room.Y):0,
                a==66 || a==150 || summoner && a==196, p.Age==LockAt+20 && (v.Route==Route.Cable || p.Phase==2));
        }
        Require(p.Result==PilotResult.Victory && v.Phase==MistPhase.Record,"pilot victory");
    }
    static void Play(CombatConfig config,string job)
    {
        string root = Path.GetFullPath("test_"+job);
        var owner = new ExpeditionOwner("p42","default");
        var service = ExpeditionFixture.Open(config,root,owner,job);
        string path = service.StorageDescription;
        var game = new Campaign(config,path,job);
        Require(EchoLedger.Open(game.P),"not eligible");
        game.Sides = new SideStore(game.Service,"default",13);
        string before = ProfileCodec.Encode(game.P), after = null;
        foreach (int dx in new[]{-176,176})
        {
            var receipt = new MistRecord(game.Sides);
            using var v = new MistVoyage(File.ReadAllBytes(Maps+"mist-west.bytes"),File.ReadAllBytes(Maps+"mist-east.bytes"),true);
            var rooms = new MistRooms(game);
            v.Move(dx,0); v.Move(0,-56); Press(v); Press(v);
            rooms.Start(v);
            Require(rooms.Crew?.Route == v.Route && rooms.Crew.Signal == Signal.None,"route handoff");
            for (int t=0; t<6000 && v.Fighting; ++t) Tick(v,rooms);
            Require(rooms.Crew.Lost && v.Phase==MistPhase.Retry,"crew defeat");
            var last = rooms.Room;
            rooms.Clear(); Press(v); rooms.Start(v);
            Require(rooms.Room != last && rooms.Crew.Route == v.Route,"fresh retry");
            WinCrew(v,rooms); rooms.Clear();
            v.Move(0,-48); v.Move(-dx,0); Press(v); v.Move(0,-64); Press(v); Press(v);
            rooms.Start(v);
            Require(rooms.Pilot?.Pilot.Signal == v.Signal && rooms.Pilot.Pilot.Route == v.Route,"pilot handoff");
            for (int t=0; t<3000 && v.Fighting; ++t) Tick(v,rooms);
            Require(rooms.Pilot.Result==PilotResult.Defeat && v.Phase==MistPhase.Retry,"pilot defeat");
            rooms.Clear(); receipt.Save(v);
            Require(ProfileCodec.Encode(game.P)==(after??before),"premature receipt");
            Press(v); rooms.Start(v);
            Require(rooms.Pilot.Pilot.Tick==0 && rooms.Pilot.Pilot.Signal==v.Signal,"reset signal");
            WinPilot(v,rooms,game.Summoner); rooms.Clear();
            if (dx<0)
            {
                string lockPath = path+".side.pending.writer";
                using (File.Open(lockPath,FileMode.CreateNew,FileAccess.ReadWrite,FileShare.None))
                {
                    receipt.Save(v); Press(v); v.Input(false,false,true);
                    Require(v.Phase == MistPhase.Record && game.Sides.Pending && !game.Sides.State.MistSail,"write failure");
                }
            }
            receipt.Save(v);
            Require(v.Phase == MistPhase.Complete && game.Sides.State.FerryLamp,"receipt retry");
            Press(v); Require(v.Exit == Exit.Quay && v.Signal==Signal.None,"exit");
            var disk = ExpeditionFixture.Reload(config,root,owner,job);
            Require(new SideStore(disk,"default",13).State.MistSail,"lost receipt");
            if (after==null) after = ProfileCodec.Encode(disk.Profile);
            Require(after==ProfileCodec.Encode(disk.Profile),"changed on replay");
            var noSail = disk.Profile.Clone();
            Require(noSail.unlockedFeatures.Remove("cosmetic.adventure.default.mist_crossing.first") &&
                ProfileCodec.Encode(noSail)==before,"unexpected reward or progression change");
        }
        Console.WriteLine("PASS "+job+" both routes: crew/pilot defeat, retry, manual combat commands, lock/retry, repeat, exact profile");
    }
    static void Main()
    {
        VoyageChecks.Verify(Maps);
        var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions {IncludeFields=true});
        Play(config,CharacterClassCatalog.Swordsman); Play(config,CharacterClassCatalog.Summoner);
    }
}
