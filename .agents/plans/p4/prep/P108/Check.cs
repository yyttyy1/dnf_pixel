using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.LanternWalk;
using DnfPixel.MirrorHall;
using DnfPixel.MistCrossing;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using static DnfPixel.Input.InputActionId;
using static DnfPixel.MistCrossing.PilotEncounter;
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
        internal string MistBar(BattleSimulation room)
        {
            click = null; boxes.Clear(); text.Clear(); draw.Clear();
            SummonBar(room.Summon,room);
            if (top != 148 || bottom != 266 || top <= (room.Crew==null ? 129 : 142))
                throw new Exception("mist bar overlaps encounter header");
            float north = Math.Min(BattleSimulation.Back, PilotEncounter.North);
            foreach (float aspect in new[]{4f/3,16f/9,21f/9})
            {
                float scale=Math.Max(720,1280/aspect)/Math.Max(BattleSimulation.Height,BattleSimulation.Width/aspect);
                float edge=360+(north-BattleSimulation.Height/2)*scale;
                if (bottom >= edge-48*scale) throw new Exception("mist bar overlaps floor warning");
            }
            File.AppendAllText("mist-panels.jsonl",System.Text.Json.JsonSerializer.Serialize(new{top,bottom,draw})+"\n");
            return string.Join("\n",text);
        }
    }
}

