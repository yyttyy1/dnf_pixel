// Use the production settings and capture methods with the keyboard edge supplied by the probe.
using System;
using System.IO;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Input
{
    internal sealed partial class RecordedBindings
    {
        internal bool Waiting => releaseKey;
        internal bool Taking => !releaseKey && captureAction==InputActionId.Tidehart;
    }
}

static partial class Check
{
    static void Fences()
    {
        var game=Adventurer(false,false);
        var keys=new InputRouter(new InputSettingsStore("synthetic/异步录入.json"));
        var controls=new CampaignControls(game,keys);
        var world=controls.OpenWorld(Mask("broken"),Mask("repaired"));
        var ui=new RecordedBook(game,keys);
        var bindings=new RecordedBindings(keys);
        bool openKeys=false, release=false;
        void Fence() { release=true; world.Freeze(); controls.Flush(); }
        keys.Changed+=Fence;
        bindings.Opened+=world.Freeze;
        // BIND_HOOK
        bool Preferences()
        {
            // KEY_LAYER
            return false;
        }
        void Key(InputKey key=InputKey.None, bool held=false)
        {
            Down.Clear(); Held.Clear();
            if (key!=InputKey.None) { Down.Add(key); if (held) Held.Add(key); }
            if(!Preferences()) world.Frame(17,false);
            ui.Sync();
        }
        void Release() { Key(); Key(); Key(); }
        string original=ProfileCodec.Encode(game.P);
        ui.ShowJournal(world);
        var first=ui.JournalChoice;
        Key(InputKey.Z);
        Need(game.HasJournalPin && world.Panel==0,"pin");
        world.Shortcut(3); ui.Sync();
        Key(InputKey.X); Key(InputKey.Z,true);
        Need(game.Chorus.Open && bindings.Capturing,"entry route");
        for(int i=0;i<4;i++) Key(InputKey.Z,true);
        Need(release && bindings.Waiting && !bindings.Conflict,"entry held re-captured");
        Release(); Need(bindings.Taking,"capture after release");
        bindings.Capture(InputKey.C);
        for(int i=0;i<4;i++) Key(InputKey.Z,true);
        Need(bindings.Waiting && bindings.Conflict && keys.Profile.Resolve(InputKey.C)==Jump,"conflict leaked");
        Release(); Key(InputKey.Z); Need(bindings.IsOpen && !bindings.Conflict,"default cancel");
        Release(); Key(InputKey.Z); Release(); Need(bindings.Taking,"retry capture");
        bindings.Capture(InputKey.K);
        Key(InputKey.K,true); Release(); Key(InputKey.Escape,true);
        Need(!bindings.IsOpen && game.Chorus.Open && world.Panel==3,"Esc escaped settings");
        for(int i=0;i<4;i++) Key(InputKey.Escape,true);
        Need(game.Chorus.Open && world.Panel==3,"closing hold leaked");
        Release(); Key(InputKey.Escape); Need(!game.Chorus.Open && world.Panel==3,"close chorus");
        Key(InputKey.Z); Need(game.Book.Reviewing,"review");
        Edges(keys,Pause,None,Interact); world.Frame(17,false); ui.Sync();
        Need(!game.Book.Reviewing && world.Panel==3 && original==ProfileCodec.Encode(game.P),"review cancel");
        Key(InputKey.Escape); ui.ShowJournal(world);
        Need(ui.JournalChoice==first && game.HasJournalPin,"tracking lost");
        Key(InputKey.K); Need(game.HasJournalPin && world.Panel==4,"K leaked");
        Key(InputKey.Z);
        Need(!game.HasJournalPin && world.Panel==0 && original==ProfileCodec.Encode(game.P),"cleanup");
        Need(new InputRouter(new InputSettingsStore("synthetic/异步录入.json")).Profile.Resolve(InputKey.K)==HartEdge,"rebind missing");
        Console.WriteLine("PASS J34 panel chain: journal pin / X / Z held / C collision / held Z ignored / default cancel / K saved / held Esc fenced / review Esc+Z / unpin; same profile");
    }
}
