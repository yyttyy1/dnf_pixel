using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.MistCrossing;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using DnfPixel.SummonTactics;
using DnfPixel.World;
using static DnfPixel.Input.InputActionId;
using static DnfPixel.MistCrossing.PilotEncounter;
using Signal = DnfPixel.MistCrossing.Signal;

// Physical input and the texture boundary only; combat and room outcomes are never injected.
internal sealed class VoyageProbe
{
    static readonly JsonSerializerOptions Json = new JsonSerializerOptions { IncludeFields = true };
    static readonly CombatConfig Config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllBytes("Assets/Data/Campaign.json"),Json);
    static readonly List<string> Rows = new List<string>{"job,town,route,build,signal,first,crew_ticks,pilot_ticks,crew_hp,pilot_hp,crew_new_skills,pilot_casts,signal_uses,back_waves,lamp_cues,audio"};
    internal static readonly HashSet<InputKey> Down = new HashSet<InputKey>(), Held = new HashSet<InputKey>();
    internal static int Closed;
    static int assertions;
    static bool missing,interrupt;
    internal static byte[] Map(string name) => File.ReadAllBytes("Assets/Resources/TownV02/"+name+".bytes");
    internal static bool Atlas()
    {
        if(interrupt) throw new IOException("simulated asset load interruption");
        return !missing && Map("Mist/mist-atlas").Length > 100;
    }
    static void Need(bool ok, string message)
    {
        ++assertions;
        if (!ok) throw new InvalidOperationException(message);
    }
    readonly string root,job,town,path,seat;
    readonly bool fresh,use,sum;
    readonly List<string> sounds = new List<string>();
    readonly CampaignMixer mixer = new CampaignMixer();
    Campaign game;
    InputRouter keys;
    WorldDriver world;
    int ticks;
    MistVisit Visit => world.Ferries.Visit as MistVisit;
    MistVoyage V => Visit.Voyage;
    MistRooms Rooms => Visit.Rooms;
    string Profile => ProfileCodec.Encode(game.P);
    string[] Slots => game.P.skillLoadout.Snapshot(game.Service.CreateBuild());
    string[] Skills => sum ? new[]{OrderState.Arc, OrderState.Wall} : new[]{SwordForms.Lift,SwordForms.Arc};
    SideState Page => KeepsakeReader.ForSeat(game.Sides.State,seat);
    string Before,After;
    readonly string backup;

    VoyageProbe(bool sum, bool fresh, bool use, int index)
    {
        this.sum=sum; this.fresh=fresh; this.use=use;
        job=sum?CharacterClassCatalog.Summoner:CharacterClassCatalog.Swordsman;
        town=new[]{"unselected","bridge","clock"}[index%3];
        root=Path.GetFullPath("trip-"+index);
        ExpeditionFixture.Open(Config,root,new ExpeditionOwner("p83","default"),CharacterClassCatalog.Swordsman);
        var roster=new CharacterRoster(root);
        if(sum) roster.Create("夜航",job,file=>{
            string id=Directory.GetParent(file).Name;
            ExpeditionFixture.Open(Config,root,new ExpeditionOwner("p83",id),job);
        });
        seat=roster.Selected;
        path=roster.SavePath(seat);
        Need(roster.Get(seat).ClassId==job,"wrong seat");
        game=new Campaign(Config,path,job);
        if(town!="unselected") Need(new WorldService(game.Service).Repair(town,"night").Ok,"route repair");
        // V12 saved old slots, before the migration. Replay the skill page's own input path.
        Setup();
        Need(EchoLedger.Open(game.P) && game.SkillChoices.Length==6 && Slots.All(x=>x==null),"V12 eligibility / empty layout");
        Need(game.Service.TryCommitAtomic(p=>{ p.unlockedSkills.RemoveAll(id=>Skills.Contains(id)); return null; },out string reason),reason);
        string[] old=sum ? new[]{"summoner_drive","summoner_recall","summoner_feather"} :
            new[]{"swordsman_whirlwind","swordsman_parry","swordsman_skyfall"};
        for(int i=0;i<3;i++) Need(game.SetSkill(Campaign.Slots[i],null,old[i]),game.Message);
        Need(Slots.SequenceEqual(old) && !game.P.unlockedSkills.Intersect(Skills).Any(),"bad legacy layout");
        if(fresh)
        {
            world.Shortcut(3);
            for(int i=0;i<2;i++)
            {
                var book=game.Book;
                Tap(Campaign.Slots[i]);
                int row=Array.FindIndex(game.SkillChoices,entry=>entry.skill.id==Skills[i]);
                for(int j=0;j<6 && book.Cursor!=row;j++) Tap(MoveDown);
                Tap(Interact);
                Need(book.Reviewing && book.Study && book.Next==Skills[i] && Slots[i]!=Skills[i],"review only");
                Tap(Interact);
                Need(Slots[i]==Skills[i],"skill not equipped: "+game.Message);
            }
            Tap(Pause);
        }
        Before=Profile;
        File.WriteAllText(root+".before.txt",Before);
        backup=CampaignDataFolder.UpgradeAdventures(root,Config,13);
        Need(Directory.Exists(backup) && !File.Exists(Path.Combine(backup,"adventures.version")),"missing V12 copy");
        Setup();
        Need(Profile==Before && !Page.FerryLamp && !Page.MistSail,"old route awarded sail");
    }

    void Setup()
    {
        game=new Campaign(Config,path,job);
        game.Sides=new SideStore(game.Service,seat,13);
        keys=new InputRouter(new InputSettingsStore(Path.Combine(root,"input.json")));
        var controls=new CampaignControls(game,keys);
        world=controls.OpenWorld(Map("broken"),Map("repaired"));
        world.LoadTown=spawn=>{
            var t=new TownWalkV02(Map("broken"),Map("repaired"));
            if(!spawn) t.LandWest();
            return t;
        };
        world.LoadQuay=()=>new QuayWalk(JsonSerializer.Deserialize<QuayMap>(Map("Quay/bell_quay_objects"),Json),Map("Quay/bell_quay_walkmask"));
        void DrawMist(MistVisit visit) { }
        // REGISTER
        mixer.Update(++ticks/120.0,Score.Field,AudioPrefs.Default,false,true,true);
        game.AudioCue=(id,ms)=>{
            if(id=="Reset") { mixer.Clear(); return; }
            sounds.Add(id);
            Need(mixer.Emit(id,ms),"mixer rejected "+id);
        };
    }

    void Frame(int x=0,int y=0,InputActionId button=None, InputActionId second=None,bool repeat=false)
    {
        Down.Clear(); Held.Clear();
        void Push(InputActionId action,bool edge)
        {
            if(action==None) return;
            InputKey key=keys.Profile.GetKey(action);
            Need(key!=InputKey.None,"unbound: "+action);
            Held.Add(key); if(edge && !repeat) Down.Add(key);
        }
        if(x!=0) Push(x>0?MoveRight:MoveLeft,false);
        if(y!=0) Push(y>0?MoveDown:MoveUp,false);
        Push(button,true); Push(second,true);
        mixer.Update(++ticks/120.0,Score.Field,AudioPrefs.Default,false,true,true);
        world.Frame(Visit?.Voyage.Fighting==true ? CombatFrameClock.TickMs : 40f,false);
    }
    void Tap(InputActionId key) { Frame(button:key); Frame(); }
    void Hold(int count) { for(int i=0;i<count;i++) Frame(button:Interact,repeat:true); }

    void Quay()
    {
        if(world.AtQuay) return;
        world.Nav.Move(0,602-world.Nav.Y,world.Visual.BridgeOpen,false);
        world.Nav.Move(846-world.Nav.X,0,world.Visual.BridgeOpen,false);
        Need(world.Near=="south_ring","no ring");
        Tap(Interact); Tap(Interact);
        Need(world.AtQuay && world.FerrySign && world.Ferries.Count==1,"quay crossing");
        for(int i=0;i<=5;i++)
        {
            world.Quay.PointTo(i);
            Need(world.Quay.Route().Any(),"unreachable gate "+i);
        }
    }

    void Board()
    {
        Quay();
        var q=world.Quay;
        q.Move(0,164-q.Y); q.Move(408-q.X,0);
        Need(world.Near==FerryBoard.Site,"sign");
        Frame(button:Interact); Hold(4);
        Need(world.FerryMenu && !world.FerryAway,"held sign");
        Frame(); Frame(button:Interact); Hold(4);
        Need(world.FerryAway && world.MapId==FerryBoard.Mist && !world.AtQuay,"registered trip");
        Frame(); Frame();
    }

    void Walk(int tx,int ty)
    {
        for(int i=0;i<600;i++)
        {
            double x=tx-V.X,y=ty-V.Y;
            if(Math.Abs(x)<4 && Math.Abs(y)<4) { Frame(); return; }
            if(Math.Abs(x)>=4) Frame(Math.Sign(x)); else Frame(y:Math.Sign(y));
        }
        throw new Exception($"stuck ({V.X},{V.Y}) to ({tx},{ty})");
    }

    void Start(bool cable)
    {
        Board();
        Need(V.Route==Route.None && V.Phase==MistPhase.Walk && !V.LampTested,"leaked signal");
        int x=cable?144:496;
        Walk(x,248); Walk(x,192);
        Tap(Interact); Need(V.Phase==MistPhase.Confirm,"no route confirmation");
        Frame(button:Interact);
        Need(V.Phase==MistPhase.Crew && Rooms.Crew.Crab==cable,"no crew");
    }

    void Abort()
    {
        missing=true;
        Board();
        Need(world.MapId==FerryBoard.Town && world.Nav.X==782 && world.Nav.Y==602 && Profile==Before,"missing art fallback");
        missing=false;
        interrupt=true;
        Board();
        Need(world.MapId==FerryBoard.Town && world.Nav.X==782 && world.Nav.Y==602 && Profile==Before,"loading interrupted");
        interrupt=false;
        Start(true);
        Tap(Pause); Need(Rooms.Paused,"pause");
        Tap(Interact);
        Need(world.AtQuay && Profile==Before && !Page.MistSail,"abort");
        Start(false);
        world.Ferries.Close();
        Setup();
        Need(Profile==Before && !world.FerryAway && !game.Pending,"interrupted load");
    }

    void RouteRun(bool cable, bool first)
    {
        sounds.Clear();
        Start(cable);
        var voyage=V;
        var rooms=Rooms;
        var crew=rooms.Crew;
        if(first)
        {
            for(int t=0;t<1700 && voyage.Fighting;t++) Frame();
            Need(crew.Lost && voyage.Phase==MistPhase.Retry && Profile==Before,"crew retry");
            Frame(); Frame(button:Interact);
            Need(rooms.Crew!=crew && rooms.Crew.Tick==0 && V.Attempt==2,"stale crew");
            crew=rooms.Crew;
        }
        var skills=new HashSet<string>();
        int counter=0;
        for(int t=1;t<=7500 && voyage.Fighting;t++)
        {
            int beat=(t-1)%360+1;
            bool cut=cable && use;
            bool basic=cut ? beat==151 || beat==232 || beat==312 : beat==278 || beat==354;
            var key=basic?BasicAttack:!cable && use && beat==80?Interact:None;
            if(fresh && t<=360)
            {
                if(sum) key=t==1?Chase:t==3 || t==30?SkillSlotF:t==42?SkillSlotG:key;
                else key=t==20?SkillSlotG:t==(cut?150:275)?SkillSlotF:key;
            }
            Frame(cable && t<18?1:0,cut?0:beat>=199 && beat<=227?1:beat>=241 && beat<=269?-1:0,
                key, fresh && sum && t==1?Guard:None);
            if((crew.Cues&(CrewCue.Cut|CrewCue.Miss))!=0) counter++;
            foreach(var id in Skills) if(crew.Battle.GetSkillCooldownMs(id)>0) skills.Add(id);
        }
        var signal=cable?Signal.ShortFlash:Signal.LongLight;
        Need(crew.Won && V.Signal==signal && crew.Battle.Hp==100 && V.Phase==MistPhase.Walk,"crew result "+job+" "+crew.Tick+" "+V.Phase);
        Need((counter>0)==use && skills.Count==(fresh?2:0),"crew counter / slots: "+counter+" "+string.Join(",",skills));
        Walk(cable?144:496,144); Walk(320,144);
        Tap(Interact);
        Need(V.LampTested && sounds.Count(id=>id==(cable?"MistFlash":"MistBeam"))==1,"test lamp");
        Walk(320,80); Tap(Interact); Tap(Pause);
        Need(V.Phase==MistPhase.Walk && V.LampTested,"cancel boarding");
        Tap(Interact); Frame(button:Interact);
        Need(rooms.Pilot.Pilot.Signal==signal,"wrong signal");
        if(first)
        {
            var old=rooms.Pilot;
            for(int t=0;t<3000 && voyage.Fighting;t++) Frame();
            Need(old.Result==PilotResult.Defeat && voyage.Phase==MistPhase.Retry && !game.Pending && Profile==Before,"pilot retry");
            Frame(); Frame(button:Interact);
            Need(rooms.Pilot!=old && rooms.Pilot.Pilot.Tick==0 && rooms.Pilot.Pilot.Signal==signal,"stale pilot");
        }
        var p=rooms.Pilot.Pilot;
        var room=rooms.Room;
        var boat=rooms.Pilot;
        int signals=0, returns=0, casts=0, backs=0, shifted=0, waves=0;
        using(var fence=first?new FileStream(path+(sum?".writer":".side.pending.writer"),FileMode.CreateNew,
                FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose):null)
        {
            for(int t=0;t<18000 && voyage.Fighting;t++)
            {
                int a=p.Age-p.OpenAt;
                bool locked=p.Age>=LockAt+18 && a<0;
                int to=locked || p.Stage==PilotStage.Open ? BossX-68*p.Facing : BossX+68*p.Facing;
                int lane=locked && p.GapVisible ? p.GapY : locked && p.ShowLane ? (p.LaneY<BossY?557:449) : BossY;
                int dx=Math.Abs(room.X-to)>4 ? Math.Sign(to-room.X) : 0;
                if(a>=0 && a<Opening && room.Facing!=p.Facing) dx=p.Facing;
                bool light=use && (cable || p.Phase==2) && p.Age==LockAt+20;
                bool basic=a==150 || !fresh && a==66 || sum && a==196;
                bool fox=fresh && sum && a==48 && !room.Summon.IsActive(0);
                float cd=room.GetSkillCooldownMs(Skills[0]);
                Frame(dx,Math.Abs(room.Y-lane)>2?Math.Sign(lane-room.Y):0,
                    light?Interact:fox?Chase:fresh && (a==62 || sum && a==93)?SkillSlotF:basic?BasicAttack:None);
                if(room.GetSkillCooldownMs(Skills[0])>cd) casts++;
                if((p.Cues&PilotCue.Change)!=0) shifted++;
                if((p.Cues&(PilotCue.Flash|PilotCue.Light))!=0) signals++;
                if((p.Cues&PilotCue.WaveOut)!=0) waves++;
                if((p.Cues&PilotCue.WaveBack)!=0) returns++;
                if(boat.BackHit) backs++;
            }
            Need(p.Result==PilotResult.Victory && room.Hp==100 && shifted==1 && returns>0 && backs>0,"pilot: "+job+" "+p.Tick+" "+p.Result+" hp="+room.Hp);
            Need((signals>0)==use && (waves==0)==(cable && use) && (casts>0)==fresh,"cast or signal mismatch");
            if(first)
            {
                Tap(Pause); Tap(Interact);
                Need(V.Phase==MistPhase.Record && game.Pending && !Page.FerryLamp && !sounds.Contains("MistFerryLamp") && Profile==Before,"premature light");
                Need(File.Exists(path+".side.pending")==sum,"wrong recovery boundary");
                if(sum)
                {
                    var roster=new CharacterRoster(root);
                    bool denied=false;
                    try { roster.Select("default"); } catch(InvalidOperationException) { denied=true; }
                    Need(denied && roster.Selected==seat,"claim seat must remain bound");
                    var restarted=new Campaign(Config,path,job);
                    restarted.Sides=new SideStore(restarted.Service,seat,13);
                    restarted.Confirm();
                    Need(restarted.Pending && !restarted.Sides.State.MistSail,"restart bypassed write lock");
                }
            }
        }
        if(first) Tap(Interact);
        Need(V.Phase==MistPhase.Complete && Page.MistSail && Page.FerryLamp && !game.Pending,"receipt");
        int lamp=sounds.Count(id=>id=="MistFerryLamp");
        Need(lamp==(first?1:0) && sounds.Contains("MistTurn") && sounds.Contains("MistRecede"),"cue mismatch");
        var insert=new KeepsakeReader();
        insert.Toggle(Page);
        Need(insert.Reading(Page) && !insert.Reading(KeepsakeReader.ForSeat(Page,"other")),"wrong insert seat");
        var disk=ExpeditionFixture.Reload(Config,root,new ExpeditionOwner("p83",seat),job);
        var clone=disk.Profile.Clone();
        Need(ProfileCodec.Encode(clone)==Profile && clone.unlockedFeatures.Remove("cosmetic.adventure."+seat+".mist_crossing.first") &&
             ProfileCodec.Encode(clone)==Before,"story / rumor / reward changed");
        if(first) After=Profile;
        Need(Profile==After && !File.Exists(path+".side.pending"),"duplicate reward");
        Frame(); Frame(button:Interact); Hold(8); Frame();
        Need(world.AtQuay && world.Near==null && !world.TravelOpen && world.Quay.X==320 && world.Quay.Y==224 &&
            voyage.Signal==Signal.None && voyage.Route==Route.None && rooms.Room==null && mixer.Voices.All(v=>v==null),"return fence");
        string row=$"{job},{town},{(cable?"cable":"reed")},{(fresh?"new":"old")},{use},{first},{crew.Tick},{p.Tick},{crew.Battle.Hp},{room.Hp},{skills.Count},{casts},{signals},{returns},{lamp},{sounds.Count}";
        Rows.Add(row); Console.WriteLine(row);
    }

    void Reload()
    {
        var roster=new CharacterRoster(root);
        if(sum)
        {
            roster.Select("default");
            var other=new Campaign(Config,roster.SavePath("default"),CharacterClassCatalog.Swordsman);
            other.Sides=new SideStore(other.Service,"default",13);
            Need(!other.Sides.State.MistSail && !other.Sides.State.FerryLamp,"other seat received sail");
            roster.Select(seat);
        }
        Setup();
        Need(Profile==After && Page.FerryLamp && Page.MistSail && !game.Pending,"lost receipt on reload");
        var old=new CharacterRoster(backup);
        Need(old.Selected==seat && ProfileCodec.Encode(old.Preview(seat,Config))==Before,"invalid pre-upgrade save");
        File.WriteAllText(root+".after.txt",After);
    }

    public static void Main()
    {
        int index=0;
        foreach(bool sum in new[]{false,true})
        foreach(bool fresh in new[]{false,true})
        foreach(bool use in new[]{false,true})
        {
            var run=new VoyageProbe(sum,fresh,use,++index);
            run.Abort();
            run.RouteRun(index%2==0,true);
            run.RouteRun(index%2!=0,false);
            run.Reload();
        }
        Need(Closed==index*4,"loaded atlas not released");
        File.WriteAllLines("matrix.csv",Rows);
        Console.WriteLine($"PASS {index} profiles; {assertions} assertions");
    }
}
