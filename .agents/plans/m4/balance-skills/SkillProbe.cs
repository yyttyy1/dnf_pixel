using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;

// Test assembly only. Feed CombatCommand directly, with no input mapping or profile.
public static class SkillProbe
{
    const string Keys = "XASDWPTB"; // W=whirlwind, P=parry, T=skyfall, B=edge storm
    static readonly string[] Names = { "basic_attack", "chase", "break", "guard", "whirlwind", "parry", "skyfall", "edge_storm" };
    static string Id(char key) => "swordsman_" + Names[Keys.IndexOf(key)];
    static CombatConfig cfg;
    static int cap;
    static Dictionary<string,List<object>> rows;
    static string variant;
    static void Require(bool valid, string why) { if (!valid) throw new Exception(why); }
    static int I(float n) => (int)Math.Round(n);
    static double R(double n) => Math.Round(n, 3);
    static string Slots(string policy) => new string(policy.Where(c => "WPTB".Contains(c)).Distinct().ToArray());
    static CombatCommand Press(char key, int direction = 0) =>
        new CombatCommand(horizontal: direction, basicAttack:key=='X', chase:key=='A', @break:key=='S', guard:key=='D',
            equippedSkillId:"WPTB".Contains(key) ? Id(key) : null);
    static float CD(BattleSimulation b, char key) => key switch {
        'X' => b.BasicCooldownMs, 'A' => b.ChaseCooldownMs, 'S' => b.BreakCooldownMs,
        'D' => b.GuardCooldownMs, _ => b.GetSkillCooldownMs(Id(key)) };
    static int Health(BattleSimulation b) => I(b.Enemies.Sum(e => e.Health));
    static List<CombatEvent> Step(BattleSimulation b, CombatCommand cmd = default)
    {
        b.Tick(cmd);
        var result = new List<CombatEvent>();
        while (b.TryDrainEvent(out var ev)) result.Add(ev);
        return result;
    }

    // Priority policy: issue one legal action at a time. A consumes a confirmed X at
    // the first legal tick. After a dash, walk back to the original attack line.
    static void Loop(string policy, string scene, int[] xs, int initial, int horizon=120)
    {
        bool defend=policy.Contains('D');
        var b=Arena(policy,xs,initial,defend);
        int hp=Health(b), spent=0, gained=0, excess=0, blocked=0, walked=0, low=0;
        int guardStart=0, min=initial, nextBasic=0;
        var counts=Keys.ToDictionary(k=>k,k=>0);
        var losses=Keys.ToDictionary(k=>k,k=>0);
        var chain=new List<string>();
        char current='-';
        for (int t=1; t<=horizon*120; ++t) {
            char selected='-';
            bool move=false;
            if (b.Action==CombatAction.BasicAttack && policy.Contains('A') && b.CanChase)
                selected='A';
            else if (b.Action==CombatAction.None && b.X>281) { move=true; ++walked; }
            else if (b.Action==CombatAction.None || b.Action==CombatAction.BasicAttack) {
                foreach (char k in policy) {
                    if (k=='A' || CD(b,k)>0 || (k=='P' && b.GetSkillAvailability(Id(k))!=SkillAvailability.Ready)) continue;
                    if (b.Mp<cfg.Skill(Id(k)).mp) { if(b.Action==CombatAction.None) ++low; continue; }
                    if (b.Action==CombatAction.None || (k=='X' && t>=nextBasic)) selected=k;
                    break;
                }
            }
            if (selected=='D') { guardStart=t; Stone(b); }
            var cmd=move ? new CombatCommand(horizontal:-1) : selected=='-' ? default : Press(selected,b.Facing<0 ? 1 : 0);
            int old=I(b.Mp), before=Health(b);
            foreach (var ev in Step(b,cmd)) {
                if (ev.Type==CombatEventType.ActionStarted) {
                    Require(selected!='-',"unexpected buffered start");
                    current=selected; ++counts[current];
                    if (current=='X') nextBasic=t+49; // measured first chain tick on whiff
                    if (t<=360) chain.Add($"{current}@{t}");
                    spent+=I(cfg.Skill(Id(current)).mp);
                }
                if (ev.Type==CombatEventType.Hit) {
                    losses[current]+=before-Health(b);
                    if (current=='X') { excess+=8-(I(b.Mp)-old); nextBasic+=8; }
                }
                if (ev.Type==CombatEventType.PerfectBlocked) {
                    Require(t==guardStart,"mistimed guard");
                    ++blocked; excess+=25-(I(b.Mp)-old);
                    Hold(b.Enemies[0]);
                }
                Require(ev.Type!=CombatEventType.PlayerHurt,"fixture took damage");
            }
            if (defend && current=='S') foreach (var e in b.Enemies.Where(e=>e.IsAlive)) Hold(e);
            gained+=Math.Max(0,I(b.Mp)-old);
            min=Math.Min(min,I(b.Mp));
            if (t!=360 && t!=3600 && t!=horizon*120) continue;
            int loss=hp-Health(b), seconds=t/120;
            Require(loss==losses.Values.Sum() && excess>=0 && initial+gained-spent==I(b.Mp),"ledger mismatch " + policy);
            rows["loops"].Add(new { variant, policy, scene, dx=string.Join("|",xs), seconds, initial,
                loss, dps=R((double)loss/seconds), spent, gained, excess, finalMp=I(b.Mp), min, low,
                blocked, walked, counts=string.Join("|",Keys.Select(k=>counts[k])),
                damage=string.Join("|",Keys.Select(k=>losses[k])), chain=string.Join("|",chain) });
        }
    }

