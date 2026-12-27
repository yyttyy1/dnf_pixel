// Extra assertions on the actual P83 trip, including P90 journal and a restart from a locked first win.
using System;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using static DnfPixel.Input.InputActionId;

internal sealed partial class VoyageProbe
{
    const string Night = "sail:" + FerryBoard.Mist;
    void CheckDiscovery()
    {
        Need(!game.ReadJournal().Tasks.Any(t => t.Id.StartsWith("sail:")) && !game.TrackJournal(Night), "spoiled ferry");
        Need(Profile==Before,"journal wrote before discovery");
    }

    void CheckTracking()
    {
        CheckDiscovery();
        Quay();
        var q=world.Quay;
        q.Move(0,164-q.Y); q.Move(408-q.X,0);
        Tap(Interact); Tap(Pause);
        Need(!world.FerryMenu && !world.FerryAway && world.AtQuay && world.LeaveQuay(),"cancel board and return");
        var lead=game.ReadJournal().Tasks.Single(t=>t.Id.StartsWith("sail:"));
        Need(lead.Id==Night && lead.CanTrack && !lead.Done && game.TrackJournal(Night) && game.OptionalLead.Site=="south_ring","track from town");
        Quay(); Frame();
        Need(world.Quay.FerryGuide && world.Quay.Route().Any() && world.QuayLead.Id==Night,"cross-map ferry route");
        world.CancelQuayLead();
        Need(!world.Quay.FerryGuide && !game.HasJournalPin && Profile==Before,"cancel ferry lead");
        Need(game.TrackJournal(Night),"re-track");
    }

    void CheckJournal()
    {
        var task=game.ReadJournal().Tasks.Single(t=>t.Id.StartsWith("sail:"));
        Need(task.Id==Night && task.Done && !task.CanTrack && !game.TrackJournal(Night),"completed pin");
        Need(game.OptionalLead==null && !game.HasJournalPin,"stale completed lead");
    }

    void ResumeCopy()
    {
        // Leave the first run undisturbed so its in-process retry is exercised independently too.
        string resumed=root+".resume";
        foreach(var src in Directory.GetFiles(root,"*",SearchOption.AllDirectories))
        {
            string dest=Path.Combine(resumed,Path.GetRelativePath(root,src));
            Directory.CreateDirectory(Path.GetDirectoryName(dest));
            File.Copy(src,dest);
        }
        Need(CampaignDataFolder.UpgradeAdventures(resumed,Config,13)==null,"same version migrated twice");
        var roster=new CharacterRoster(resumed);
        string file=roster.SavePath(seat);
        Campaign Reopen()
        {
            var c=new Campaign(Config,file,job);
            c.Sides=new SideStore(c.Service,seat,13);
            return c;
        }
        var retry=Reopen();
        Need(roster.Selected==seat && retry.Pending && !retry.Sides.State.MistSail,"missing durable request");
        retry.Confirm();
        var disk=Reopen();
        var copy=disk.P.Clone();
        Need(!disk.Pending && disk.Sides.State.FerryLamp && !File.Exists(file+".side.pending"),"resume did not settle");
        Need(copy.unlockedFeatures.Remove("cosmetic.adventure."+seat+".mist_crossing.first") &&
            ProfileCodec.Encode(copy)==Before,"recovery changed story or slots");
        roster.Select("default"); roster.Select(seat);
        Need(new CharacterRoster(resumed).Selected==seat && Reopen().Sides.State.MistSail,"switch lost recovered grant");
    }
}
