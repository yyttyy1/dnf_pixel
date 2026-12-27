using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Diagnostics.Tracing;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.SoloTrial;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure {
    public sealed partial class M4Game {
        internal Campaign Live => game;
        internal CampaignControls Pad => controls;
        internal WorldDriver Map => world;
        internal static M4Game Boot(string save, CombatConfig data) {
            var p = new M4Game { path=save, config=data };
            p.Host();
            return p;
        }
        internal void Cross() => Crossing();
        internal void Door(int n) => Enter(n);
        internal void ExitDoor(int n) { world.ChooseExit(1); Landing(n); }
        internal void Home() {
            Must(visitPage==VisitPage.SouthGate && storyIndex==ReadStory().Pages.Count-1 &&
                 !world.AtQuay && world.Nav.X==720 && world.Nav.Y==728, "homecoming");
            Record("south-gate"); CloseVisit(); world.Sync(); Record("town");
        }
        internal void Reread() {
            Must(ReadStory().Pages.Last().title.StartsWith("尾声"),"missing epilogue");
            OpenSummit(); visitChoices.Single(c=>c.text=="重读尾页").choose();
            Must(visitPage==VisitPage.SouthGate && storyIndex==ReadStory().Pages.Count-1,"reread");
            CloseVisit(); world.Sync(); Record("restart");
        }
    }
}

