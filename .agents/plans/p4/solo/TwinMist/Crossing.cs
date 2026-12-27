using System;
using System.IO;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using DnfPixel.Adventure;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // The managed host has no native Unity object. Run both actual registrations,
        // including the real MistVisit factory, without Awake, GUI or a native constructor.
        internal static void ReplayFerries(Campaign game, WorldDriver world, InputRouter keys)
        {
            var host = (M4Game)RuntimeHelpers.GetUninitializedObject(typeof(M4Game));
            host.game = game; host.world = world; host.keys = keys;
            host.config = game.Service.Catalog.Config;
            host.AttachFerries();
        }
    }
}

internal sealed partial class VoyageProbe
{
    static bool reopen;
    int crewLoss, pilotLoss;
    string voyageFacts;
    static readonly System.Collections.Generic.List<string> Crossings = new System.Collections.Generic.List<string> {
        "profile,job,phase,route,signal,crew_loss_tick,pilot_loss_tick,attempts,boss_result,boss_shifts,back_hits,save_path,lamp_cues,quay_x,quay_y,home_x,home_y,award_count"
    };
    static void Begin(string[] args)
    {
        Need(args.Length==1 && (args[0]=="first" || args[0]=="reopen"), "phase");
        reopen=args[0]=="reopen";
        AssemblyLoadContext.Default.Resolving += (ctx,id) => {
            if (!id.Name.StartsWith("UnityEngine",StringComparison.Ordinal)) return null;
            return ctx.LoadFromAssemblyPath(Path.Combine(Environment.GetEnvironmentVariable("REPLAY_REFS"),id.Name+".dll"));
        };
    }

    void Go(int tx, int ty)
    {
        for(int frame=0;frame<600;frame++)
        {
            double x=tx-(world.AtQuay?world.Quay.X:world.Nav.X);
            double y=ty-(world.AtQuay?world.Quay.Y:world.Nav.Y);
            if(Math.Abs(y)>=4) Frame(y:Math.Sign(y));
            else if(Math.Abs(x)>=4) Frame(x:Math.Sign(x));
            else { Frame(); return; }
        }
        throw new Exception($"walk to {tx},{ty} failed on {world.MapId}");
    }

    void Home()
    {
        Need(world.AtQuay && !world.TravelOpen, "home start");
        if(world.Quay.X>330) Go(320,164);
        Go(320,280);
        Need(world.Near=="home_ring", "home ring");
        Tap(Interact); Need(world.Prompt==QuayMap.Home,"home prompt"); Tap(Interact);
        Need(world.MapId==FerryBoard.Town && !world.TravelOpen && world.Nav.X==782 && world.Nav.Y==602,"town landing");
    }

    void ReturnAndRead()
    {
        Home(); CheckJournal();
        Need(!game.Pending && Page.MistSail && Page.FerryLamp && !Page.MirrorBadge && !Page.LanternUnlocked,"wrong home keepsakes");
        Need(Profile==After && new CharacterRoster(root).Selected==seat,"home profile");
        foreach (var f in new[]{path,path+".bak"})
        {
            var disk=new ProfileStorage(f).Load();
            Need(disk.Status==ProfileLoadStatus.Current && ProfileCodec.Encode(disk.Profile)==After,"missing durable award");
        }
        int count=game.P.unlockedFeatures.Count(id=>id=="cosmetic.adventure."+seat+".mist_crossing.first");
        Need(count==1 && (reopen ? crewLoss==0 && pilotLoss==0 : crewLoss>0 && pilotLoss>0),"win or retries");
        Crossings.Add($"{Crossings.Count},{job},{(reopen?"reopen":"first")},{voyageFacts},{world.Nav.X},{world.Nav.Y},{count}");
    }

    // Recovery requests also go through TownInput, never the settlement API.
    static void PressRetry(Campaign after, string folder)
    {
        var input=new InputRouter(new InputSettingsStore(Path.Combine(folder,"input.json")));
        var town=new CampaignControls(after,input).OpenWorld(Map("broken"),Map("repaired"));
        Need(after.Pending,"no pending request to retry");
        Down.Clear(); Held.Clear();
        var z=input.Profile.GetKey(Interact);
        Down.Add(z); Held.Add(z); town.Frame(40,false);
        Down.Clear(); Held.Clear(); town.Frame(40,false);
    }
}
