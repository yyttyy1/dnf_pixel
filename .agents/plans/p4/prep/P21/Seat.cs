using System;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Progression;

internal partial class Probe
{
    void CheckSeats(CharacterRoster roster)
    {
        string sword = Disk;
        roster.CreateCampaign("核账新席", "summoner", config);
        string other = roster.Selected, path = roster.SavePath(other);
        string StaffDisk() => Bytes(path)+"|"+Bytes(path+".bak");
        var staff = new Campaign(config, path);
        var service = staff.Service;
        var p = staff.P;
        Check(p.classId=="summoner" && p.inventory.Single().itemId=="worn_staff" && p.materials.Count==0 &&
            p.claimedRewards.Count==0 && p.echo.Count==0 && p.weaponForge.origin==ForgeOrigin.New &&
            p.weaponForge.level==0 && service.ForgeSequence==0, "staff inherited sword state");
        string empty = StaffDisk();
        Check(!service.Enhance(p.inventory[0].instanceId,0,service.NextForgeRequest).Ok &&
            !service.Craft("gatebreaker_edge",service.NextForgeRequest).Ok && !staff.BuyEcho("moon_earring") &&
            empty==StaffDisk(), "staff borrowed old credit");
        Check(service.SwitchPreset("build_b").Ok && StaffDisk()!=empty && sword==Disk, "staff write crossed seats");
        string saved = StaffDisk();
        roster.Select(CharacterRoster.Original);
        Reload();
        Check(S.SwitchPreset("build_b").Ok && S.SwitchPreset("build_a").Ok, "sword preset switch");
        Record("switch-back");
        Workshop();
        roster.Select(other);
        Check(new CharacterRoster(root).Selected==other && new Campaign(config,path).P.activePresetId=="build_b" &&
            saved==StaffDisk(), "sword write crossed seats");
        roster.Select(CharacterRoster.Original);
        Reload();
        Record("final");
    }

    void Workshop()
    {
        string old = Disk, state = State;
        Check(!game.BuyEcho("moon_earring") && !S.GrantRoomClear(1,0,"floor:1").Ok &&
            old==Disk && state==State, "free pattern or legacy payout");
        if (version==2)
        {
            Check(game.P.weaponForge.origin==ForgeOrigin.Waiting &&
                !S.Craft("gatebreaker_edge",S.NextForgeRequest).Ok && old==Disk, "premature voucher");
            return;
        }
        if (version==3)
        {
            Attempt("ashguard_mail");
            Attempt("reckless_boots");
        }
        for (int i=0; game.P.weaponForge.level<3; ++i)
        {
            Check(i<5,"forge spent more than five operations");
            Attempt(game.P.weaponForge.guaranteed ? "free" : "paid");
        }
        old = Disk;
        Check(game.P.weaponForge.origin==ForgeOrigin.Settled &&
            S.Enhance(game.P.inventory[0].instanceId,0,S.NextForgeRequest).Code==ProgressionCode.MaxEnhancement &&
            S.Craft("ashguard_mail",S.NextForgeRequest).Code==ProgressionCode.AlreadyCrafted && old==Disk,
            "repeat final charge");
    }

    void Attempt(string action)
    {
        string old = Disk, state = State, request = S.NextForgeRequest;
        string weapon = game.P.inventory.Single(i=>i.itemId=="worn_sword").instanceId;
        ProgressionResult Do() => action=="free" || action=="paid"
            ? S.Enhance(weapon,0,request) : S.Craft(action,request);
        using (var blocker = new FileStream(file+".writer", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None))
            Check(Do().Code==ProgressionCode.SaveFailed && Disk==old && State==state && request==S.NextForgeRequest,
                "failed attempt moved money or journal");
        Record("locked:"+action,"SaveFailed");
        Reload();
        var committed = Do();
        Check(committed.Ok,action+": "+committed.Message);
        journal.Add((action,request,committed.Code.ToString(),State));
        Record(action,committed.Code.ToString());
        Reload();
        old = Disk;
        state = State;
        Check(Do().Code==ProgressionCode.DuplicateRequest && old==Disk && state==State,"replayed operation");
        Record("replay:"+action,"DuplicateRequest");
    }
}
