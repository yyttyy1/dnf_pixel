using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Progression;

namespace DnfPixel.Combat
{
    // Private fixture hooks. Never installed by wire.py.
    public sealed partial class BattleSimulation
    {
        internal void FixtureMana(float n) => Mp = n;
        internal bool ChaseOpen => chaseWindowMs > 0 && chase.CooldownMs <= 0 &&
            !chase.IsFrozen && (action == CombatAction.BasicAttack || action == CombatAction.None);
        internal bool HasFeatherTarget => FeatherTarget() != null;
    }

    static class Probe
    {
        static CombatConfig cfg;
        static StreamWriter results, trace;
        const string Spin="swordsman_whirlwind", Sky="swordsman_skyfall", Storm="swordsman_edge_storm";
        const string Drive="summoner_drive", Recall="summoner_recall", Feather="summoner_feather";
        static readonly string[] Sword = {Spin,Sky,Storm}, Pact = {Drive,Recall,Feather};
        static void Check(bool ok, string why) { if (!ok) throw new Exception(why); }
        static int Price(string key, int n) {
#if BASELINE
            return n;
#else
            return ManaRules.SkillCost(key,n);
#endif
        }
        static int Direct(int i, bool first, bool renew) {
            int n = renew ? new[] {32,28,22}[i] : i==0 ? (first?32:20) : i==1 ? 25 : first ? 22 : 0;
#if BASELINE
            return n;
#else
            return ManaRules.PetCost(i,first,renew,n);
#endif
        }
        static BattleSimulation Create(bool caster, string room, int pool, string gear)
        {
            string[] slots = caster ? Pact : Sword;
            var build = new CombatBuild(caster ? slots.Append("summoner_basic").ToArray() : slots) {maxMp=pool,maxHp=960};
            if (gear=="resource") {
                ModifierDefinition Effect(string item) => cfg.modifiers.Single(x => x.id == cfg.items.Single(a=>a.id==item).effectIds.Single());
                build.basicHitMpBonus=Effect("watchman_blade").value;
                build.basicHitHighHpBonus=Effect("echo_charm").value;
                build.highHpThresholdPercent=70;
            }
            var b=new BattleSimulation(cfg, room=="rift", build, slots);
            b.StartEncounter(room=="rift"?"C3-01":"C1-01");
            if (caster) SummonGear.Attach(b);
            // Keep all windows comparable. Change only target durability on the live siphon.
            b.Enemies[0].Health=50000;
            if (room!="rift") b.Enemies[0].X=b.X+48;
            return b;
        }
        static int Cost(BattleSimulation b, string key)
        {
            if (key=="A" || key=="S" || key=="D") {
                int i=key=="A"?0:key=="S"?1:2;
                return b.Summon==null ? (i==0?Price("swordsman_chase",20):i==1?Price("swordsman_break",25):0) : Direct(i,!b.Summon.IsActive(i),false);
            }
            if (key.StartsWith("renew")) return Direct(key[5]-'0',false,true);
            if (key.StartsWith("swordsman_")) return Price(key,(int)cfg.Skill(key).mp);
            int idx=SummonPact.ChoiceSlot(key);
            return idx<0 ? 0 : SummonPact.ChoiceCost(idx);
        }
        // Check non-MP preconditions first. Buffer-delayed acceptances are reconciled below.
        static bool Eligible(BattleSimulation b, string key)
        {
            if (b.HurtMs>0 || b.IsJumping || !b.RoomActive) return false;
            var s=b.Summon;
            if (key=="A") return s==null ? b.ChaseOpen : !s.IsActive(0) || s.FoxCooldown<=1;
            if (key=="S") return s==null ? b.Action==CombatAction.None && b.BreakCooldownMs<=0 : s.OwlCooldown<=1;
            if (key=="D") return s!=null && (!s.IsActive(2) || s.StoneCooldown<=1);
            if (key.StartsWith("renew")) return s.IsActive(key[5]-'0') && s.Life(key[5]-'0')<=SummonPact.Renewal;
            if (key==Feather && !b.HasFeatherTarget) return false;
            return b.GetSkillAvailability(key)==SkillAvailability.LowMp;
        }
        static CombatCommand Input(string key,int x,int y,SummonHold hold=SummonHold.None) =>
            new CombatCommand(x,y,basicAttack:key=="X",chase:key=="A",@break:key=="S",guard:key=="D",
                equippedSkillId:key.StartsWith("s")?key:null,held:hold,traverse:key=="blink");
        sealed class Totals
        {
            public int edges,starts,low,breaks,first=-1,bad,blank,activeWait,waitMax,drainHits,interrupts,renewals,hitX;
            public float spent,drained,min,restored;
            public string firstKey="-";
            public void Write(string id, int tick, BattleSimulation b) => results.WriteLine(
                $"{id},{tick/120},{edges},{starts},{low},{breaks},{first},{firstKey},{bad},{blank},{waitMax},{spent},{restored},{drainHits},{drained},{interrupts},{hitX},{renewals},{min},{b.Mp},{50000-b.Enemies[0].Health},{960-b.Hp}");
        }
        // All scripts use ticks, not render frames. No decision inspects remaining MP.
        static string Script(bool caster, string style, int t)
        {
            if (caster) {
                if (t==0) return "A";
                if (t==60) return "S";
                if (t==120) return "D";
                if (style=="burst") {
                    if (t%30!=0) return "";
                    if (t%960==900) return "X";
                    return (t/30%8) switch {0=>Drive,1=>Feather,2=>Recall,3=>"A",4=>"S",5=>"D",6=>Drive,_=>Feather};
                }
                if (t%60!=0) return "";
                return (t/60%24) switch {3=>Recall,4=>"A",6=>Drive,8=>Feather,10=>"D",12=>"A",14=>Recall,16=>"S",18=>Drive,_=>"X"};
            }
            if (style=="burst") {
                if (t%120==54 && t/120%5==4) return "A";
                if (t%120!=0) return "";
                return (t/120%5) switch {0=>Storm,1=>Sky,2=>Spin,3=>"S",_=>"X"};
            }
            if (t%120==54 && (t/120%15==0 || t/120%15==6 || t/120%15==11)) return "A";
            if (t%120!=0) return "";
            return (t/120%15) switch {1=>Spin,3=>Sky,5=>"S",9=>Storm,_=>"X"};
        }