    static void Sweep(char k)
    {
        // Signed integer distances: radius-22 stationary thrower, one target, same lane.
        int start=-150, prior=-1;
        for (int d=-150; d<=261; ++d) {
            int loss=-1;
            if (d<=260) {
                var b=Arena(k.ToString(),new[]{d},100,k=='P');
                if (k=='P') {
                    b.Enemies[0].X=b.X+80; Stone(b); Step(b,Press('D')); Hold(b.Enemies[0]);
                    while(b.Action!=CombatAction.None) Step(b);
                    b.Enemies[0].X=b.X+d;
                }
                if (k=='A') {
                    Step(b,Press('X'));
                    while(b.Action!=CombatAction.None && !b.CanChase) Step(b);
                    if (!b.CanChase) { loss=-2; } // prerequisite missed at this distance
                }
                if (loss!=-2) {
                    int before=Health(b);
                    Require(Step(b,Press(k)).Any(e=>e.Type==CombatEventType.ActionStarted),"sweep start");
                    while(b.Action!=CombatAction.None) Step(b);
                    loss=before-Health(b);
                }
            }
            if (d> -150 && loss!=prior) {
                rows["reach"].Add(new {variant,key=k,dxMin=start,dxMax=d-1,damage=prior});
                start=d;
            }
            prior=loss;
        }
    }

    static void Hold(CombatEnemy e)
    {
        e.CurrentAttack = e.Attacks[0];
        e.State = EnemyState.Warning;
        e.StateMs = 0;
        e.StateDurationMs = 1_000_000;
    }
    // Only fix the stone's initial state. The simulation resolves combat and blocking.
    static void Stone(BattleSimulation b, int index = 0)
    {
        var e = b.Enemies[index];
        e.CurrentAttack = cfg.EnemyAttack("thrower_stone");
        e.State = EnemyState.Attacking;
        e.TargetX = b.X; e.TargetY = b.Y;
        e.StateMs = 0; e.StateDurationMs = e.CurrentAttack.activeMs;
        e.AttackResolved = false;
    }
    static BattleSimulation Arena(string policy, int[] xs, int initialMp, bool ai = false, bool boss = false,
        int depth = 0, float cdScale = 1, int chaseRefund = 0)
    {
        var build = new CombatBuild(cfg.skills.Select(s => s.id).ToArray()) {
            maxMp=cap, cooldownScale=cdScale, chaseHitCooldownRefundMs=chaseRefund };
        var b = new BattleSimulation(cfg, ai, build, Slots(policy).Select(Id).ToArray());
        b.StartRoom(boss ? 2 : 1);
        // Set starting MP only; all changes from here on are real resource events.
        typeof(BattleSimulation).GetProperty("Mp").SetValue(b, (float)initialMp);
        for (int j = 0; j < b.Enemies.Length; ++j) {
            var e = b.Enemies[j];
            if (j >= xs.Length) { e.Health = 0; e.State = EnemyState.Dead; continue; }
            e.X = b.X + xs[j]; e.Y = b.Y + depth;
            e.Health = 100000;
            Hold(e);
        }
        return b;
    }

