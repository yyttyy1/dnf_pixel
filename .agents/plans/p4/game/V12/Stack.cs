using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;
using HartKey = DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class RecordedBook
    {
        WorldDriver world;
        internal void ShowJournal(WorldDriver owner)
        {
            world = owner;
            world.Shortcut(4);
            SyncPanel();
        }
        internal void Sync() => SyncPanel();
        internal string JournalChoice => journalRows[journalIndex].Id;

    }
}

static partial class Check
{
    const InputActionId HartEdge = HartKey.Tidehart;
    static byte[] Mask(string id) => File.ReadAllBytes(id+".bytes");
    static Campaign Adventurer(bool chorus=true,bool eligible=true)
    {
        var root=Directory.CreateDirectory("synthetic/trip-"+(++serial));
        if(eligible) ExpeditionFixture.Open(config,root.FullName,new ExpeditionOwner("p108","default"),"summoner");
        var c=new Campaign(config,Path.Combine(root.FullName,"save.json"),"summoner");
        if(!eligible) c.Service.AddExperience(c.P,config.progression.Take(49).Sum(p=>p.expToNext));
        Equip(c);
        if (chorus)
        {
            c.Chorus.Show(); for (int i=1;i<=3;i++) c.Chorus.Pick(i);
            c.Book.Reset();
        }
        return c;
    }
    static void Edges(InputRouter keys, InputActionId press, InputActionId hold=None, InputActionId other=None)
    {
        Down.Clear(); Held.Clear();
        if (press!=None) Down.Add(keys.Profile.GetKey(press));
        if (other!=None) Down.Add(keys.Profile.GetKey(other));
        if (hold!=None) Held.Add(keys.Profile.GetKey(hold));
    }

    static void Journal(InputRouter keys)
    {
        var c=Adventurer(false,false); var controls=new CampaignControls(c,keys);
        var world=controls.OpenWorld(Mask("broken"),Mask("repaired"));
        var ui=new RecordedBook(c,keys);
        string before=ProfileCodec.Encode(c.P);
        void Tap(InputActionId id) { Edges(keys,id); world.Frame(17,false); ui.Sync(); }
        ui.ShowJournal(world);
        string choice=ui.JournalChoice;
        Tap(BasicAttack); Tap(HartEdge);
        Need(world.Panel==4 && ui.JournalChoice==choice && !c.Chorus.Open && !c.HasJournalPin,"journal input leaked to chorus");
        Tap(Interact);
        Need(world.Panel==0 && c.HasJournalPin && c.JournalLead.Id==choice,"real journal track");
        world.Shortcut(3); ui.Sync(); Tap(BasicAttack);
        Need(world.Panel==3 && c.Chorus.Open && c.HasJournalPin,"skill page not exclusive");
        Tap(MoveDown); Tap(Interact);
        Need(c.Chorus.Selected(0) && c.JournalLead.Id==choice,"chorus input changed journal");
        Tap(Pause); Need(world.Panel==3 && !c.Chorus.Open,"escape left both pages");
        Tap(Pause); ui.ShowJournal(world);
        Need(ui.JournalChoice==choice,"lost tracking");
        Tap(Interact);
        Need(world.Panel==0 && !c.HasJournalPin && c.Chorus.Selected(0) && ProfileCodec.Encode(c.P)==before,"journal cleanup/profile changed");
        Console.WriteLine("Journal: track → skill → chorus toggle → escape twice → untrack, no cross-input or profile writes");
    }

    static void Hunts(InputRouter keys)
    {
        var c=Adventurer();
        // Fixture: mark the four rumors resolved on the disposable seat, then use the real site menu.
        foreach(var row in CampaignTables.Ledger.Where(r=>r.Kind=="hidden")) c.P.claimedRewards.Add(row.RewardId);
        c.Refresh();
        Need(c.Rumors.Count==4,"rumor fixture");
        var controls=new CampaignControls(c,keys);
        for(int i=1;i<=4;i++)
        {
            Need(c.OpenSite(c.Rumors.Chapter(i).Site) && c.HuntOffer?.Chapter==i,"elite site "+i);
            c.PickSiteRow(1);
            var b=c.Battle;
            Need(c.Hunt!=null && c.Chorus.Supported && b.PetVariants==7 && b.Tide.Enabled,"elite admit "+i);
            Frame(controls,InputKey.A); Frame(controls,InputKey.K);
            Need(b.Mp==32 && b.Tide.Waiting,"elite first press");
            for(int n=0;n<38;n++) Frame(controls,held:InputKey.RightArrow);
            Frame(controls,InputKey.K);
            Need(b.Tide.EchoPending,"elite second press");
            c.Leave(); controls.Flush();
            Need(c.Hunt==null && b.Tide.Phase=="idle" && b.Summon.Active==0 && !c.HasSeal(i),"elite cleanup");
        }
        c=Adventurer(); controls=new CampaignControls(c,keys);
        Need(c.StartSoloTrial() && !c.Chorus.Supported && !c.Trial.Caster.Tide.Enabled && c.Trial.Caster.PetVariants==0,"trial off");
        float mana=c.Trial.Mp;
        Frame(controls,InputKey.K);
        Need(c.Trial.Mp==mana,"trial input");
        Console.WriteLine("Four optional hunts: chapter roster → site → 2 presses → retreat; no seal, no pending echo; solo trial gated");
    }


    static void Stack(InputRouter keys)
    {
        Journal(keys);
        Hunts(keys);
        KeyboardRun.Verify(config);
        Check39.Run(); Check95.Run(); Check40.Run(); Check82.Run();
    }
}
