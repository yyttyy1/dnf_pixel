// .NET-only owner of the recorded V15 lobby, quay controller and mirror panel.
using System;
using System.IO;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;

namespace Stage
{
    static class Input { internal static string compositionString=""; }
}

namespace DnfPixel.Adventure
{
    public sealed partial class ViewGame
    {
        enum AtlasPage { Closed, Lobby }
        enum VisitPage { Closed }
        AtlasPage atlas;
        VisitPage visitPage;
        const string Root="Assets/";
        const string RosterName="演武";
        static readonly JsonSerializerOptions json=new() { IncludeFields=true };
        bool focused=true,release,openKeys,settingsOpen;
        bool PracticeActive=>false;
        string lobbyNick,lobbyHostIPs,lobbyRoom="镜房",lobbyPort,lobbyAddress,path;
        class Binding { internal bool IsOpen; }
        Binding bindings=new();
        CombatConfig config;
        GameProfile P=>game.P;
        readonly TownCanvas pier=new();
        void LobbyBackground(bool active) { }
        void LobbyConnect(bool host)=>throw new Exception("wrong lobby");
        void SetAtlas(AtlasPage page)=>atlas=page;
        void ToggleSfx() { }
        void EnterPause()=>Fence();
        void TouchSite()=>world.Touch(world.Near);
        void Fence() { release=true; world?.Freeze(); controls.Flush(); }
        bool PreferencesFrame()
        {
            if (!focused) return true;
            if (release) { release=MenuKeys.Held(); return true; }
            return controls.Paused || settingsOpen || openKeys || bindings.IsOpen;
        }
        FileStream Lock()=>new FileStream(path+".writer",FileMode.OpenOrCreate,FileAccess.Write,FileShare.None);
        void Host()
        {
            game=new Campaign(config,path);
            keys=new InputRouter(new InputSettingsStore(path+".input"));
            controls=new CampaignControls(game,keys);
            world=controls.OpenWorld(TownCanvas.Bytes("broken"),TownCanvas.Bytes("repaired"));
            world.LoadTown=pier.PrepareTown;
            world.LoadQuay=pier.PrepareQuay;
            world.TravelFence=Fence;
        }
        void Street()
        {
            world.Nav.Move(0,602-world.Nav.Y,false,false);
            world.Nav.Move(846-world.Nav.X,0,false,false);
            if (world.Near!="south_ring") throw new Exception("failed to reach the south gate");
        }
    }
}
