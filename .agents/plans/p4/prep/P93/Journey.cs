using System;
using System.Linq;
using System.IO;
using DnfPixel.Adventure;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.Combat;
using DnfPixel.SummonTactics;

static class Journey
{
    internal static bool Mixed;
    static int Main(string[] args)
    {
        Mixed=args.Last()=="mix";
        if (args[0]=="reopen") return M4Game.Reopen(args[1]);
        if (args[0]=="sword") { M4Game.Tour.Start(); return Environment.ExitCode; }
        return args[0]=="resume" ? Resume.Main(new[]{args[1]}) : Replay.Main(args);
    }
}

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal static int Reopen(string route)
        {
            bool mage=route=="bridge" || route=="clock";
            string root=Path.GetFullPath(mage?"roster":"new-roster");
            var roster=new CharacterRoster(root);
            var cfg=System.Text.Json.JsonSerializer.Deserialize<CombatConfig>(File.ReadAllBytes(Root+"Data/Campaign.json"),json);
            var h=Boot(roster.SavePath(roster.Selected),cfg);
            var p=h.P;
            h.SoloOnly("migration"); h.CheckBook("migration");
            h.Must(h.game.Walking && h.world.Near=="gate" && h.world.MapId=="dusk_town" && h.game.Ended &&
                p.world.worldFlags.Count(x=>x==M4.SoloTrial.TrialGate.CompletionFlag)==1 && !h.game.Pending &&
                p.claimedRewards.Count==36 && p.level==50 && p.encounterCounter==(route=="sword"?16:14) &&
                p.echo.Wins==(route=="resume"?0:4) && h.game.Summoner==mage,"migrated ending");
            h.Reread(); h.canvas.Dispose();
            return 0;
        }
        string[] BuildIds(bool newer) => game.Summoner ?
            new[]{newer?OrderState.Arc:"summoner_shelter",newer?OrderState.Wall:"summoner_recall","summoner_feather"} :
            new[]{newer?SwordForms.Lift:"swordsman_edge_storm",newer?SwordForms.Arc:"swordsman_parry","swordsman_skyfall"};
        internal void CheckBook(string step)
        {
            var expected=BuildIds(Journey.Mixed);
            var rows=game.SkillChoices;
            var build=game.Service.CreateBuild();
            Must(rows.Length==6 && rows.All(r=>build.HasUnlockedSkill(r.skill.id)) &&
                 P.skillLoadout.Snapshot(build).SequenceEqual(expected),"equipped "+step);
            var loaded=new ProfileStorage(path).WithCatalog(game.Service.Catalog).Load();
            Must(loaded.Status==ProfileLoadStatus.Current && ProfileCodec.Encode(loaded.Profile)==ProfileCodec.Encode(P),"stale book");
            if(!File.Exists("book.csv")) File.WriteAllText("book.csv","job,step,F,G,H,map,claims,ended\n");
            Line("book",P.classId,step,expected[0],expected[1],expected[2],world.MapId,P.claimedRewards.Count,game.Ended);
        }
        internal void SwapBook()
        {
            Must(game.Walking && !world.AtQuay && P.level==50 && P.claimedRewards.Count==36,"change in town");
            var prior=BuildIds(false);
            Must(P.skillLoadout.Snapshot(game.Service.CreateBuild()).SequenceEqual(prior),"old build");
            var page=game.Book;
            void Press(InputActionId action)
            {
                UnityKeyboardAdapter.Set(0,0,keys.Profile.GetKey(action)); keys.Poll();
                Must(!page.Read(keys.IsPressed),"page closed");
                keys.ClearUnconsumed(); UnityKeyboardAdapter.Set(0,0,InputKey.None); keys.Poll(); keys.ClearUnconsumed();
            }
            page.Reset();
            for (int i=0;i<2;i++)
            {
                string next=BuildIds(true)[i];
                Press(Campaign.Slots[i]);
                int row=Array.FindIndex(game.SkillChoices,s=>s.skill.id==next);
                for(int k=0;k<6 && page.Cursor!=row;k++) Press(InputActionId.MoveDown);
                string before=Disk;
                Press(InputActionId.Interact);
                Must(page.Reviewing && page.Next==next && page.Previous==prior[i] && Disk==before,"review");
                Press(InputActionId.Pause);
                Must(!page.Reviewing && Disk==before,"cancel changed save");
                Press(InputActionId.Interact); Press(InputActionId.Interact);
                Must(!page.Reviewing && Disk!=before && P.skillLoadout.Resolve(Campaign.Slots[i],game.Service.CreateBuild())==next,"slot update");
            }
            CheckBook("changed");
        }
        internal void InEcho(int room,Action<InputKey> frame)
        {
            CheckBook("echo-"+room);
            var expected=BuildIds(Journey.Mixed);
            Must(game.Echo.Slots.SequenceEqual(expected) && Enumerable.Range(0,3).All(i=>SoloAbility.Echo(game,i).Use==SoloUse.Echo),"echo slots");
            string before=Disk;
            Must(!game.SetSkill(Campaign.Slots[0],expected[0],null) && Disk==before,"echo live swap");
            if (!Journey.Mixed || room>=2) return;
            string id=expected[room];
            var b=game.Battle;
            if(game.Summoner) frame(room==0?InputKey.A:InputKey.D);
            float mp=b.Mp;
            frame(room==0?InputKey.F:InputKey.G);
            float cost=game.Service.Catalog.Config.Skill(id).mp;
            Must(b.GetSkillCooldownMs(id)>0 && Math.Abs(mp-b.Mp-cost)<.001f &&
                (game.Summoner ? (room==0 ? b.Summon.Orders.ArcWindup : b.Summon.Orders.WallWindup)>0 : b.EquippedSkillId==id),"cast "+id);
            CheckBook("cast-"+id);
        }
        internal void InSummit()
        {
            CheckBook("summit");
            var rows=SoloAbility.Trial(game);
            var expected=BuildIds(Journey.Mixed);
            Must(rows.Select(r=>r.Id).SequenceEqual(expected) && rows.All(r=>r.Use==
                (SwordForms.Includes(r.Id)?SoloUse.Core:SoloUse.Disabled)),"summit substitution");
            string before=Disk;
            Must(!game.SetSkill(Campaign.Slots[1],expected[1],null) && Disk==before,"trial live swap");
        }
        internal static void FirstSeat(CharacterRoster roster, DnfPixel.Combat.CombatConfig cfg)
        {
            string file=roster.SavePath(CharacterRoster.Original), root=Path.GetDirectoryName(file);
            if (File.Exists(file)) throw new IOException("expected fresh profile");
            Directory.CreateDirectory(root);
#if LATE
            CampaignDataFolder.UpgradeAdventures(root,cfg,15);
#endif
            var first=new Campaign(cfg,file,roster.Get(CharacterRoster.Original).ClassId);
            if (first.P.level!=1 || first.P.claimedRewards.Count!=0) throw new InvalidDataException("not a starter");
#if LATE
            CampaignDataFolder.MarkFirstCampaign(root,15);
#endif
            File.Copy(file,"original.snapshot");
        }
        void OpenSynthetic()
        {
            var root=Directory.GetParent(path).Parent.Parent.FullName;
            var roster=new CharacterRoster(root);
            if (!File.ReadAllBytes("original.snapshot").SequenceEqual(File.ReadAllBytes(roster.SavePath(CharacterRoster.Original))))
                throw new InvalidDataException("default seat changed");
            if (roster.Selected!=RosterId || roster.SavePath(roster.Selected)!=path) throw new InvalidDataException(path);
#if LATE
            CampaignDataFolder.UpgradeAdventures(root, config, 15);
#endif
            game=new Campaign(config,path,roster.Get(roster.Selected).ClassId);
#if LATE
            CampaignDataFolder.MarkFirstCampaign(root, 15);
            game.Sides=new DnfPixel.SideAdventures.SideStore(game.Service, RosterId, 15);
#endif
        }

#if LATE
        // Keep the three ferry rows at their production locations. Trip providers are
        // deliberately fatal: this is a main-route replay, never a side-visit test.
        int boarded;
        IFerryVisit UnexpectedBoarding(FerryTrip trip) { boarded++; throw new Exception("Unexpected "+trip.MapId); }
#endif
        internal void SoloOnly(string where)
        {
            Must(game.Hunt==null && !game.HuntPending && game.Range==null && game.Practice==null &&
                 !Enumerable.Range(1,4).Any(game.HasSeal) && world.Party==null &&
                 !P.unlockedFeatures.Any(k=>k.StartsWith("cosmetic.adventure.")) &&
                 !File.Exists(path+".side.pending"),"optional activity at "+where);
#if LATE
            var side=game.Sides.State;
            Must(world.Ferries.Count==3 && !world.FerryAway && !world.FerryMenu && boarded==0 &&
                 !game.Sides.Pending && !side.MistSail && !side.LanternUnlocked && !side.MirrorBadge &&
                 !side.QingTang06A && !PairEnabled && PairDesk==null && side.CharacterId==RosterId,
                 "unexpected sailing or pair "+where);
#endif
        }
    }
}
