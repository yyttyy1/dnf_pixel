using System;
using System.IO;
using System.Linq;
using System.Globalization;
using System.Diagnostics.Tracing;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.SoloTrial;
using static DnfPixel.Input.InputKey;
using K = DnfPixel.Input.UnityKeyboardAdapter;

namespace DnfPixel.Adventure
{
    sealed class Resume : EventListener
    {
        int events;
        protected override void OnEventSourceCreated(EventSource source)
        {
            if(source.Name.StartsWith("System.Net.",StringComparison.Ordinal)) EnableEvents(source,EventLevel.Verbose);
        }
        protected override void OnEventWritten(EventWrittenEventArgs e) => System.Threading.Interlocked.Increment(ref events);
        static int Main(string[] args)
        {
            CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
            UnityEngine.Time.unscaledDeltaTime=1f/120;
            using var watch=new Resume();
            try {
                new M4Game().ContinueTest(args.Single());
                if(watch.events!=0) throw new Exception("network events: "+watch.events);
                return 0;
            } catch(Exception e) { Console.WriteLine(e); return 1; }
        }
    }

    public sealed partial class M4Game
    {
        const string Primary="钟楼剑客", Alt="暮铃试契";
        static readonly string TestRoot=Path.GetFullPath("new-roster");
        string phase;
        int Count => P.claimedRewards.Count;
        int Total => config.progression.Where(p=>p.level<P.level).Sum(p=>p.expToNext)+P.experience;
        string Current => ProfileCodec.Encode(P);
        string Disk => File.ReadAllText(path);
        string Slots => string.Join("/",P.skillLoadout.Snapshot(game.Service.CreateBuild()));
        string Weapon => P.inventory.Single(i=>i.instanceId==CombatBuildFactory.ActivePreset(P).Get("weapon")).itemId;
        static void Line(string report,params object[] cols) => File.AppendAllText(report+".csv",string.Join(",",cols.Select(x=>x?.ToString()?.Replace(",","，").Replace("\n"," ").Replace("\r","")))+"\n");
        void Need(bool ok,string label)
        {
            if(!ok) throw new Exception($"{phase}: {label} | {game?.Message} / {game?.Objective} | {world?.Near} {game?.ActiveSite} {game?.SiteIndex} | claims={game?.P.claimedRewards.Count}");
        }
        void Verify(int n)
        {
            var required=CampaignTables.Ledger.Where(x=>x.Required==1).Take(n).ToArray();
            Need(Count==n && required.All(x=>P.claimedRewards.Contains(x.RewardId)) && Total==required.Sum(x=>x.XP),"wrong entitlement set / xp "+n);
            Need(!P.world.worldFlags.Contains("clear:C1-02") && !P.world.worldFlags.Contains("clear:C1-03"),"survey recorded a false victory");
            Need(P.encounterCounter==required.Count(x=>x.Kind=="encounter")-(n>=6?2:0),"fight count");
            Need(!game.Pending && world.Party==null && !game.EndingRetry && !P.world.claimedWorldRewards.Any(x=>x.StartsWith("expedition.v1.")),"pending or online");
            var loaded=new ProfileStorage(path).WithCatalog(game.Service.Catalog).Load();
            Need(loaded.Status==ProfileLoadStatus.Current && ProfileCodec.Encode(loaded.Profile)==Current,"primary not current");
            if(game.Walking) Need(game.Service.ActiveAdventures==0 && game.ReadSummit().Ready==(n==36),"lock or summit");
        }
        void Note(string label)
        {
            Verify(Count);
            Line("checkpoints",phase,label,P.classId,P.level,Total,Count,P.encounterCounter,P.world.landmarkChoice,game.Service.MaterialCount(WorldService.KeyMaterial),game.Ended,world.MapId,game.Trail.Active?"trail":game.InTrial?game.Trial.State.ToString():game.InRoom?game.Battle.Phase.ToString():"town",Weapon,Slots,game.Objective,game.Message);
        }
        void Open(string name)
        {
            var roster=new CharacterRoster(TestRoot);
            Need(!roster.Locked && roster.Get(roster.Selected).Name==name,"lost character selection");
            path=roster.SavePath(roster.Selected);
            var raw=Disk;
            var preview=ProfileCodec.Encode(roster.Preview(roster.Selected,config));
            Host();
            Need(raw==Disk && Current==preview && game.Walking && !world.AtQuay && !game.InRoom && !game.Trail.Active,"not a clean reload");
            var previous=name+".snapshot";
            if(File.Exists(previous)) Need(raw==File.ReadAllText(previous),"save bytes changed on resume");
            Note("open");
        }
        void Seal(string name)
        {
            Note("exit");
            File.WriteAllText(name+".snapshot",Disk);
            var r=new CharacterRoster(TestRoot);
            foreach(var s in r.Slots.Where(s=>s.Name!=name && File.Exists(s.Name+".snapshot")))
                Need(File.ReadAllText(r.SavePath(s.Id))==File.ReadAllText(s.Name+".snapshot"),"inactive slot changed");
            Console.WriteLine($"PASS {phase} {name} Lv{P.level} XP={Total} claims={Count} victories={P.encounterCounter} ending={game.Ended}");
            canvas.Dispose();
        }
        void GoTo(string site)
        {
            var pos=TownWalkV02.Sites.Single(s=>s.id==site);
            Walk(pos.x,pos.y);
            Need(world.Near==site && !string.IsNullOrEmpty(game.SitePrompt(site)),"cannot reach "+site);
            Key(Z);
            Need(game.ActiveSite==site,"failed to open "+site);
        }
        void Pick(int index)
        {
            Need(game.SiteMenu && index>=0 && index<game.SiteCount,"bad menu index "+index);
            for(int k=0;k<game.SiteCount && game.SiteIndex!=index;k++) { Key(DownArrow); Key(); }
            Need(game.SiteIndex==index,"cannot select "+index);
            Key(Z);
        }
        void CheckGuide(int index)
        {
            string site=game.GuideDestination(index);
            guideOption=index;
            string old=OriginalPick(site),updated=GuidePick(site);
            bool repaired=site=="clock" && P.world.landmarkChoice==site;
            Line("guidance",phase,Count,P.world.landmarkChoice,site,game.Options[index].name,old,updated);
            Need(repaired?(old.Contains("修复前") && updated.Contains("已修好")):old==updated,"guide");
        }
        string Follow()
        {
            int index=0;
            if(game.Objective.Contains("选路")) {
                string prefix=game.Objective.Substring(0,3)+"ABA"[game.Objective[1]-'2'];
                index=game.Options.FindIndex(x=>x.name.StartsWith(prefix+" "));
                Need(index>=0,"branch "+prefix);
            }
            string title=game.Options[index].name, hint=game.Options[index].hint;
            var site=game.GuideDestination(index);
            CheckGuide(index);
            GoTo(site);
            int row=Enumerable.Range(0,game.SiteCount).FirstOrDefault(i=>game.SiteRow(i).title==title,-1);
            Line("route",phase,Count,site,world.Nav.X,world.Nav.Y,row,title,hint);
            Need(row>=0,"guidance mismatch: "+title+" → "+site);
            Pick(row);
            if(game.Trail.Active) {
                int steps=0;
                while(steps<1200 && game.Trail.Near!=TrailStop.Stone) { Key(None,RightArrow); ++steps; }
                Need(game.Trail.Near==TrailStop.Stone,"white stone unreachable "+game.Trail.X);
                Line("route",phase,Count,"white_stone",game.Trail.X,game.Trail.Y,"",game.Trail.Prompt(keys),steps*17+"ms walking");
                if(phase!="trail") Key(Z);
            }
            return title;
        }
        void Pulse(int x=0,int y=0,InputKey key=None)
        {
            K.X=x; K.Y=y; K.Down=K.Held==key?None:key; K.Held=key;
            world.Frame(CombatFrameClock.TickMs,false);
        }
        void ResetKeys() { K.X=K.Y=0; K.Down=K.Held=None; }
        void ReplayRoom(string node,int limit=0)
        {
            Need(game.Running && game.Battle.EncounterId==node && game.Battle.ElapsedMs==0,"wrong room");
            string initial=Disk;
            int bells=0,retries=0,steps=0;
            foreach(var f in File.ReadLines("input.csv").Where(l=>l.StartsWith("swordsman-clock,"+node+",")).Select(l=>l.Split(','))) {
                int x=int.Parse(f[5]),y=int.Parse(f[6]);
                var key=Enum.Parse<InputKey>(f[7]);
                for(int tick=int.Parse(f[3]);tick<=int.Parse(f[4]);tick++) {
                    if(key==R) Need(game.Defeated && !game.Pending && initial==Disk,"defeat paid or missing");
                    else Need(game.Running,"tape drift "+node+" @"+tick);
                    bool bell=game.First.BellAvailable;
                    Pulse(x,y,key);
                    if(key==R) {
                        Need(game.Running && initial==Disk && game.Battle.Hp==game.Battle.MaxHp && game.Battle.ElapsedMs==0 && game.First.BellAvailable==(node=="C1-04"),"bad retry");
                        ++retries;
                    }
                    if(bell && !game.First.BellAvailable && game.Running) { Need(key==Z && tick==54,"bell"); ++bells; }
                    if(++steps==limit) { ResetKeys(); Need(game.Running && initial==Disk,"early payment"); return; }
                }
            }
            ResetKeys();
            Need(retries==(node.EndsWith("04")?1:0) && bells==(node=="C1-04"?1:0),"bell / retry");
            Need(game.Cleared && !game.Pending && P.world.worldFlags.Contains("clear:"+node),"unsettled "+node);
            Line("combat",phase,node,game.Battle.EncounterBranch,steps,retries,bells,game.Battle.Hp,P.level,Total,Count);
        }
        void Complete(int goal)
        {
            while(Count<goal) {
                int prev=Count;
                string title=Follow();
                if(title.Contains("出发")) {
                    ReplayRoom(title.Split(' ')[0]);
                    string saved=Disk; Key(Z);
                    Need(saved==Disk,"second payout");
                }
                Need(game.Walking,"stalled");
                Verify(prev==2 && P.world.landmarkChoice=="clock"?6:prev+1);
                Note("claim");
            }
            Need(Count==goal,"overshot");
        }
        internal void ContinueTest(string stage)
        {
            phase=stage;
            config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllBytes(Root+"Data/Campaign.json"),json);
            var roster=new CharacterRoster(TestRoot);
            if(stage=="create") {
                Need(!Directory.Exists(TestRoot),"new synthetic folder required");
                roster.CreateCampaign(Primary,"swordsman",config);
                Line("checkpoints","phase,action,job,level,xp,claims,victories,route,cord,ending,map,state,weapon,slots,next,message".Split(','));
                Line("route","phase,claims,guide,x,y,row,title,hint".Split(','));
                Line("combat","phase,node,branch,ticks,retries,bells,hp,level,xp,claims".Split(','));
                Line("raid","phase,mechanic,step,tick,hp,mp,boss,state".Split(','));
                Line("guidance","phase,claims,choice,site,title,original,private_patch".Split(','));
            }
            if(stage=="other") roster.CreateCampaign(Alt,"summoner",config);
            if(stage=="chapter2") {
                Need(roster.Get(roster.Selected).Name==Alt,"other not selected on restart");
                roster.Select(roster.Slots.Single(x=>x.Name==Primary).Id);
            }
            string hero=stage=="other"?Alt:Primary;
            Open(hero);
            switch(stage) {
                case "create": Need(P.level==1 && Count==0 && Weapon=="worn_sword","new sword"); Key(F5); break;
                case "trail": Follow(); Need(game.Trail.Active && Count==0,"trail"); break;
                case "interrupted": Follow(); ReplayRoom("C1-01",210); break;
                case "withdraw": {
                    Follow(); ReplayRoom("C1-01",240);
                    string before=Disk;
                    Key(Escape); Need(controls.Paused,"pause");
                    game.Leave(); controls.SetPaused(false); world.Sync();
                    Need(game.Walking && before==Disk && game.GateLead,"withdraw");
                    break;
                }
                case "won": Follow(); ReplayRoom("C1-01"); Verify(1); break;
                case "repair": {
                    Verify(1); Complete(2);
                    int cost=game.Service.MaterialCount(WorldService.KeyMaterial);
                    string before=Disk;
                    CheckGuide(Enumerable.Range(0,game.Options.Count).Single(i=>game.GuideDestination(i)=="clock"));
                    CheckGuide(Enumerable.Range(0,game.Options.Count).Single(i=>game.GuideDestination(i)=="bridge"));
                    GoTo("clock"); Need(game.SiteIndex==0 && game.Objective.StartsWith("返回"),"repair default"); Pick(0);
                    Need(game.Walking && before==Disk,"cancel spent");
                    GoTo("clock"); Pick(1);
                    Need(game.Walking && P.world.landmarkChoice=="clock" && cost==1 && game.Service.MaterialCount(WorldService.KeyMaterial)==0,"cord");
                    break;
                }
                case "chapter1": {
                    Need(world.Visual.ClockRinging && !world.Visual.BridgeOpen && Count==2,"repair lost");
                    string before=Disk; GoTo("bridge"); Need(game.SiteCount==1,"bridge still selectable"); Pick(0);
                    Need(before==Disk,"bridge changed clock"); Complete(9); break;
                }
                case "other": Need(P.level==1 && game.Summoner && Count==0 && !world.Visual.ClockRinging && game.GateLead,"other slot leaked"); Key(F5); break;
                case "chapter2": Verify(9); Complete(18); break;
                case "chapter3": Verify(18); Complete(27); break;
                case "chapter4": Verify(27); Complete(36); break;
                case "build": BuildForRaid(); break;
                case "boss": case "ending": TrialRun(); break;
                case "reload": {
                    Need(game.Ended && P.world.worldFlags.Count(x=>x==TrialGate.CompletionFlag)==1 && world.Near=="gate","not at town after reload");
                    string before=Disk;
                    OpenSummit(); visitChoices.Single(c=>c.text=="重读尾页").choose();
                    Need(visitPage==VisitPage.SouthGate && storyIndex==ReadStory().Pages.Count-1 && ReadStory().Pages.Last().title=="尾声 · 留门" && before==Disk,"epilogue reread");
                    break;
                }
                default: throw new ArgumentException(stage);
            }
            if(stage.StartsWith("chapter")) Need(P.level==new[]{10,20,35,50}[stage.Last()-'1'],"chapter level");
            Seal(hero);
        }
        void BuildForRaid()
        {
            Verify(36); GoTo("workshop");
            var built=game.Service.Craft("tempered_blade","new-blade");
            Need(built.Ok,built.Message);
            Note("crafted"); world.Close();
            GoTo("storage"); Need(game.Service.Equip(built.Item.instanceId,"weapon").Ok,"equip"); Note("equipped"); world.Close();
            GoTo("dojo");
            for(int i=0;i<3;i++) {
                var action=Campaign.Slots[i];
                string next=game.SkillChoices[i==0?3:i].skill.id;
                if(P.skillLoadout.Resolve(action,game.Service.CreateBuild())!=next)
                    Need(game.SetSkill(action,P.skillLoadout.Resolve(action,game.Service.CreateBuild()),next),"skill "+i);
            }
            world.Close(); Key(F5);
        }
        void TrialRun()
        {
            Verify(36);
            Need(!game.Ended && Weapon=="tempered_blade" && Slots=="swordsman_edge_storm/swordsman_parry/swordsman_skyfall","build lost");
            Crossing(); Enter(QuayMap.Summit);
            string before=Disk;
            var t=game.Trial;
            Need(t.Sample.Seats.Length==1 && t.EquippedItem("weapon").itemId==Weapon && string.Join("/",t.EquippedSkills)==Slots,"trial build");
            for(int k=0;k<6000 && game.Running;k++) Pulse();
            Need(game.Defeated && before==Disk,"raid defeat"); Note("defeated");
            Pulse(key:R); Need(game.Running && t.Elapsed==0 && t.Step==0,"raid retry");
            int seen=0;
            while(game.Running && t.Elapsed<8000) {
                var f=t.Sample;
                var c=RaidPilot.Next(f,0).Combat;
                Pulse(c.Horizontal,c.Depth,c.Guard?D:c.Break?S:c.BasicAttack?X:None);
                if(f.Step!=t.Step || !game.Running) {
                    seen|=1<<f.Step;
                    Line("raid",phase,f.Name,f.Step,t.Elapsed,t.Hp,t.Mp,t.BossHp,t.State);
                }
            }
            ResetKeys();
            Need(seen==63 && game.Cleared && t.BossHp==0 && t.PendingEndingId!=null && before==Disk,"raid victory "+seen+" "+t.Failure);
            if(phase=="boss") return;
            using(Lock()) {
                Key(Z); Need(game.Pending && before==Disk && !game.Ended,"failed ending payment");
                Record("locked-no-payment");
            }
            Key(Z);
            Need(game.Ended && !world.AtQuay && visitPage==VisitPage.SouthGate && game.Walking,"homecoming");
            var old=new ProfileStorage(path+".bak").Load().Profile;
            old.world.worldFlags.Add(TrialGate.CompletionFlag);
            Need(ProfileCodec.Encode(old)==Current,"ending changed more than one flag");
            Record("home");
        }
    }
}