    static void Solo(char k, string scene, int[] xs, int depth=0, float cdScale=1, int refund=0)
    {
        bool boss = scene.StartsWith("boss");
        bool incoming = "DP".Contains(k) || scene.StartsWith("interrupt");
        var b = Arena(k=='D' ? "DP" : k.ToString(),xs,scene=="atCap" ? cap : 100,incoming,boss,0,cdScale,refund);
        if (scene=="bossArmor") b.Enemies[0].State=EnemyState.Recovering;
        int lead = 0;
        if (k=='A' || k=='P') {
            if (k=='P') Stone(b);
            do {
                var prep = Step(b, lead==0 ? Press(k=='P' ? 'D' : 'X') : default);
                ++lead;
                if (lead==1 && k=='P') {
                    Require(prep.Any(e=>e.Type==CombatEventType.PerfectBlocked),"missing D setup");
                    Hold(b.Enemies[0]);
                }
                Require(lead<100,"missing prerequisite");
            } while (k=='A' ? !b.CanChase : b.Action!=CombatAction.None);
        }
        foreach (var e in b.Enemies) e.Y = b.Y + depth;
        int hp = Health(b), mp = I(b.Mp), starts=0, blocked=0, perfect=0, failed=0, interrupts=0, taken=0;
        var hit = new List<int>();
        var damage = new List<int>();
        int n=0;
        do {
            ++n;
            bool stone = (k=='D' && ((n==1 && scene!="whiff" && scene!="late") || (n==25 && (scene=="late" || scene=="mixed"))))
                || (scene=="interruptEarly" && n==5) || (scene=="interruptAfterFirst" && n==42);
            if (stone) { Stone(b); if (scene=="double") Stone(b,1); }
            int prev = Health(b);
            foreach(var ev in Step(b,n==1 ? Press(k) : default)) {
                switch (ev.Type) {
                    case CombatEventType.ActionStarted: ++starts; break;
                    case CombatEventType.Hit: hit.Add(n); damage.Add(prev-Health(b)); break;
                    case CombatEventType.Blocked: ++blocked; break;
                    case CombatEventType.PerfectBlocked: ++perfect; break;
                    case CombatEventType.BreakFailed: ++failed; break;
                    case CombatEventType.Interrupted: ++interrupts; break;
                    case CombatEventType.PlayerHurt: taken+=I(ev.Damage); break;
                }
            }
            if (stone) foreach (var e in b.Enemies.Where(e=>e.IsAlive)) Hold(e);
            Require(n<180,"cast stuck");
        } while (b.Action!=CombatAction.None);
        Require(starts==1 && hp-Health(b)==damage.Sum(),"invalid cast " + k + scene);
        bool riposte = k=='D' && b.GetSkillAvailability(Id('P'))==SkillAvailability.Ready;
        int delta=I(b.Mp)-mp, loss=hp-Health(b);
        double remaining=CD(b,k);
        int ready=n;
        if (k=='X') { // Repeated X can cancel recovery before the full action ends.
            var repeat=Arena("X", xs,100,depth:depth,cdScale:cdScale);
            ready=0;
            do {
                ++ready;
                var evs=Step(repeat,Press('X'));
                if (ready>1 && evs.Any(e=>e.Type==CombatEventType.ActionStarted)) { --ready; break; }
            } while (ready<150);
        } else {
            while (CD(b,k)>0) { Step(b); ++ready; Require(ready<2000,"CD stuck"); }
        }
        rows["casts"].Add(new { variant, key=k, scene, dx=string.Join("|",xs), depth, lead,
            hitTicks=string.Join("|",hit), damageByEvent=string.Join("|",damage), loss, mpBefore=mp, delta,
            lockTicks=n, cooldownLeftMs=R(remaining), nextTicks=ready, cdScale, refund,
            blocked,perfect,failed,interrupts,taken, riposte });
    }

    public static Dictionary<string,List<object>> Run(CombatConfig config)
    {
        cfg=config;
        Require(cfg.skills.Length==8 && cfg.enemies.Length==12 && cfg.chapterRooms.Length==16,"unexpected candidate");
        cap=I(cfg.progression.Single(l=>l.level==80).baseMp);
        Require(BattleSimulation.TickMs==1000f/120f && cfg.Enemy("stone_thrower").radius==22,"unexpected clock/radius");
        var parry=cfg.Skill(Id('P')).segments.SelectMany(s=>s.events).Single();
        Require(parry.damage==16 && cfg.Skill(Id('S')).mp==25,"unexpected skill parameters");
        var scenes=new Dictionary<string,int[]> {
            {"single",new[]{80}}, {"stack",new[]{80,96}}, {"pincer",new[]{80,-80}},
            {"line",new[]{80,175}}, {"close",new[]{20}} };
        var one=scenes["single"];
        rows=new Dictionary<string,List<object>> { {"casts",new List<object>()},
            {"loops",new List<object>()},{"reach",new List<object>()} };
        foreach(var candidate in new[]{false,true}) {
            variant=candidate ? "P20" : "base";
            if(candidate) parry.damage=20; // one in-memory scalar; no CSV or exported file is modified
            foreach (char k in candidate ? "P" : Keys) {
                Solo(k,"single",one);
                Solo(k,"whiff",one,33);
                Solo(k,"cdr25",one,cdScale:.75f);
                if (k=='D') continue;
                foreach(var pair in scenes.Where(p=>p.Key!="single")) Solo(k,pair.Key,pair.Value);
                if ("WPTB".Contains(k)) Solo(k,"interruptEarly",one);
                Sweep(k);
            }
            if(!candidate) {
                Solo('A',"refund800",one,refund:800);
                Solo('S',"bossArmor",one); Solo('S',"bossWarning",one);
                Solo('B',"interruptAfterFirst",one);
                foreach (var label in new[]{"atCap","late","mixed"}) Solo('D',label,one);
                Solo('D',"double",scenes["stack"]); Solo('D',"rear",new[]{-80});
                Solo('X',"atCap",one);
            }
            foreach (var pair in scenes) {
                foreach (var policy in new[]{"X","AX","SX","WX","TX","BX","DX","DPX","DSX",
                    "BTWSX","WTBSX","BTWSAX","DPBTSX","DPWBSX","DPWTSX"}) {
                    if(candidate && !policy.Contains('P')) continue;
                    Loop(policy,pair.Key,pair.Value,cap);
                }
            }
            foreach(var policy in new[]{"BTWSX","DPBTSX","DPWBSX","DPWTSX"}) {
                if(candidate && !policy.Contains('P')) continue;
                Loop(policy,"lowStart",one,0);
            }
        }
        parry.damage=16;
        return rows;
    }
}
