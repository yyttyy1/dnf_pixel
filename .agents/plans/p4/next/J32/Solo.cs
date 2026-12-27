using System;
using System.Collections.Generic;
using System.Diagnostics.Tracing;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal static class J32Probe
    {
        // Record attempts as well as success. The test does not change any real network settings.
        sealed class NetworkEvents : EventListener
        {
            public int Count;
            protected override void OnEventSourceCreated(EventSource s)
            {
                if (s.Name.StartsWith("System.Net.",StringComparison.Ordinal)) EnableEvents(s,EventLevel.Verbose);
            }
            protected override void OnEventWritten(EventWrittenEventArgs e) => System.Threading.Interlocked.Increment(ref Count);
        }
        public static void Main()
        {
            CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
            Time.unscaledDeltaTime = 1f/120;
            using var watch = new NetworkEvents();
            M4Game.Offline.Run();
            if (watch.Count != 0) throw new Exception("unexpected System.Net events: " + watch.Count);
            Console.WriteLine("PASS System.Net events=0; no joined party, seat, transport or expedition.id");
        }
    }

    public sealed partial class M4Game
    {
        internal sealed class Offline
        {
            static readonly byte[] Raw = File.ReadAllBytes(Root+"Data/Campaign.json");
            static readonly CombatConfig Shared = JsonSerializer.Deserialize<CombatConfig>(Raw,json);
            static readonly string[] Jobs = {"swordsman", "summoner"};
            static readonly List<(string Job, string Build, string Effects, int Cooldown, float Recovery)> Metrics = new();
            readonly string dir, batch;
            readonly string[] ids;
            readonly Dictionary<string,string> bytes = new(), payload = new();
            static string Hash(string file) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(file)));
            static void Expect(bool ok, string why) { if (!ok) throw new InvalidOperationException(why); }
            static void Row(string report, params object[] row) => File.AppendAllText(report+".csv",string.Join(",",row)+"\n");
            Offline(int i)
            {
                batch = "pair" + i;
                dir = Path.GetFullPath(batch);
                Expect(!Directory.Exists(dir), "fresh scratch only");
                var roster = new CharacterRoster(dir);
                var catalog = new ProgressionCatalog(Shared);
                var sword = RaidProfiles.Create(catalog, Jobs[0], "ABC"[i].ToString());
                var mage = RaidProfiles.Create(catalog, Jobs[1], "BCA"[i].ToString());
                var original = roster.Selected;
                new ProfileStorage(roster.SavePath(original)).Save(sword);
                roster.Rename(original, "试剑");
                roster.Create("试铃", Jobs[1], file => new ProfileStorage(file).Save(mage));
                var other = roster.Selected;
                roster.CreateCampaign("初行", Jobs[i%2], Shared);
                ids = new[]{original,other,roster.Selected};
                foreach (var id in ids)
                {
                    bytes[id] = Hash(roster.SavePath(id));
                    payload[id] = ProfileCodec.Encode(roster.Preview(id,Shared));
                }
            }
            void CheckSaves(M4Game p, string label, bool changed=false)
            {
                var r = new CharacterRoster(dir);
                var selected = r.Selected;
                Expect(!r.Locked && r.Count==3 && p.path==r.SavePath(selected), "slot path "+label);
                Expect(!p.openingExpedition && !p.expedition.Active && p.expedition.Seat==null && p.world.Party==null &&
                    !p.HasCarry && !Directory.EnumerateFiles(dir,"expedition.id",SearchOption.AllDirectories).Any(), "network state "+label);
                if (changed)
                {
                    var previous = new ProfileStorage(p.path+".bak").Load().Profile;
                    Expect(previous!=null && ProfileCodec.Encode(previous)==payload[selected], "wrong backup");
                    previous.world.worldFlags.Add(TrialGate.CompletionFlag);
                    payload[selected] = ProfileCodec.Encode(previous);
                    bytes[selected] = Hash(p.path);
                }
                foreach (var id in ids)
                {
                    var file = r.SavePath(id);
                    Expect(Hash(file)==bytes[id], "save bytes "+label+" "+r.Get(id).Name);
                    var read = new ProfileStorage(file).WithCatalog(r.CatalogFor(id,Shared)).Load();
                    Expect(read.Status==ProfileLoadStatus.Current && ProfileCodec.Encode(read.Profile)==payload[id],"payload "+label);
                }
                Expect(ProfileCodec.Encode(p.P)==payload[selected] && p.P.classId==r.Get(selected).ClassId, "live slot "+label);
                int endings = p.P.world.worldFlags.Count(s=>s==TrialGate.CompletionFlag);
                Expect(endings==(p.game.Ended?1:0) && p.ReadStory().Pages.Last().title.StartsWith("尾声")==p.game.Ended &&
                    !p.P.world.claimedWorldRewards.Any(s=>s.StartsWith("expedition.v1.")), "ending projection "+label);
                Row("saves",batch,r.Get(selected).Name,p.P.classId,p.P.activePresetId,p.P.level,label,p.world.MapId,p.game.Trial.State,
                    p.game.Pending,p.game.Service.ActiveAdventures,endings,p.P.claimedRewards.Count,p.ReadStory().Pages.Last().title,
                    bytes[ids[0]],bytes[ids[1]]);
            }
            M4Game Select(int index, bool ended, string label)
            {
                var roster = new CharacterRoster(dir);
                var target = ids[index];
                Expect(ProfileCodec.Encode(roster.Preview(target,Shared))==payload[target], "preview");
                if (roster.Selected!=target) roster.Select(target);
                roster = new CharacterRoster(dir);
                var p = new M4Game { config=Shared, path=roster.SavePath(roster.Selected) };
                p.Host(); p.ConfigureExpedition(dir,Raw);
                Expect(roster.Selected==target && p.game.Ended==ended && p.game.Trial.State==TrialState.Town &&
                    p.game.Trial.Sample==null && !p.world.AtQuay && p.game.Service.ActiveAdventures==0 &&
                    !p.game.Pending && p.game.Trial.PendingEndingId==null, "restart "+label);
                CheckSaves(p,label);
                return p;
            }
            static string Effects(CombatBuild b) => string.Join("/",new[]{b.cooldownScale,b.damageTakenPercent,b.basicHitMpBonus,
                b.basicHitHighHpBonus,b.highHpThresholdPercent,b.chaseHitCooldownRefundMs,b.perfectBlockBreakBonusPercent});
            static string BaseStats(CombatBuild b) => string.Join("/",new[]{b.maxHp,b.maxMp,b.attackScale,b.damageReductionPercent});
            void EnterAlone(M4Game p)
            {
                var game = p.game;
                Expect(p.P.level==50 && p.world.SouthRingOpen && game.ReadSummit().Ready,"no summit");
                p.Crossing(); p.Enter(QuayMap.Summit);
                var t = game.Trial;
                var b = t.Build;
                var raw = game.Service.CreateBuild();
                var rules = CampaignTables.Rules.Single();
                Expect(game.InTrial && game.Running && t.Sample.Seats.Length==1 && t.Sample.Seats[0].Job==p.P.classId &&
                    t.PresetId==p.P.activePresetId && (t.Caster!=null)==game.Summoner && game.Service.ActiveAdventures==1, "admission");
                Expect(BaseStats(raw)!=BaseStats(b) && b.maxHp==rules.MaxHp && b.maxMp==rules.MaxMp &&
                    b.attackScale==rules.AttackScale && b.damageReductionPercent==rules.Defense && t.Hp==rules.MaxHp &&
                    t.Mp==rules.MaxMp && Effects(b)==Effects(raw),"normalized build");
                var outfit = CombatBuildFactory.ActivePreset(p.P);
                Expect(EquipmentPreset.Slots.All(s=>(t.EquippedItem(s)?.instanceId??"")== (outfit.Get(s)??"")) &&
                    t.EquippedSkills.SequenceEqual(p.P.skillLoadout.Snapshot(raw)), "equipped items and skills");
                var next = t.PresetId=="build_a" ? "build_b" : "build_a";
                Expect(game.Service.SwitchPreset(next).Code==ProgressionCode.Locked && !game.StartSoloTrial(), "lock");
                CheckSaves(p,"enter");
            }
            string Fight(M4Game p, bool first)
            {
                var t = p.game.Trial;
                var role = p.P.classId;
                var plan = t.PresetId;
                if (first)
                {
                    for (int i=0;p.game.Running && i<6000;i++) p.game.Tick(default);
                    Expect(p.game.Defeated && !p.game.Pending && t.PendingEndingId==null && !p.game.Ended &&
                        !t.TryRecordEnding("practice",out _),"defeat");
                    CheckSaves(p,"failed:"+t.Failure);
                    p.game.Retry();
                    Expect(t.Step==0 && t.Elapsed==0 && p.game.Running && t.PresetId==plan && t.Hp==t.Build.maxHp &&
                        t.Mp==t.Build.maxMp && p.game.Service.ActiveAdventures==1,"restart");
                }
                int stage=0, start=0, cd=0;
                float recovery=0;
                while (p.game.Running && t.Elapsed<8000)
                {
                    var f = t.Sample;
                    Expect(f.Step==stage && f.Name==CampaignTables.Cues[stage].Name && f.Seats.Length==1 && f.Seats[0].Job==role,
                        "solo cue or occupant "+stage);
                    p.game.Tick(RaidPilot.Next(f,0).Combat);
                    var next=t.Sample;
                    var seat=next.Seats.Single();
                    if (f.Step==2 && recovery==0 && seat.Mp>0) recovery=seat.Mp;
                    cd=Math.Max(cd,seat.InterruptCooldown);
                    if (f.Step!=next.Step || !p.game.Running)
                    {
                        Row("phases",batch,role,plan,first?"first":"replay",stage,f.Name,start,next.Elapsed,seat.Hp,seat.Mp,
                            seat.Beats,seat.Interrupts,seat.Swaps,seat.CoreDamage,next.BossHp,next.State);
                        stage++; start=next.Elapsed;
                    }
                }
                Expect(stage==6 && p.game.Cleared && t.BossHp==0 && t.Sample.Seats.Single().CoreDamage>0 &&
                    first==(t.PendingEndingId!=null),$"{role} {plan} step={stage} {t.Failure}");
                Expect(!t.TryRecordEnding("practice",out _),"spurious receipt");
                CheckSaves(p,first?"victory-unconfirmed":"rematch-won");
                Row("builds",batch,role,plan,first?"first":"replay",BaseStats(p.game.Service.CreateBuild()),BaseStats(t.Build),
                    Effects(t.Build),recovery,cd,t.Elapsed,t.Hp,t.Mp);
                if (first) Metrics.Add((role,plan,Effects(t.Build),cd,recovery));
                else Expect(Metrics.Contains((role,plan,Effects(t.Build),cd,recovery)),"inconsistent replay");
                return t.PendingEndingId;
            }
            string FirstWin(int i, string otherTicket=null)
            {
                var p=Select(i,false,"load");
                Practice(p);
                EnterAlone(p);
                var ticket=Fight(p,true);
                if (otherTicket!=null)
                {
                    Expect(!p.game.Trial.TryRecordEnding(otherTicket,out _) && p.game.Trial.PendingEndingId==ticket,
                        "foreign ticket replaced a real victory");
                    CheckSaves(p,"reject-foreign-during-victory");
                }
                using (p.Lock()) p.game.Confirm();
                Expect(!p.game.Ended && p.game.Pending && p.game.Trial.PendingEndingId==ticket &&
                    p.game.Service.ActiveAdventures==1, "failed save must remain pending");
                CheckSaves(p,"blocked");
                p.game.Confirm();
                Expect(p.game.Ended && !p.game.Pending && !p.world.AtQuay && p.visitPage==VisitPage.SouthGate &&
                    p.storyIndex==p.ReadStory().Pages.Count-1 && p.game.Service.ActiveAdventures==0 &&
                    !p.game.Trial.TryRecordEnding(ticket,out _), "handoff");
                CheckSaves(p,"committed",true);
                p.CloseVisit(); p.canvas.Dispose();
                return ticket;
            }
            void Rematch(int i, string ticket)
            {
                var p = Select(i,true,"reload");
                p.OpenSummit();
                p.visitChoices.Single(c=>c.text=="重读尾页").choose();
                Expect(p.visitPage==VisitPage.SouthGate && p.storyIndex==p.ReadStory().Pages.Count-1, "read epilogue");
                p.CloseVisit(); p.Frame();
                CheckSaves(p,"reread");
                Practice(p);
                EnterAlone(p);
                Expect(!p.game.Trial.TryRecordEnding(ticket,out _),"old ticket");
                Fight(p,false);
                Expect(p.world.DoorResult, "rematch return options");
                p.world.ChooseExit(2);
                Expect(p.game.Ended && !p.world.AtQuay && !p.game.InRoom && p.visitPage==VisitPage.SouthGate &&
                    p.game.Service.ActiveAdventures==0, "rematch return");
                CheckSaves(p,"home-again");
                p.canvas.Dispose();
            }
            // Use the real practice owner and peer with in-memory messages. No IP or listener.
            static int Buttons(BellRaid raid,int i)
            {
                var fighter=raid.Team[i];
                int x=raid.Exposed ? BellRaid.X+(i==0?-70:70) : raid.PadX(i);
                int y=raid.Exposed ? BellRaid.Y : raid.PadY(i);
                int mask=raid.Exposed ? BellRaid.Slash|BellRaid.Heavy : 0;
                if (fighter.X!=x) mask|=fighter.X<x?BellRaid.Right:BellRaid.Left;
                if (fighter.Y!=y) mask|=fighter.Y<y?BellRaid.Down:BellRaid.Up;
                if (raid.BeamIn<=15) mask|=BellRaid.Jump;
                return mask;
            }
            void Practice(M4Game p)
            {
                string local;
                if (p.game.Summoner)
                {
                    var room=new FamiliarTrial();
                    int victories=0;
                    room.Sound=s=>{ if(s=="TrialVictory") victories++; };
                    for(int n=0;n<FamiliarTrial.Limit && !room.Finished;n++)
                    {
                        if (room.Warning==45 && room.Wave) room.Issue(FamiliarTrial.Order.Ward);
                        foreach (var skill in new[]{FamiliarTrial.Order.Ember,FamiliarTrial.Order.Mist,FamiliarTrial.Order.Stone})
                            room.Issue(skill);
                        room.Issue(FamiliarTrial.Order.Rally);
                        int axis = room.Warning>0 && !room.Wave ? (room.LockX<263?1:-1) : 0;
                        room.Advance(1f/FamiliarTrial.Hz,axis);
                    }
                    Expect(room.State==FamiliarTrial.Stage.Won && victories==1 && !p.game.Trial.TryRecordEnding("TrialVictory",out _),
                        "familiar trial may signal victory but owns no ending");
                    local="FamiliarTrial:Won@"+room.Tick;
                }
                else
                {
                    var room=new SwordYard();
                    for(int n=0;n<900 && !room.Medal;n++)
                    {
                        if (room.Active<0 || room.CanLink && room.Cool[0]==0) room.Request(0);
                        room.Advance(1f/120,0);
                    }
                    Expect(room.Medal && room.Best>=12,"sword medal");
                    local="SwordYard:Medal@"+room.Best;
                }
                CheckSaves(p,local);
                BellLink peer=null;
                p.lobbyDuel=new CoopDuel(true,packet=>peer.Receive(packet),p.keys);
                peer=new BellLink(false,p.lobbyDuel.Receive);
                var owner=(BellLink)typeof(CoopDuel).GetField("link",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(p.lobbyDuel);
                Expect(p.PracticeActive && !p.HasExpedition && !p.BeginExpedition(true), "practice separation");
                for (int n=0;!owner.Raid.Over && n<=BellRaid.MaxTime;n++)
                {
                    peer.Advance(1f/BellRaid.Hz,Buttons(peer.Raid,1));
                    owner.Advance(1f/BellRaid.Hz,Buttons(owner.Raid,0));
                }
                Expect(peer.Raid.Hp==0 && owner.Raid.Hp==0 && owner.Raid.Pairs>0 && !p.game.InRoom &&
                    !p.game.Pending && p.game.Service.ActiveAdventures==0 && !p.ConfirmExpedition() &&
                    !p.game.Trial.TryRecordEnding("practice",out _),"practice won without settlement");
                Row("practice",batch,p.P.classId,p.P.activePresetId,p.game.Ended,local,owner.Raid.Pairs,owner.Raid.Time,owner.Raid.Hp,
                    peer.Raid.Hp,p.game.Service.ActiveAdventures,p.game.Pending);
                p.LobbyFight(false);
                Expect(!p.PracticeActive && p.HasExpedition, "practice exit");
                CheckSaves(p,"practice-victory");
            }
            void Test(int first)
            {
                string a=FirstWin(first);
                var other=Select(1-first,false,"switch-unfinished");
                Expect(!other.game.Trial.TryRecordEnding(a,out _), "other ending");
                CheckSaves(other,"reject-foreign");
                other.canvas.Dispose();
                var fresh=Select(2,false,"switch-new");
                Expect(fresh.P.level==1 && !fresh.world.SouthRingOpen && !fresh.game.StartSoloTrial() &&
                    !fresh.game.Trial.TryRecordEnding(a,out _), "new slot admission");
                CheckSaves(fresh,"reject-new");
                fresh.canvas.Dispose();
                Rematch(first,a);
                string b=FirstWin(1-first,a);
                Expect(a!=b,"same receipt");
                Rematch(1-first,b);
                foreach(var i in new[]{first,1-first,2}) Select(i,i!=2,"final-switch").canvas.Dispose();
                Console.WriteLine($"PASS {batch} {Jobs[first]} first; 2 endings, 2 failed saves recovered, 2 rematches, 4 local goals, 4 practice victories");
            }
            internal static void Run()
            {
                Row("phases","pair,job,preset,run,step,stage,fromTick,toTick,hp,mp,beats,interrupts,swaps,coreDamage,bossHp,state");
                Row("builds","pair,job,preset,run,rawHP_MP_atk_def,syncedHP_MP_atk_def,cd_taken_mp_high_threshold_refund_counter,firstMpAfterDrain,maxInterruptCooldown,ticks,hp,mp");
                Row("saves","pair,slot,job,preset,level,action,map,trial,pending,active,endings,claims,lastPage,swordSHA256,mageSHA256");
                Row("practice","pair,selectedJob,preset,alreadyEnded,localPractice,pairs,tick,hostBossHp,peerBossHp,active,pending");
                for (int i=0;i<3;i++) new Offline(i).Test(i%2);
                foreach(var job in Jobs)
                {
                    var rows=Metrics.Where(r=>r.Job==job).ToArray();
                    var a=rows.Single(r=>r.Build=="build_a");
                    var b=rows.Single(r=>r.Build=="build_b");
                    var c=rows.Single(r=>r.Build=="build_c");
                    Expect(rows.Select(r=>r.Effects).Distinct().Count()==3 && a.Cooldown>0 && a.Cooldown<b.Cooldown &&
                        b.Cooldown==c.Cooldown && c.Recovery>b.Recovery && b.Recovery==a.Recovery, "build contrast "+job);
                    Console.WriteLine($"PASS {job}: 3 distinct loadouts, observed MP/CD contrast after sync");
                }
            }
        }
    }
}
