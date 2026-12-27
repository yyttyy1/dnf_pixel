// Console fixture. Drive the real action router from a remapped skill page into a range.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.SummonTactics;
using static DnfPixel.Input.InputActionId;

internal static class KeyboardRun
{
    static void Need(bool ok, string label) { if (!ok) throw new Exception("P80 input: "+label); }

    internal static void Verify(CombatConfig config)
    {
        var path = Path.GetFullPath("keyboard/save.json");
        var c = new Campaign(config, path, "summoner");
        c.Service.AddExperience(c.P,config.progression.Take(49).Sum(x=>x.expToNext));
        var keys = new InputRouter(new InputSettingsStore(Path.GetFullPath("keyboard/keys.json")));
        Need(keys.Assign(SkillSlotF,InputKey.K,BindingConflictResolution.Swap).Changed,"bind K");
        Need(keys.Assign(SkillSlotH,InputKey.J,BindingConflictResolution.Swap).Changed,"bind J");
        var world = new CampaignControls(c,keys).OpenWorld(File.ReadAllBytes("Assets/Resources/TownV02/broken.bytes"),
            File.ReadAllBytes("Assets/Resources/TownV02/repaired.bytes"));
        void Key(InputKey key=InputKey.None, bool blocked=false, float ms=CombatFrameClock.TickMs)
        {
            UnityKeyboardAdapter.Down = new[]{key};
            world.Frame(ms,blocked);
            UnityKeyboardAdapter.Down = Array.Empty<InputKey>();
        }
        Need(c.OpenSite("dojo"),"open dojo");
        Key(InputKey.Z); Key(InputKey.DownArrow,true);
        Need(world.Panel==3 && c.Book.Cursor==0,"blocked key leaked to book");
        Key(InputKey.DownArrow); Key(InputKey.Z); Key(InputKey.Z);
        Key(InputKey.J); Key(InputKey.DownArrow); Key(InputKey.DownArrow); Key(InputKey.Z); Key(InputKey.Z);
        Key(InputKey.Escape);
        string saved = File.ReadAllText(path);
        Need(c.OpenSite("dojo"),"reopen dojo");
        Key(InputKey.UpArrow); Key(InputKey.Z); Key(InputKey.Z);
        Need(c.Range?.Mode==RangeMode.Relay && c.Range.Slot(0)==OrderState.Arc && c.Range.Slot(2)==OrderState.Wall,
            "loadout to range");
        var heard = new List<string>();
        c.AudioCue = (id,ms)=>heard.Add(id);
        Key(InputKey.A); Key(InputKey.F);
        Need(c.Battle.Summon.Orders.ArcWindup==0,"old F leaked");
        Key(InputKey.K,false,1); Key();
        Need(c.Battle.Summon.Orders.ArcWindup==18 && c.Battle.OrderArt.Fox(c.Battle.Summon,0,0).Visible,
            "buffered K did not paint fox");
        for(int i=0;i<18;i++) Key();
        Need(c.Battle.Summon.Orders.ReturnTicks==120,"return window");
        Key(InputKey.Escape); Key(InputKey.K); Key(InputKey.Escape);
        Need(c.Battle.Summon.Orders.ReturnTicks==120,"pause consumed recall");
        Key(InputKey.K);
        Need(heard.Count(id=>id=="V12FoxCast")==1 && heard.Count(id=>id.StartsWith("V12FoxBack"))==1 &&
            c.Battle.OrderArt.Hook(c.Battle.Summon,out _) && c.Feedback.Recent.Any(m=>m.Id.StartsWith("V12FoxBack")),
            "return sound, caption and hand must coincide");
        Key(InputKey.D); Key(InputKey.J);
        for(int i=0;i<24;i++) Key();
        Need(c.Battle.Summon.Orders.WallTicks==144 && c.Battle.OrderArt.Barrier(c.Battle.Summon,false).Visible &&
            heard.Count(id=>id=="V12StoneCast")==1,"wall sound and art");
        for(int i=0;i<120 && !c.Range.Done;i++) Key(ms:100);
        Need(c.Defeated,"stopping early must fail");
        Key(keys.Profile.GetKey(Retry));
        Need(c.Range.Time==0 && c.Range.Spent==0 && c.Feedback.Recent.Count==0 &&
            c.Battle.Summon.Orders.WallTicks==0 && c.Range.Cooldown(0)==0,"retry leaked prior range");
        for(int i=0;i<110 && !c.Range.Done;i++) Key(ms:100);
        Key(InputKey.Z);
        Need(c.Walking && c.Range==null && c.Battle==null && saved==File.ReadAllText(path),"range changed save");
        Console.WriteLine("PASS P80 keyboard: dojo K/J -> relay -> buffered input, pause, fox recall, wall, HUD, sound, retry, town; no save change");
    }
}