internal sealed partial class Replay {
    sealed class NetworkEvents : EventListener {
        internal int Count;
        protected override void OnEventSourceCreated(EventSource s) {
            if (s.Name.StartsWith("System.Net.",StringComparison.Ordinal)) EnableEvents(s,EventLevel.Verbose);
        }
        protected override void OnEventWritten(EventWrittenEventArgs e) => System.Threading.Interlocked.Increment(ref Count);
    }
    static int Main(string[] args) {
        using var watch=new NetworkEvents();
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        UnityEngine.Time.unscaledDeltaTime=1f/120;
        cfg=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllBytes("Project/Assets/Data/Campaign.json"),new JsonSerializerOptions { IncludeFields=true });
        stage="j30";
        try {
            var r=new Replay(args[0],args[1]!="start");
            if(args[1]=="restart") r.Restart(); else r.Play(args[1]=="continue");
            r.Check(watch.Count==0,"network events");
            Console.WriteLine($"PASS {args[0]} {args[1]} System.Net=0");
            return 0;
        } catch(Exception ex) { Console.Error.WriteLine(ex); return 1; }
    }
    readonly string root=Path.GetFullPath("roster"), selected;
    readonly M4Game host;
    Replay(string way,bool restart) {
        route=way; job="summoner"; mage=true; id=job+"-"+way; forks=route=="bridge"?"BBB":"ABA";
        Check(Directory.Exists(root)==restart,"fresh isolated directory");
        var r=new CharacterRoster(root);
        if(!restart) {
            Check(r.Count==1 && !r.Locked && r.Selected==CharacterRoster.Original,"initial roster");
            r.CreateCampaign("铃枝",job,cfg);
        }
        selected=r.Selected; path=r.SavePath(selected);
        Check(selected!=CharacterRoster.Original && File.Exists(path),"selected save");
        host=M4Game.Boot(path,cfg); game=host.Live; controls=host.Pad;
        UnityKeyboardAdapter.Set(0,0,None);
        game.Signal=Signal;
    }
    string Hash => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));
    static StreamWriter saves,steps,menu;
    void Load()=>Save("main:"+P.claimedRewards.Count);
    void LogMenu(string title,int index)=>menu.WriteLine($"gate,{title},{index},{game.Options[index].name}");
    void Save(string station) {
        var r=new CharacterRoster(root);
        var item=new ProfileStorage(path).WithCatalog(r.CatalogFor(selected,cfg)).Load();
        Check(!r.Locked && r.Selected==selected && r.Count==2 && r.Get(selected).ClassId==job &&
            r.Get(selected).Name=="铃枝" && r.SavePath(selected)==path && !File.Exists(r.SavePath(CharacterRoster.Original)) &&
            item.Status==ProfileLoadStatus.Current && Snapshot==ProfileCodec.Encode(item.Profile) && P.classId==job &&
            host.Map.Party==null && !P.world.claimedWorldRewards.Any(x=>x.StartsWith("expedition.")),"disk or owner "+station);
        ++reloads;
        string inventory=string.Join("|",P.inventory.Select(i=>i.itemId));
        string items=string.Join("|",P.materials.Select(i=>i.itemId+":"+i.quantity));
        saves.WriteLine($"{station},{host.Map.MapId},{P.level},{XP},{P.encounterCounter},{P.claimedRewards.Count},{P.world.landmarkChoice},{P.gold},{P.activePresetId},{P.weaponForge.level},{inventory},{items},{P.echo.Wins},{P.echo.Pieces},{P.echo.Count},{game.Ended},{game.Pending},{Hash}");
    }
    void Play(bool resume) {
        using (frames=Csv("frames","route,room,attempt,tick,x,y,key"))
        using (events=Csv("events","route,room,attempt,tick,event,source,target,detail,command,pet,attack,amount"))
        using (mechanics=Csv("mechanics","route,room,attempt,tick,milestone,x,y,bossX,bossY,bossHp,phase,core,detail"))
        using (skills=Csv("skills","route,room,level,tick,action,slot,skill,detail"))
        using (rooms=Csv("rooms","route,room,branch,attempt,level,ticks,hp,commands,petHits,combos,petKills,interrupts,bells,phase2,deaths,clears,run,result"))
        using (journey=Csv("journey","route,step,level,xp,battles,claims,added,reloads,summit"))
        using (results=Csv("results","route,forks,seed,level,xp,battles,claims,reloads,retries,commands,petHits,combos,petKills,interrupts,bells,phase2,lockRetry,result"))
        using (steps=Csv("phases","step,name,start,end,hp,mp,beats,interrupts,swaps,coreDamage,boss,state"))
        using (menu=Csv("menu","site,prompt,row,choice"))
        using (saves=Csv("saves","station,map,level,xp,encounters,claims,landmark,gold,preset,forge,inventory,materials,echoWins,pieces,patterns,ended,pending,sha256")) {
            if(!resume) Journey();
            else {
                Check(Hash==File.ReadAllText("parent.sha256").Trim() && game.ReadSummit().Ready,"prior character");
                Save("resume");
            }
            Finish();
        }
    }
    void Grow() {
        var s=game.Service;
        foreach(var name in new[]{"signal_belt","tide_ring","ashguard_mail","watchman_staff"}) {
            var def=s.Catalog.Item(name);
            if(!P.inventory.Any(a=>a.itemId==name)) {
                var make=s.Craft(def.recipeId,s.NextForgeRequest);
                Check(make.Ok && make.Item.itemId==name,"craft "+name+":"+make.Message);
                Save("craft-"+name);
            }
            var item=P.inventory.First(a=>a.itemId==name);
            var equip=s.Equip(item.instanceId,def.slot);
            Check(equip.Ok && CombatBuildFactory.ActivePreset(P).Get(def.slot)==item.instanceId,"equip "+name+":"+equip.Message);
            Save("equip-"+name);
        }
        Console.WriteLine("PASS crafted belt/ring, equipped mail/staff + accessories");
    }
    void Finish() {
        Check(game.Walking && game.CanEcho && game.ReadSummit().Ready && P.claimedRewards.Count==36 &&
              P.level==50 && P.encounterCounter==14 && XP==76433,"admission");
        Grow(); host.Cross();
        for(int i=0;i<4;i++) {
            host.Door(i); node=EchoLedger.Rooms[i];
            Check(game.Echo?.Index==i && !game.InTrial,"echo entry");
            Begin("echo"); var pilot=new EchoPilot();
            while(game.Running && tick<30000) {
                var (x,y,k)=pilot.Keys(game,tick,true); pilot.Held(k); Frame(x,y,k);
            }
            Check(host.Map.DoorResult && game.Cleared && game.Echo.Counter && P.echo.Wins==i+1 && P.echo.Pieces==i+1 &&
                  dead.Contains(Boss.InstanceId) && strikes>0 && P.echo.Pending==null,"echo win");
            End(true); Save("echo-"+node);
            Console.WriteLine($"{node} echo ticks={tick} hp={B.Hp} cmds={orders} hits={strikes} kills={petKills} counter={game.Echo.Counter} wins={P.echo.Wins}");
            host.ExitDoor(i);
        }
        host.Door(QuayMap.Home);
        foreach(var item in new[]{"signal_belt","tide_ring"}) {
            Check(game.BuyEcho(item),"echo trade"); Save("buy-"+item);
            Check(game.TurnEcho(P.activePresetId,item,true),"echo turn"); Save("turn-"+item);
        }
        Check(P.echo.Pieces==0 && P.echo.Used(P.activePresetId)==2,"echo balance");
        host.Cross(); host.Door(QuayMap.Summit); Summit();
    }
    void Summit() {
        var t=game.Trial; var rules=CampaignTables.Rules.Single();
        Check(game.InTrial && t.Caster!=null && t.Sample.Seats.Single().Job==job && game.Running &&
            t.Build.maxHp==rules.MaxHp && t.Build.maxMp==rules.MaxMp && t.Build.attackScale==rules.AttackScale &&
            t.EquippedSkills.SequenceEqual(P.skillLoadout.Snapshot(game.Service.CreateBuild())) &&
            t.PresetId==P.activePresetId && game.Service.ActiveAdventures==1,"trial entry");
        Save("solo-entry"); var before=Hash; int seen=0,start=0;
        int count=0,petHits=0;
        long run=t.Caster.Summon.RunId;
        t.Caster.SummonSignal+= e=> {
            Check(e.RunId==run,"wrong trial owner");
            if(e.Kind.StartsWith("summon.command.")) Check(e.CommandSequence==++count,"trial sequence");
            if(e.Kind.StartsWith("summon.hit.") && e.PetInstanceId!=0) {
                Check(e.Amount>0 && e.CommandSequence>0 && e.CommandSequence<=count && e.AttackSequence>0 &&
                    attacks.Add((e.RunId,e.PetInstanceId,e.AttackSequence)),"trial attack");
                ++petHits;
            }
            events.WriteLine($"{id},trial,{seen},{tick},{e.Kind},,,{e.Outcome},{e.CommandSequence},{e.PetInstanceId},{e.AttackSequence},{e.Amount}");
        };
        UnityKeyboardAdapter.Set(0,0,None);
        while(game.Running && t.Elapsed<8000) {
            var f=t.Sample;
            Check(f.Step==seen && f.Name==CampaignTables.Cues[seen].Name,"cue");
            var input=RaidPilot.Next(f,0).Combat;
            InputKey key=input.Ward?Z:input.Break?S:input.BasicAttack?X:None;
            tick=t.Elapsed+1; frames.WriteLine($"{id},trial,{seen},{tick},{input.Horizontal},{input.Depth},{key}");
            UnityKeyboardAdapter.Set(input.Horizontal,input.Depth,key);
            controls.Frame(CombatFrameClock.TickMs);
            var next=t.Sample; var p=next.Seats.Single();
            if(f.Step!=next.Step || !game.Running) {
                steps.WriteLine($"{seen},{f.Name},{start},{next.Elapsed},{p.Hp},{p.Mp},{p.Beats},{p.Interrupts},{p.Swaps},{p.CoreDamage},{next.BossHp},{next.State}");
                seen++; start=next.Elapsed;
            }
        }
        Check(seen==6 && t.BossHp==0 && game.Cleared && !game.Ended && t.PendingEndingId!=null &&
            t.Sample.Seats.Single().CoreDamage>0 && Hash==before,"solo battle "+t.Failure);
        Console.WriteLine($"solo commands={count} petHits={petHits}"); Save("victory");
        UnityKeyboardAdapter.Set(0,0,None); controls.Frame(CombatFrameClock.TickMs);
        UnityKeyboardAdapter.Set(0,0,Z); controls.Frame(CombatFrameClock.TickMs);
        Check(game.Ended && game.Walking && !game.Pending && game.Service.ActiveAdventures==0 &&
              P.claimedRewards.Count==36 && P.encounterCounter==14 && P.world.worldFlags.Count(f=>f==TrialGate.CompletionFlag)==1,
              "ending");
        host.Home(); Save("south-gate");
        File.WriteAllText("end.sha256",Hash); File.WriteAllText("slot.txt",selected);
        Console.WriteLine($"PASS solo {seen} phases, 1 ending; map={host.Map.MapId}, wins={P.echo.Wins}, claims={P.claimedRewards.Count}");
    }
    void Restart() {
        using(saves=Csv("restart","station,map,level,xp,encounters,claims,landmark,gold,preset,forge,inventory,materials,echoWins,pieces,patterns,ended,pending,sha256")) {
            Check(File.ReadAllText("end.sha256")==Hash && selected==File.ReadAllText("slot.txt") && game.Ended &&
                  game.Walking && !host.Map.AtQuay && game.Trial.State==TrialState.Town && game.Trial.Sample==null &&
                  game.Service.ActiveAdventures==0 && P.echo.Wins==4 && P.echo.Used(P.activePresetId)==2 &&
                  P.world.worldFlags.Count(f=>f==TrialGate.CompletionFlag)==1,"restart");
            Save("restart"); host.Reread(); Save("reread");
            Check(File.ReadAllText("end.sha256")==Hash,"reread mutated save");
        }
    }
}