        static void Replay(bool caster,string room,string style,string gear,int pool,int run=0)
        {
            string id=$"{run},{(caster?"summon":"sword")},{pool},{gear},{room},{style}";
            var b=Create(caster,room,pool,gear);
            var e=b.Enemies[0];
            var m=new Totals {min=pool};
            int pending=-1,lastStart=-999,pendingUntil=0,lastIntercept=-999,renew=-1,left=0;
            string refused="";
            bool connected=false, waiting=false;
            int queuedBlank=0;
            b.SummonSignal += signal=> {
                if (signal.Kind.StartsWith("summon.command.")) m.spent+=signal.Amount;
                if (signal.Outcome=="renew") ++m.renewals;
            };
            void Resolve(int prior)
            {
                ++m.low;
                if (connected) ++m.breaks;
                if (m.first<0) {m.first=pending; m.firstKey=refused;}
                waiting=true;
                m.blank+=prior; m.activeWait+=prior;
                m.waitMax=Math.Max(m.waitMax,m.activeWait);
                if (run==0) trace.WriteLine($"{id},{pending},{refused},low,{b.Mp}");
                pending=-1;
            }
            int offset=run==0?0:run*7%53;
            for (int t=0;t<7200;t++) {
                Check(b.RoomActive,"fixture exhausted "+id);
                int phase=t-offset;
                string edge=phase<0?"":Script(caster,style,phase);
                int dx=Math.Sign(e.X-b.X),dy=0;
                int move=Math.Abs(e.X-b.X)>53 || (e.X-b.X)*b.Facing < 0 ? dx : 0;
                bool warn=e.IsWarning && e.IsInterruptible;
                if (room=="rift" && style=="read") {
                    // Read the cast after 0.25–0.49 s. The 224-high ellipse spans the entire lane;
                    // leave it horizontally (>160) when S is unavailable or fails to land.
                    if (edge=="S") edge=caster?"X":"";
                    bool can=caster?b.Summon.OwlCooldown<=1 : b.BreakCooldownMs<=0;
                    if (warn && e.StateMs>=250+run*8) {
                        bool attempted=t-lastIntercept<165;
                        if (can && !attempted && b.HurtMs<=0 && b.Action==CombatAction.None &&
                            (caster || Math.Abs(e.X-b.X)<76)) {
                            edge="S"; lastIntercept=t; move=dx;
                        } else if (attempted && t-lastIntercept<44 && !caster && b.Action==CombatAction.Break) edge="";
                        else if (!can || attempted || e.StateMs>=650) {
                            move=Math.Abs(e.X-b.X)<173 ? -dx : 0;
                            edge="";
                        } else edge="";
                    } else if (!caster && Math.Abs(e.X-b.X)>80) edge="";
                }
                string attempt=edge;
                SummonHold held=SummonHold.None;
                if (caster && phase>=0) {
                    int when=phase%1440;
                    if (when>=1200 && when<=1320 && when%60==0) {
                        renew=(when-1200)/60;
                        left=36;
                    }
                    if (left>0) {
                        string key="ASD"[renew].ToString();
                        edge=left==36?key:"";
                        held=(SummonHold)(2<<renew);
                        bool armed=b.Summon.HoldTicks(held)>0;
                        attempt=left==1 && armed ? "renew"+renew : left==36 &&
                            (!b.Summon.IsActive(renew) || b.Summon.Life(renew)>SummonPact.Renewal+1) ? key : "";
                        left--;
                    }
                }
                if (edge!="") {
                    ++m.edges;
                    if (pending>=0) Resolve(queuedBlank);
                    waiting=false; m.activeWait=0;
                }
                float prev=b.Mp, drainedBefore=m.drained, spentBefore=m.spent;
                bool broke=attempt!="" && Cost(b,attempt)>prev && Eligible(b,attempt);
                b.Tick(Input(edge,move,dy,held));
                bool start=false;
                while (b.TryDrainEvent(out var ev)) {
                    if (ev.Type==CombatEventType.ActionStarted) {
                        ++m.starts; start=true;
                        if (!caster) m.spent+=Cost(b, ev.Detail=="Chase"?"A":ev.Detail=="Break"?"S":ev.Detail);
                    }
                    if (ev.Type==CombatEventType.MpDrained) {++m.drainHits;m.drained+=ev.Damage;}
                    if (ev.Type==CombatEventType.Interrupted && ev.Detail=="rift_ebb") ++m.interrupts;
                    if (ev.Type==CombatEventType.Hit && (ev.Detail=="BasicAttack"||ev.Detail=="summon.hit.basic")) ++m.hitX;
                }
                if (start) {lastStart=t; pending=-1; waiting=false; m.activeWait=0;}
                else if (broke) {
                    connected=t-lastStart<=120; pending=t; refused=attempt; queuedBlank=0;
                    pendingUntil=t+(caster?0:22);
                } else if (edge!="" && held==SummonHold.None) ++m.bad;
                if (pending>=0 && t>=pendingUntil) Resolve(queuedBlank);
                if (!start && b.Action==CombatAction.None && b.HurtMs<=0 && !b.Walking &&
                    (b.Summon==null || b.Summon.Cast==0 && b.Summon.Feather==0) && held==SummonHold.None) {
                    if (pending>=0) ++queuedBlank;
                    if (waiting) {++m.blank; ++m.activeWait; m.waitMax=Math.Max(m.waitMax,m.activeWait);}
                }
                m.min=Math.Min(m.min,b.Mp);
                m.restored+=b.Mp-prev + m.spent-spentBefore + m.drained-drainedBefore;
                Check(b.Mp>=0 && b.Mp<=pool && m.restored>=-.01f,"ledger "+id);
                if (t==1199 || t==7199) m.Write(id,t+1,b);
            }
        }