static partial class Check
{
    const InputActionId HartEdge = HartKey.Tidehart;
    const float Step = CombatFrameClock.TickMs;
    static readonly List<string> Rows = new List<string>{"route,attempt,room,tick,pressed,held,x,y,mp,hp,enemy,phase,age,cd,knot"};
    static byte[] Mask(string id) => File.ReadAllBytes(id+".bytes");
    static Campaign Adventurer(bool chorus=true,bool eligible=true)
    {
        var root=Directory.CreateDirectory("synthetic/trip-"+(++serial));
        if(eligible) ExpeditionFixture.Open(config,root.FullName,new ExpeditionOwner("p108","default"),"summoner");
        var c=new Campaign(config,Path.Combine(root.FullName,"save.json"),"summoner");
        if(!eligible) c.Service.AddExperience(c.P,config.progression.Take(49).Sum(p=>p.expToNext));
        Equip(c);
        c.Sides=new SideStore(c.Service,"default",15);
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

    sealed class Trip : IDisposable
    {
        internal readonly Campaign Game;
        internal readonly InputRouter Keys;
        internal readonly MistVoyage V=new MistVoyage(Mask("mist-west"),Mask("mist-east"),true);
        internal readonly MistRooms Rooms;
        internal readonly RecordedBook Ui;
        internal BattleSimulation B=>Rooms.Room;
        internal Trip(InputRouter keys,Route route,bool chorus=true)
        {
            Keys=keys; Game=Adventurer(chorus); Ui=new RecordedBook(Game,keys);
            Rooms=new MistRooms(Game);
            V.Move(route==Route.Cable?-176:176,0); V.Move(0,-56);
            V.Input(true,false); V.Input(true,false);
            Need(V.Route==route && V.Phase==MistPhase.Crew,"crew entry "+V.Nearby());
            Rooms.Start(V);
            Need(Game.Battle==null && B.Tide.Enabled && B.PetVariants==(chorus?7:0),"mist admission/snapshot");
        }
        internal void Tick(InputActionId action=None, InputActionId hold=None, InputActionId other=None, float ms=Step, bool log=false)
        {
            Edges(Keys,action,hold,other); Keys.Poll();
            Rooms.Step(V,ms,Keys.IsPressed,Keys.IsHeld); Keys.ClearUnconsumed();
            if (!log) return;
            var enemy=Rooms.Crew?.Foe??Rooms.Pilot.Boss;
            var tick=Rooms.Crew?.Tick??Rooms.Pilot.Pilot.Tick;
            string room=Rooms.Crew!=null?"crew":"pilot";
            Rows.Add(FormattableString.Invariant($"{V.Route},{V.Attempt},{room},{tick},{action},{hold},{B.X:0.00},{B.Y:0.00},{B.Mp},{B.Hp},{enemy.Health},{B.Tide.Phase},{B.Tide.Age},{B.Tide.Cooldown},{Rooms.Crew?.Knot?.Health}"));
        }
        internal void Retry()
        {
            var old=B;
            for (int n=0;n<3600 && V.Fighting;n++) Tick();
            Need(V.Phase==MistPhase.Retry && old.Summon.Active==0 && !old.Tide.Waiting,"defeat cleanup");
            Rooms.Clear(); V.Input(true,false); Rooms.Start(V);
            Need(old!=B && B.Mp==100 && B.Tide.Enabled && B.Tide.Cooldown==0 && B.PetVariants==7,"retry snapshot");
        }
        internal void Pilot()
        {
            Need(Rooms.Crew.Won && V.Signal!=0 && V.Phase==MistPhase.Walk,"resolve actual crew victory");
            Rooms.Clear(); V.Move(0,-48); V.Move(320-V.X,0); V.Input(true,false);
            V.Move(0,-64); V.Input(true,false); V.Input(true,false);
            Need(V.Phase==MistPhase.Pilot && V.LampTested,"pilot entry");
            Rooms.Start(V);
            Need(B.Tide.Enabled && B.PetVariants==7 && B.Tide.Cooldown==0 && B.Summon.Active==0,"cross-room cleanup");
        }
        public void Dispose() { Rooms.Clear(); V.Dispose(); }
    }
    static void Voyage(InputRouter keys,Route route)
    {
        using var tri=new Trip(keys,route);
        var v=tri.V; var rooms=tri.Rooms; var b=tri.B;
        string before=ProfileCodec.Encode(tri.Game.P);
        tri.Tick(Chase); float initial=b.Mp;
        tri.Tick(HartEdge,other:Interact);
        Need(!b.Tide.Waiting && b.Mp==initial && (route==Route.Cable || rooms.Crew.Lamp!=0),"lamp priority");
        tri.Tick(HartEdge,ms:1);
        Need(!b.Tide.Waiting,"subtick");
        tri.Tick(); Need(b.Tide.Waiting && b.Mp==initial-36 && tri.Ui.MistBar(b).Contains("换位"),"mist first");
        tri.Tick(Pause); tri.Tick(HartEdge,ms:90); tri.Tick(Pause);
        Need(b.Tide.Age==0 && b.Tide.Waiting,"paused timing");
        int cd=b.Tide.Cooldown;
        rooms.LoseFocus();
        Need(!b.Tide.Waiting && b.Tide.Cooldown==cd && rooms.Paused && b.Summon.Active==0,"focus reset");
        tri.Tick(Pause); tri.Retry();
        var crew=rooms.Crew; b=tri.B;
        float enemy=crew.Foe.Health;
        for (int t=1;t<=165;t++)
        {
            tri.Tick(t==1?Chase:t==2||t==145?HartEdge:None,t>=3&&t<=48?MoveRight:None,log:true);
            if(t==144) Need(b.Tide.PreviewValid(b.X,b.Y) && tri.Ui.MistBar(b).Contains("再按踏浪"),"preview");
            if(t==145) Need(b.Tide.EchoPending && enemy-crew.Foe.Health==46,"main damage");
        }
        Need(enemy-crew.Foe.Health==64 && b.Mp==32 && b.Tide.Phase=="echo" && tri.Ui.MistBar(b).Contains("冷却"),"crew echo");
        if (route==Route.Cable)
        {
            Need(crew.Knot!=null && crew.Knot.Health==1 && b.Tide.Contains(crew.Knot.X,crew.Knot.Y,16) && !crew.Exposed,"knot exclusion");
            tri.Tick(BasicAttack);
            Need(crew.Knot==null && crew.Exposed,"hand may cut");
        }
        for(int t=0;t<2300 && v.Fighting;t++) tri.Tick(t%48==0?BasicAttack:None);
        Need(crew.Won && !b.Tide.Waiting && b.Tide.Cooldown==0,"crew not won");
        tri.Pilot(); tri.Retry(); b=tri.B;
        Need(tri.Ui.MistBar(b).Contains("发信号"),"pilot hud");
        var stamps=new TideVisual.Stamp[TideVisual.Capacity];
        for(int t=1;t<=148;t++)
        {
            tri.Tick(t==1?Chase:t==2||t==127?HartEdge:None,t>=3&&t<=126?MoveRight:None,log:true);
            if (t==126 || t==127 || t==148)
            {
                int n=TideVisual.Sample(stamps,b);
                Need(stamps.Take(n).Any(s=>s.Page=="line") && stamps.Take(n).Any(s=>s.Page=="hart"),"missing mist art at "+t);
            }
        }
        Need(b.Mp==32 && rooms.Pilot.Boss.Health==BossHp-64 && b.Tide.Phase=="echo","pilot echo");
        var pilot=rooms.Pilot.Pilot;
        for(int i=0;i<15000 && v.Fighting;i++)
        {
            int age=pilot.Age-pilot.OpenAt;
            bool move=pilot.Age>=LockAt+18 && age<0;
            int target=move||pilot.Stage==PilotStage.Open?BossX-68*pilot.Facing:BossX+68*pilot.Facing;
            int lane=move && pilot.GapVisible?pilot.GapY:move&&pilot.ShowLane?(pilot.LaneY<BossY?557:449):BossY;
            int dx=Math.Abs(b.X-target)>4?Math.Sign(target-b.X):0;
            if(age>=0 && age<Opening && b.Facing!=pilot.Facing) dx=pilot.Facing;
            int dy=Math.Abs(b.Y-lane)>2?Math.Sign(lane-b.Y):0;
            var input=age==66||age==150||age==196?BasicAttack:None;
            Edges(keys,input);
            if(dx!=0) Held.Add(keys.Profile.GetKey(dx>0?MoveRight:MoveLeft));
            if(dy!=0) Held.Add(keys.Profile.GetKey(dy>0?MoveDown:MoveUp));
            keys.Poll(); rooms.Step(v,Step,keys.IsPressed,keys.IsHeld); keys.ClearUnconsumed();
        }
        Need(v.Phase==MistPhase.Record && pilot.Result==PilotResult.Victory && b.Tide.Cooldown==0,"pilot victory "+pilot.Result);
        Need(ProfileCodec.Encode(tri.Game.P)==before && !tri.Game.Sides.State.MistSail,"combat changed rewards");
        var record=new MistRecord(tri.Game.Sides);
        record.Save(v);
        Need(v.Phase==MistPhase.Complete && tri.Game.Sides.State.MistSail && !tri.Game.Sides.Pending,"mist receipt");
        string saved=ProfileCodec.Encode(tri.Game.P);
        record.Save(v);
        Need(saved==ProfileCodec.Encode(tri.Game.P) && !tri.Game.Sides.State.MirrorBadge && !tri.Game.Sides.State.LanternUnlocked,"duplicate receipt");
        Console.WriteLine($"Mist {route}: actual crew {crew.Tick} + pilot {pilot.Tick} ticks, 46+18 each, MP 100→68→32, retry ×2, focus/priority; record + duplicate guard; HUD 148..266 clear of header/wave, P97 line and hart sampled");
    }

    static void VariantsAtSea(InputRouter keys)
    {
        for (int pet=0;pet<3;pet++)
        {
            using var tri=new Trip(keys,Route.Cable);
            var b=tri.B;
            tri.Tick(new[]{Chase,Break,Guard}[pet]);
            tri.Tick(Campaign.Slots[pet]);
            Need(b.PetCue(pet).Active && tri.Ui.MistBar(b).Contains(PetVariantBook.Name(pet)),"mist cue "+pet);
            tri.Rooms.Clear(); Need(!b.PetCue(pet).Active && !b.Tide.Waiting,"mist variant cleanup");
        }
        using var original=new Trip(keys,Route.Reed,false);
        original.Tick(Chase); original.Tick(SkillSlotF);
        Need(original.B.PetVariants==0 && !original.B.PetCue(0).Active && original.B.GetSkillCooldownMs(PetVariantBook.Skill(0))>0,"original order");
        Console.WriteLine("Mist: 3 optional orders including remap, cleanup, unchanged original slot cast");
    }
    static void OtherRoutes(InputRouter keys)
    {
        Need(ChorusEntry.FerryGuide(FerryBoard.Mist).Contains("可用"),"mist guide");
        Need(ChorusEntry.FerryGuide(FerryBoard.Lantern).Contains("停用") && ChorusEntry.FerryGuide(FerryBoard.Mirror).Contains("停用"),"unsupported guide");
        foreach(var order in new[]{LanternOrder.CopperFirst,LanternOrder.KiteFirst})
        {
            var run=new LanternRun(order,true,config);
            for(int i=0;i<700 && !run.Route.InCombat;i++)
            {
                bool press=run.Route.CanLight;
                if(press) run.Frame(Step,0,0,key=>key==HartEdge,false);
                int x=Math.Sign(run.Route.TargetX-run.X);
                run.Frame(Step,x,0,key=>press && key==Interact,false);
            }
            Need(run.Route.InCombat,"lantern steering");
            run.Frame(Step,0,0,k=>k==Chase,false);
            int before=run.Duel.Mp;
            for(int n=0;n<70;n++) run.Frame(Step,0,0,k=>k==HartEdge,false);
            Need(before==68 && run.Duel.Mp==before && run.Duel.PartnerHits==0 && run.Duel.EnemyHp==36,"lantern gated");
        }
        foreach(MirrorMode mode in Enum.GetValues(typeof(MirrorMode)))
        {
            var run=new MirrorRun(1,mode);
            Edges(keys,HartEdge,HartEdge); keys.Poll();
            var input=MirrorRead(keys,run); keys.ClearUnconsumed();
            Need(!input.Attack && !input.Interact && run.Step(input).Operator==-1,"mirror input leaked "+mode);
            Edges(keys,Interact,BasicAttack); keys.Poll(); input=MirrorRead(keys,run); keys.ClearUnconsumed();
            Need(input.Attack && input.Interact,"mirror original inputs");
        }
        var game=Adventurer();
        Need(game.OpenSite("dojo"),"dojo");
        int which=Enumerable.Range(0,game.SiteCount).Single(i=>game.SiteRow(i).title.Contains("三桩阵"));
        game.PickSiteRow(which); game.PickSiteRow(0);
        Need(game.Range!=null && !game.Chorus.Supported && !game.Battle.Tide.Enabled && game.Battle.PetVariants==0,"range gate");
        Need(new RecordedBook(game,keys).Capture("range",true).Contains("本场合奏与变招停用"),"range prompt");
        Console.WriteLine("Lantern ×2 base orders only; mirror full + 3 practice input paths, no accidental attacks/dials; range gate");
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

    static void Extra(InputRouter keys)
    {
        Journal(keys); VariantsAtSea(keys);
        Voyage(keys,Route.Cable); Voyage(keys,Route.Reed);
        OtherRoutes(keys); Hunts(keys);
        File.WriteAllText("replay.csv",string.Join("\n",Rows)+"\n");
    }
}
