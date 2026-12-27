using System;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal sealed partial class Loopback
        {
            static string folder;
            static bool legacy;
            readonly string[] expected = new string[2];
            readonly int[] chosen = new int[2], starts = new int[2], ticks = new int[2], prior = new int[2];
            readonly bool[] seen = new bool[2];
            string[][] saved;
            int Index(int i) => Seat(i).Link.LocalSeat;
            static int Hits(RaidSeat member) => member.LiftContacts + member.ArcContacts;
            static float Cooldown(RaidSeat member) => member.LiftCooldownMs + member.ArcCooldownMs;
            string Hint(int i) => ExpeditionForms.Hints(Seat(i).View,Index(i),pair[i].keys,pair[i].game.Service.Catalog.Config);

            void Equip(int offset)
            {
                for(int i=0; i<2; i++)
                {
                    var p=pair[i]; var owner=p.game.Service;
                    if (legacy || p.game.Summoner) continue;
                    expected[i]=i==0 ? SwordForms.Lift : SwordForms.Arc;
                    chosen[i]=(i+offset)%3;
                    var key=Campaign.Slots[chosen[i]];
                    int previous=Array.IndexOf(p.P.skillLoadout.Snapshot(owner.CreateBuild()),expected[i]);
                    if(previous>=0)
                        Check(owner.TrySetSkill(Campaign.Slots[previous],expected[i],null,out var error),error);
                    string old=p.P.skillLoadout.Resolve(key,owner.CreateBuild());
                    Check(owner.TrySetSkill(key,old,expected[i],out string why),why);
                    Check(p.keys.Profile.Assign(key,InputKey.RightControl,BindingConflictResolution.Swap).Changed,"remap");
                }
                saved=pair.Select(p=>p.P.skillLoadout.Snapshot(p.game.Service.CreateBuild())).ToArray();
            }

            void Admission()
            {
                for(int i=0; i<2; i++)
                {
                    var view=Seat(i).View;
                    Check(saved[i].SequenceEqual(view.Slots),"wrong roster projection");
                    if (expected[i]!=null)
                        Check(Hint(i).Contains(pair[i].keys.KeyLabel(Campaign.Slots[chosen[i]])) && Hint(i).Contains("开核后"),"mapped hint");
                    else Check(Hint(i).Split("停用").Length==4,"legacy hint: "+Hint(i));
                    var owner=pair[i].game.Service;
                    Check(!owner.TrySetSkill(Campaign.Slots[0],saved[i][0],null,out _),"changed active loadout");
                    var hud=new RaidHudCanvas();
                    var labels=new RaidHudKeys {SlotHint=Hint(i)};
                    foreach(var size in new[]{(640,360),(480,900)})
                    {
                        view.Draw(Seat(i).Link,labels,size.Item1,size.Item2,hud);
                        var line=hud.Commands.Single(c=>c.Kind==RaidHudKind.Text && c.Value==labels.SlotHint);
                        Check(line.X>=0 && line.Y>=0 && line.X+line.Width<=size.Item1 && line.Y+line.Height<=size.Item2,"slot hint clipped");
                    }
                }
            }

            void Retry()
            {
                string first=Seat(host).Link.RunId;
                var before=pair.Select(Count).ToArray();
                Stable(QuayPhase.Results);
                Check(Hub.Frame.State==TrialState.Failed && pair.All(p=>p.game.Service.ActiveAdventures==0) &&
                    pair.Select(Count).SequenceEqual(before),"loss payout");
                KeyBoth(pair[host].keys.Profile.GetKey(InputActionId.Retry)); Stable(QuayPhase.Battle);
                Check(first!=Seat(host).Link.RunId && Hub.Starts==2 && Hub.Frame.Seats.All(s=>Hits(s)==0 && Cooldown(s)==0),"dirty retry");
                Admission();
            }

            void Input(int i)
            {
                var seat=Seat(i); var v=seat.View; var f=v.Battle; int n=Index(i);
                var m=f.Seats[n]; string skill=expected[i];
                int bits=ExpeditionIntent.Encode(RaidPilot.Next(f,n),v.Slots);
                if (skill!=null && f.Step==5 && f.LocalTick>=f.OpenTick && m.FormId==null && Hits(m)==0 &&
                    Math.Abs(m.X-f.TargetX)<=98 && Math.Abs(m.Y-f.TargetY)<=28 && m.Mp>=Common.Skill(skill).mp)
                {
                    // Use a mapped key edge through the real controls. Pilot supplies ordinary movement otherwise.
                    UnityKeyboardAdapter.X=Math.Sign(f.TargetX-m.X);
                    UnityKeyboardAdapter.Down=f.LocalTick%12<6 ? InputKey.RightControl : InputKey.None;
                    seat.Frame(1d/120,true,false);
                    UnityKeyboardAdapter.X=0; UnityKeyboardAdapter.Down=InputKey.None;
                    prior[i]=0;
                    return;
                }
                if ((skill==null || f.Step<5) && f.LocalTick%24==2) bits|=7<<21;
                seat.Link.Advance(1d/120,bits & ~(prior[i] & ExpeditionIntent.Taps));
                prior[i]=bits;
            }

            void Observe(RaidFrame before)
            {
                var f=Hub.Frame;
                for(int i=0; i<2; i++)
                {
                    int n=Index(i); var m=f.Seats[n]; var old=before.Seats[n];
                    var remote=Seat(guest).View.Battle.Seats[n];
                    if (remote.FormId!=null)
                    {
                        Check(remote.FormId==expected[i] && remote.FormProgress>=0 && remote.FormProgress<=1 &&
                            remote.FormSegment!=null && Cooldown(remote)>0,"snapshot action");
                        seen[i]=true;
                    }
                    if (m.FormId==null) continue;
                    Check(m.FormId==expected[i] && f.Step==5 && f.LocalTick>=f.OpenTick,"early or misplaced action");
                    if (old.FormId==null)
                    {
                        Check(starts[i]==0 && old.Mp-m.Mp==Common.Skill(m.FormId).mp,"cost or duplicate");
                        starts[i]=f.Elapsed;
                    }
                    if (Hits(m)==Hits(old)) continue;
                    ticks[i]=f.Elapsed-starts[i]+1;
                    Check(Hits(m)==1 && ticks[i]==(i==0?12:23) && m.CoreDamage-old.CoreDamage==(i==0?12:20),"timing or damage");
                }
            }

            void ResumeForm()
            {
                int n=Index(guest); var old=Hub.Frame.Seats[n]; string run=Seat(host).Link.RunId;
                Seat(guest).Link.Interrupt();
                Check(Seat(guest).View==null && Seat(guest).Link.WaitingRelease,"stale control");
                Wait(()=>Hub.Resumes==2 && Seat(guest).Link.Joined && View(guest).Arrived,"core reconnect");
                Stable(QuayPhase.Battle);
                var current=Seat(guest).View.Battle.Seats[n];
                Check(Hub.Starts==2 && Seat(guest).Link.RunId==run && saved[guest].SequenceEqual(Seat(guest).View.Slots) &&
                    Hits(current)==1 && current.Mp==old.Mp && current.CoreDamage==old.CoreDamage && Cooldown(current)>0 &&
                    Cooldown(current)<Cooldown(old) && pair.All(p=>p.game.Service.ActiveAdventures==1),"reconnect reset");
                Check(Hint(guest).Contains("秒"),"reconnect HUD cooldown");
            }

            void Battle(bool drop)
            {
                int mask=0; bool resumed=false;
                for(int t=0; t<7500 && Phase==QuayPhase.Battle; t++)
                {
                    var before=Hub.Frame;
                    mask|=1<<before.Step;
                    Input(guest); Input(host); Observe(before);
                    if (drop && !resumed && ticks[guest]!=0 && ticks[host]!=0)
                    { ResumeForm(); resumed=true; }
                }
                Check(mask==63 && Hub.Frame.State==TrialState.Cleared && resumed==drop,"outcome "+mask+" "+Hub.Frame.Failure);
                Stable(QuayPhase.Settlement);
                for(int i=0;i<2;i++)
                {
                    var m=Seat(guest).View.Battle.Seats[Index(i)];
                    Check((expected[i]!=null)==seen[i] && Hits(m)==(expected[i]==null?0:1) &&
                        saved[i].SequenceEqual(Seat(i).View.Slots),"confirmed contact");
                }
                Console.WriteLine($"PASS {folder}{team} host={host} seats={Index(0)}/{Index(1)} slots={chosen[0]}/{chosen[1]} hit={ticks[0]}/{ticks[1]} starts={Hub.Starts} resume={Hub.Resumes}");
            }

            static void Negative()
            {
                var catalog=new ProgressionCatalog(Common);
                var p=RaidProfiles.Create(catalog,"swordsman","A");
                using var gate=new RaidBuildLock(catalog,ExpeditionForms.Version,"entry");
                void Deny(GameProfile profile,string hint)
                {
                    Check(!gate.TryEnter(0,"first",ExpeditionForms.Version,profile,out _,out var why) && why.Contains(hint),"expected "+hint+" received "+why);
                }
                var build=new CombatBuildFactory(catalog).Create(p);
                var old=p.skillLoadout.Resolve(Campaign.Slots[0],build);
                Check(p.skillLoadout.Change(Campaign.Slots[0],old,SwordForms.Arc,build,out var row)==null,"arc setup");
                p.skillLoadout=row;
                p.level=29; Deny(p,"50"); p.level=14; Deny(p,"50"); p.level=50;
                p.unlockedSkills.Remove(SwordForms.Arc); Deny(p,"未学"); p.unlockedSkills.Add(SwordForms.Arc);
                var mage=RaidProfiles.Create(catalog,"summoner","B");
                mage.unlockedSkills.Add(SwordForms.Arc); Deny(mage,"职业");
                string version=ExpeditionForms.Version, wire=RaidBuildLock.Pack(p);
                Check(!gate.TryEnterWire(0,"first","0.9-J30",wire,out _,out var reason) && reason.Contains("版本"),"version");
                Check(gate.TryEnterWire(0,"first",version,wire,out var first,out var why),why);
                var clone=first.Skills; clone[0]=null;
                Check(first.Skills[0]==SwordForms.Arc && !gate.TryResume(1,"first","entry",first.Fingerprint,out _) &&
                      !gate.TryResume(0,"first","other",first.Fingerprint,out _) && !gate.TryResume(0,"first","entry","changed",out _) &&
                      gate.TryResume(0,"first","entry",first.Fingerprint,out _),"resume fence");
                var swap=RaidProfiles.Create(catalog,"swordsman","A");
                Check(!gate.TryEnter(0,"first",version,swap,out _,out why) && why.Contains("锁定"),"replacement");
                var a=Open("negative-a","swordsman","A"); var b=Open("negative-b","swordsman","B");
                var one=new ExpeditionOwner("alpha","default"); var two=new ExpeditionOwner("beta","default");
                foreach(string problem in new[]{"version","data","seat","partner","level"})
                {
                    var journal=new ExpeditionLedger(Path.Combine(Archive,"negative-ledger"));
                    using var h=new ExpeditionSeat(true,0,"room",version,Raw,Common,a.keys,a.game.Service,one,two,journal);
                    if (problem=="level") b.P.level=29;
                    using var g=new ExpeditionSeat(false,problem=="seat"?1:0,"room",problem=="version"?"0.9-J30":version,
                        problem=="data"?Raw.Append((byte)32).ToArray():Raw,Common,b.keys,b.game.Service,two,
                        problem=="partner"?new ExpeditionOwner("gamma","default"):one);
                    Check(h.Listen() && g.Join("127.0.0.1",h.Link.Port),"loopback");
                    for(int i=0; i<500 && !h.Link.Closed; i++)
                    {
                        g.Link.Advance(1d/120); h.Link.Advance(1d/120);
                        if (i%20==0) System.Threading.Thread.Sleep(1);
                    }
                    string hint=problem switch {"version"=>"版本","seat"=>"席位","level"=>"50",_=>"规则"};
                    Check(h.Link.Closed && h.Message.Contains(hint) && !g.Link.Joined && h.Authority.Starts==0 &&
                        a.game.Service.ActiveAdventures==0 && b.game.Service.ActiveAdventures==0,problem+": "+h.Message);
                    b.P.level=50;
                }
                a.canvas.Dispose(); b.canvas.Dispose();
                Console.WriteLine("PASS deny version, campaign, seat, roster, Lv14/29, wrong class, unlearned, changed build and stale resume");
            }

            static void Layouts()
            {
                var catalog=new ProgressionCatalog(Common);
                var p=RaidProfiles.Create(catalog,"swordsman","A");
                var build=new CombatBuildFactory(catalog).Create(p);
                var choices=p.unlockedSkills.Where(SkillLoadout.IsChoice).Prepend(null).ToArray();
                Check(choices.Length==7,"six choices");
                int count=0;
                foreach(var a in choices) foreach(var b in choices) foreach(var c in choices)
                {
                    var row=new[]{a,b,c};
                    var equipped=row.Where(id=>id!=null).ToList();
                    if (equipped.Distinct().Count()!=equipped.Count) continue;
                    p.skillLoadout=SkillLoadout.Empty;
                    for (int i=0;i<3;i++)
                    {
                        if (row[i]==null) continue;
                        string reason=p.skillLoadout.Change(Campaign.Slots[i],null,row[i],build,out var next);
                        Check(reason==null,reason); p.skillLoadout=next;
                    }
                    using var gate=new RaidBuildLock(catalog,ExpeditionForms.Version,"layouts");
                    Check(gate.TryEnter(1,"guest",ExpeditionForms.Version,p,out var seat,out var why) && seat.Skills.SequenceEqual(row),why);
                    var active=ExpeditionForms.Playable(seat.ClassId,seat.Skills);
                    for (int taps=0;taps<8;taps++)
                    {
                        var press=ExpeditionIntent.Decode(taps<<21,active).Combat;
                        var actual=new[]{press.EquippedSkillId,press.SecondSkillId,press.ThirdSkillId};
                        for (int i=0; i<3; i++) Check(actual[i]==((taps&(1<<i))!=0 && SwordForms.Includes(row[i])?row[i]:null),"aliased slot");
                    }
                    count++;
                }
                Check(count==229,"layout count");
                Console.WriteLine("PASS 229 sword layouts x 8 key masks, including empty and legacy slots");
            }

            internal static void Forms()
            {
                Time.unscaledDeltaTime=1f/120;
                Negative();
                Layouts();
                foreach(string team in new[]{"SS","SM","MM","old"})
                {
                    legacy=team=="old"; folder=legacy?"legacy-":"current-";
                    string[] names=null; int role=-1;
                    for(int host=0;host<2;host++)
                    {
                        var x=new Loopback(legacy?"SS":team,host);
                        x.Equip(host==0?0:2);
                        if (legacy && host==0) x.Practice();
                        string[] ids=x.Connect();
                        if (host==0) { names=ids; role=x.Index(0); }
                        else Check(names.SequenceEqual(ids) && role==x.Index(0),"swapped roster");
                        x.Travel(); x.Admission(); x.Retry(); x.Battle(team=="SS"); x.Finish(host==0);
                    }
                }
                Console.WriteLine($"PASS {checks} checks");
            }
        }
    }
}