        static void Contracts(string policy)
        {
            bool light=policy=="light", free=policy=="cd";
            var b=Create(true,"target",100,"plain");
            var receipts=new List<SummonEvent>();
            b.SummonSignal+=receipts.Add;
            b.Tick(Input("D",0,0));
            b.FixtureMana(0);
            b.Tick(Input(Recall,0,0));
            Check((b.Summon.Recall>0)==(light||free),"zero recall");
            b.Tick(Input("D",0,0));
            Check(50000-b.Enemies[0].Health==(free?19.5f:13f),"no free boost");
            b.Tick(Input("blink",0,0));
            Check(b.Summon.Blink>0,"zero blink");
            b.RetryRoom();
            Check(b.Mp==100 && b.Summon.Active==0 && b.Summon.Recall==0,"retry");
            b.Enemies[0].X=b.X+48;
            b.Enemies[0].Health=50000;
            b.Tick(Input("D",0,0));
            b.Tick(Input(Recall,0,0));
            b.FixtureMana(4);
            b.Tick(Input("D",0,0));
            Check(b.Mp==(light?0:4) && receipts[^2].Kind=="summon.command.stone" && receipts[^2].Amount==(light?4:0)
                && receipts[^2].CommandSequence==receipts[^1].CommandSequence && b.Summon.Recall==0,"single paid hit");
            Check(50000-b.Enemies[0].Health==19.5f,"boost");
            b.RetryRoom();
            b.Tick(Input("D",0,0));
            b.Tick(Input(Recall,0,0));
            b.FixtureMana(4);
            b.Tick(Input("D",0,0));
            Check(b.Mp==4 && receipts[^1].Amount==0 && b.Summon.Recall>0,"miss");
            b.RetryRoom();
            b.Tick(Input("A",0,0));
            b.FixtureMana(0);
            for(int i=1;i<=1200;i++) b.Tick(default);
            Check(b.Mp==(light?20:0),"passive, upkeep");
            b.FixtureMana(0);
            for(int i=0;i<36;++i) b.Tick(Input(i==0?"A":"",0,0,SummonHold.Fox));
            Check((b.Summon.Life(0)==SummonPact.Duration)==(light||free),"zero renewal");
            var sw=Create(false,"target",100,"plain");
            sw.FixtureMana(0);
            sw.Tick(Input("blink",0,0));
            Check(sw.Traversing==(light||free),"crossing");
            sw.StartRoom(2);
            sw.Enemies[0].X=sw.X+48;
            sw.FixtureMana(45);
            sw.Tick(Input("S",0,0));
            Check(sw.Mp==45-Price("swordsman_break",25),"break cost");
            for(int i=0;i<112;i++) sw.Tick(default);
            Check(sw.Mp==45 && sw.BreakCooldownMs==0,"armor refund limited to actual price");
            var trial=new M4.SoloTrial.TrialPlayer(cfg,new CombatBuild(),new HashSet<string>{"swordsman_break"},280,500);
            trial.Tick(Input("S",0,0),(hit,n)=>true);
            Check(trial.Mp==100-Price("swordsman_break",25),"trial break cost");
            trial.Drain();
            for(int i=1;i<120;++i) trial.Tick(default,(hit,n)=>true);
            Check(trial.Mp==(light?2:0),"trial recovery");
        }
        public static void Main(string[] args)
        {
            CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
            string policy=args[0];
            cfg=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Project/Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true});
            Contracts(policy);
            using (results=new StreamWriter(policy+"-results.csv"))
            using (trace=new StreamWriter(policy+"-trace.csv")) {
                string key="run,job,pool,gear,room,style,";
                results.WriteLine(key+"seconds,edges,starts,denied,breakpoints,firstTick,firstKey,otherNotStarted,waitTicks,maxWaitTicks,spent,restored,drainHits,drained,interrupts,basicsHit,renewals,minMp,endMp,damage,hpLost");
                trace.WriteLine(key+"tick,key,status,observedMp");
                foreach (bool caster in new[]{false,true}) foreach (int pool in new[]{100,431})
                foreach (string gear in new[]{"plain","resource"}) foreach (string room in new[]{"target","rift"})
                foreach (string style in new[]{"normal","burst","read"}) {
                    if (room=="target" && style=="read") continue;
                    Replay(caster,room,style,gear,pool);
                }
                foreach(bool caster in new[]{false,true}) for (int run=1;run<=30;++run) {
                    Replay(caster,"rift","read","plain",100,run);
                    Replay(caster,"target","normal","plain",100,run);
                }
            }
            Console.WriteLine(policy+": contracts + 40 matrix + 120 minute samples");
        }
    }
}
