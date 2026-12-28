using DnfPixel.Combat;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // The middle two rows belong to hostile casts and their counters. Keep the
        // corners free for player actions, even with three simultaneous attackers.
        readonly struct NoticeSkin
        {
            internal readonly int Theme;
            internal readonly Color Ink, Paper, Light, Safe, Heat;
            internal NoticeSkin(int theme, Color ink, Color paper, Color light, Color safe, Color heat)
            { Theme=theme; Ink=ink; Paper=paper; Light=light; Safe=safe; Heat=heat; }
        }

        static readonly NoticeSkin[] NoticeSkins = {
            new NoticeSkin(0, new Color32(16,13,28,231), new Color32(255,247,214,255),
                new Color32(255,216,126,255), new Color32(99,223,255,255), new Color32(255,121,81,255)),
            new NoticeSkin(1, new Color32(23,46,46,236), new Color32(255,244,204,255),
                new Color32(255,206,105,255), new Color32(180,223,91,255), new Color32(255,163,130,255)),
            new NoticeSkin(2, new Color32(8,12,30,235), new Color32(241,252,255,255),
                new Color32(255,200,84,255), new Color32(76,245,252,255), new Color32(255,149,163,255))
        };

        void NoticePlate(NoticeSkin s, int x, int y, int w, int h, string text, int size, Color accent, float bar=-1)
        {
            int cut = s.Theme == 2 ? 10 : s.Theme == 1 ? 6 : 4;
            FRect(x,y+cut,w,h-2*cut,s.Ink);
            FRect(x+cut,y,w-cut-(s.Theme==2 ? 0 : cut),cut,s.Ink);
            FRect(x+(s.Theme==2 ? 0 : cut),y+h-cut,w-cut-(s.Theme==2 ? 0 : cut),cut,s.Ink);
            if (s.Theme == 0)
            {
                FRect(x,y+6,2,h-12,accent); FRect(x+w-2,y+6,2,h-12,accent);
                FRect(x+4,y+h/2-2,4,4,accent); FRect(x+w-8,y+h/2-2,4,4,accent);
            }
            else if (s.Theme == 1)
            {
                FRect(x+6,y+6,4,6,accent); FRect(x+10,y+4,4,4,accent);
                FRect(x+w-10,y+h-12,4,6,accent); FRect(x+w-14,y+h-8,4,4,accent);
            }
            else
            {
                FRect(x+4,y+4,6,6,s.Ink); FRect(x+w-10,y+h-10,6,6,s.Ink);
                FRect(x+10,y,22,2,accent); FRect(x+w-32,y+h-2,22,2,accent);
            }
            if (bar >= 0)
            {
                int n = Mathf.RoundToInt((w-32)*Mathf.Clamp01(bar));
                if (n>0) FRect(x+16,y+h-4,n,3,accent);
            }
            FText(x+14,y,w-28,h-2,text,size,accent,TextAnchor.MiddleCenter,size>=20);
        }

        static string NoticeTime(float ms) => $"{Mathf.CeilToInt(Mathf.Max(0,ms)/100f)*.1f:0.0} 秒";

        void NoticeHint(NoticeSkin s, string text, bool good=false, float leftMs=0, float bar=-1)
        {
            if (leftMs>0) text += "    " + NoticeTime(leftMs);
            int w = Mathf.Clamp(text.Length*20+48,280,772);
            NoticePlate(s,640-w/2,162,w,42,text,20,good ? s.Safe : s.Paper,bar);
        }

        void FightNotices(int theme)
        {
            var b = game.Battle;
            if (b==null) return;
            var s = NoticeSkins[theme];
            if (b.RoomActive)
            {
                NoticeThreats(b,s);
                if (b.EncounterId=="C1-04") NoticeBell(b,s);
                else if (b.EncounterId.StartsWith("C2-",System.StringComparison.Ordinal)) NoticeMine(b,s);
                else if (b.EncounterId.StartsWith("C3-",System.StringComparison.Ordinal)) NoticeTide(b,s);
                else if (b.EncounterId.StartsWith("C4-",System.StringComparison.Ordinal)) NoticeCourt(b,s);

                // Jump height, wind lifetime, current cut and link time already live
                // on the slots. Only call out the change of direction during the cut.
                if (b.Traversing && b.Crossing<3 && b.CrossingTick>=7)
                    NoticePlate(s,1044,120,222,34,$"转向 + {Key(Traverse)}  续斩",16,s.Light);
            }
            NoticeReport(b,s);
        }

        void NoticeReport(BattleSimulation b, NoticeSkin s)
        {
            var r=battleReport;
            r.Bind(b);
            if (r.Combo>=2)
                NoticePlate(s,14,162,156,42,$"{r.Combo} 连击",23,s.Light,1-(b.ElapsedMs-r.LastHitMs)/BattleReport.WindowMs);
            if (r.Notice!=null)
                NoticePlate(s,1110,162,156,42,r.Notice,21,r.NoticeGood ? s.Safe : s.Heat);
            if (r.Count==0) return;

            // Keep the original report's merged amounts and lifetime. Reserve the
            // columns occupied by high heads before placing the newest hit first.
            if (noticeDamage==null)
            {
                noticeDamage=Style(25,Color.white);
                noticeDamage.wordWrap=false;
                noticeDamage.alignment=TextAnchor.MiddleCenter;
                noticeDamage.fontStyle=FontStyle.Bold;
            }
            int taken=0;
            for (int k=0;k<12;k++)
            {
                int x=90+100*k;
                if (BellScreenY(b.Y-b.JumpHeight)<430 && Mathf.Abs(x-BellScreenX(b.X))<108) taken|=1<<k;
                foreach (var e in b.Enemies)
                    if (e.IsAlive && e.Definition.kind=="boss" && BellScreenY(e.Y)<544 && Mathf.Abs(x-BellScreenX(e.X))<178)
                        taken|=1<<k;
            }
            for (int i=r.Count-1;i>=0;i--)
            {
                var pop=r.Numbers[i];
                int col=-1, best=int.MaxValue, goal=BellScreenX(pop.WorldX);
                for (int k=0;k<12;k++)
                {
                    int cost=Mathf.Abs(90+100*k-goal);
                    if ((taken & (1<<k))==0 && cost<best) { col=k; best=cost; }
                }
                if (col<0) break;
                taken|=1<<col;
                float left=Mathf.Clamp01(1-pop.Age/BattleReport.FloatLife);
                ReportInk(new Rect(42+100*col,220+Mathf.Round(28*left*left),96,38),pop.Label,
                    noticeDamage,pop.Actor<0 ? s.Heat : s.Light,Mathf.Clamp01(left*3));
            }
        }
        GUIStyle noticeDamage;

        void NoticeThreats(BattleSimulation b, NoticeSkin s)
        {
            int live=0, slot=0;
            bool canRing=false, hasCast=false;
            foreach (var e in b.Enemies) if (e.IsAlive) live++;
            if (live==0) return;
            int lane=Mathf.Min(340,780/live);
            foreach (var e in b.Enemies)
            {
                if (!e.IsAlive) continue;
                int x=640-lane*live/2+slot++*lane;
                bool cast=(e.IsWarning || e.IsAttacking) && e.CurrentAttack!=null;
                canRing |= cast && e.Definition.kind=="boss";
                bool echo=b.CourtEchoPending && e==b.CourtKeeper && !e.IsWarning;
                if (!cast && !echo) continue;
                hasCast=true;
                string name=echo ? "逆时回刻" : b.BellStep==GateBellStep.Quake && e.CurrentAttack.id=="gate_slam" ?
                    "断阶震" : e.CurrentAttack.name;
                float ms=echo ? b.CourtEchoMs : e.StateDurationMs-e.StateMs;
                string who=live>1 ? e.Definition.name+" · " : "";
                string timing=echo || e.IsWarning ? NoticeTime(ms) : "出招";
                NoticePlate(s,x+4,120,lane-8,34,$"{who}{name}   {timing}",17,ms<=300 || e.IsAttacking ? s.Heat : s.Light,
                    echo ? -1 : e.IsWarning ? e.WarningProgress : 1);
            }
            if (!hasCast && prefs!=null && (infoUntil>Now || prefs.Mix.SfxGain==0))
                NoticePlate(s,452,120,376,34,infoUntil>Now ? prefs.Message : "音效静音 · 留意地面锁线",16,s.Paper);
            if (game.ClockFight)
            {
                string bell=!game.First.BellAvailable ? "铜钟已响" : canRing ? $"{Key(Interact)} 敲钟打断 · 限一次" : $"{Key(Interact)} 敲钟 · 预警或出招时";
                NoticePlate(s,14,120,222,34,bell,16,canRing && game.First.BellAvailable ? s.Safe : s.Paper);
            }
        }

        void NoticeBell(BattleSimulation b, NoticeSkin s)
        {
            var boss=b.Enemies[0];
            if (!boss.IsAlive) return;
            switch (b.BellStep)
            {
                case GateBellStep.Lure:
                    bool aligned=Mathf.Abs(b.Y-b.BellY)<=BattleSimulation.BellLaneHalf;
                    BellTarget(b,aligned ? Jade : Gold,true);
                    NoticeHint(s,aligned ? "站稳引钟 · 红线锁定后上下闪开" :
                        (b.Y>b.BellY ? "上移" : "下移")+"到金线，引守门人撞铃",aligned,b.BellTimerMs);
                    return;
                case GateBellStep.Locked:
                    if (!boss.IsWarning && !boss.IsAttacking) return;
                    BellTarget(b,b.BellAligned ? Jade : Gold,false);
                    NoticeHint(s,b.BellAligned ? "已对准悬铃 · 上下闪开，等它撞铃" : "上下闪开冲锋 · 小心落锤追震");
                    return;
                case GateBellStep.Quake:
                    if (!boss.IsWarning && !boss.IsAttacking) return;
                    BellFault(b,boss);
                    NoticeHint(s,boss.IsAttacking ? "避开锤圈与裂缝" : b.BellTimerMs<380 ?
                        $"现在按 {Key(Jump)} 跳过地震！" : "横移离开裂缝和锤圈，或等落锤起跳");
                    return;
                case GateBellStep.Exposed:
                    if (boss.State==EnemyState.Staggered)
                        NoticeHint(s,$"撞铃震倒 · 贴身{Tactics.Strike}接 {Tactics.Follow}",true,b.BellTimerMs,1-boss.StateProgress);
                    return;
            }
            if (boss.IsWarning)
                NoticeHint(s,boss.CurrentAttack.wallStun ? "引到边墙，再上下闪开" : boss.IsInterruptible ?
                    "上下躲开冲锋，或贴身用 "+Tactics.Stop : "离开锤圈，或迎面用 "+Tactics.Block);
            else if (b.BellPreview && !boss.IsAttacking)
            {
                BellTarget(b,Gold,true);
                NoticeHint(s,"半血时站上金线，引守门人撞铃");
            }
        }

        void NoticeTide(BattleSimulation battle, NoticeSkin s)
        {
            string shore = battle.RiftBranch == "C3-A" ? "上方" : "下方";
            if (battle.EncounterId != "C3-04")
            {
                NoticeShoals(battle, shore, s);
                return;
            }
            var boss = battle.Enemies[0];
            if (!boss.IsAlive) return;

            string hint = null;
            bool good = false;
            float progress = 0;
            if (boss.State == EnemyState.Staggered)
            {
                good = true;
                progress = 1 - boss.StateProgress;
                string reward = battle.RiftRestored > 0 ? $"回蓝 {battle.RiftRestored:0}" : "蓝量已满";
                hint = battle.RiftRebounded ? $"逆潮反噬 · {reward} · 趁开闸追击！" :
                    boss.Phase == 2 && boss.StateDurationMs == 900 ? "闸冠碎裂 · 下一击锁定落点，闪开后引潮印压住司闸" : "闸心外露 · 追击！";
            }
            else if (boss.IsWarning && boss.CurrentAttack.id == "rift_flash")
            {
                hint = boss.Phase == 2 ? "飞扑已锁点 · 干岸也会中招，纵移离开落点" : "青闪不可破 · 上下错开，准备绕背";
            }
            else if (boss.IsWarning && boss.CurrentAttack.id == "rift_reflux")
            {
                progress = battle.RiftSealed ? (boss.StateDurationMs - boss.StateMs) / (boss.StateDurationMs - battle.RiftSealAt)
                    : 1 - boss.StateMs / battle.RiftSealAt;
                good = battle.RiftLinked;
                if (!battle.RiftSealed)
                {
                    hint = battle.RiftStamp ? (good ? "已罩住司闸 · 等印变红再出圈" : "引潮印贴近司闸 · 锁定后出圈可反噬") :
                        (good ? "闸线接通 · 站稳至锁定" : "绕到司闸背后金框内 · 锁定时引潮反噬");
                    if (!good && ReadyToInterrupt(battle))
                        hint += "　/　" + Tactics.Stop;
                }
                else if (battle.RiftStamp)
                {
                    good = battle.RiftCounterReady;
                    string exit = battle.RiftExitDepth < 0 ? "向上出圈" : "向下出圈";
                    if (battle.RiftEscaped) hint = good ? "司闸已入印 · 留在圈外等反噬" : "未罩住司闸 · 留在圈外避潮";
                    else if (battle.OnDryBank(battle.Y)) hint = battle.RiftLinked ?
                        "干岸免汲能 · 仍在印内，" + exit + "才反噬" : "未罩住司闸 · 留在干岸避潮";
                    else hint = (battle.RiftLinked ? "已锁住司闸" : "未罩住司闸") + " · " + exit + "！";
                }
                else hint = good ? "回流已逆转 · 靠近司闸追击！" : battle.OnDryBank(battle.Y) ? "已到干岸 · 等待潮退" :
                    "全场回流 · 快去" + (battle.RiftBranch == "C3-A" ? "上方" : "下方") + "绿岸！";
            }
            else if (boss.State == EnemyState.Approaching && boss.AttackSequence == 0)
                hint = boss.Phase == 1 ? shore + "绿带只挡汲能 · 先躲青闪，再绕到司闸背后" : "飞扑将至 · 亮圈后离开落点";
            else if (boss.State == EnemyState.Recovering && boss.AttackSequence % 2 == 1)
                hint = boss.Phase == 1 ? "回流将至 · 可绕背引潮，或退到" + shore + "绿带" : "下一招汲能 · 留意脚下的圈或背后金框";
            if (hint != null) NoticeHint(s,hint,good,bar:progress);
        }

        void NoticeShoals(BattleSimulation battle, string shore, NoticeSkin s)
        {
            CombatEnemy next = null;
            bool post = false, warden = false;
            foreach (var e in battle.Enemies)
            {
                if (!e.IsAlive) continue;
                post |= e.Definition.id == "rift_siphon";
                warden |= e.Definition.id == "rift_warden";
                if (e.IsWarning && (next == null || e.StateDurationMs - e.StateMs < next.StateDurationMs - next.StateMs)) next = e;
            }
            bool dry = battle.OnDryBank(battle.Y);
            string hint;
            if (next?.CurrentAttack.id == "rift_hammer")
                hint = battle.RiftBranch == null ? "守堤者突槌 · 上下让开直线" : "守堤者突槌 · 干岸也会中招，上下让开直线";
            else if (!post) return;
            else if (battle.RiftBranch != null)
                hint = dry ? "已到" + shore + "干岸 · 汲能无效" + (warden ? "，留意突槌" : "") : "潮眼 · 退至" + shore + "绿带可避汲能";
            else if (next != null || battle.ElapsedMs < 900)
                hint = !ReadyToInterrupt(battle) ? "打断未就绪 · 离开紫色水域避开汲能" :
                    "汲能不能格挡 · 面向水桩，读条时用 " + Tactics.Stop;
            else return;
            NoticeHint(s,hint,dry && next?.CurrentAttack.id != "rift_hammer");
        }

        void NoticeCourt(BattleSimulation battle, NoticeSkin s)
        {
            var boss = battle.CourtKeeper;
            if (boss == null || !boss.IsAlive) { NoticePatrol(battle,s); return; }
            bool good = battle.CourtCoreOpen;
            float remaining = boss.StateDurationMs - boss.StateMs;
            float fraction = 1f - boss.StateProgress;
            string hint;
            if (good)
                hint = (battle.CourtCounter ?? "晷轮停转") + " · 核心外露，趁现在追击！";
            else if (battle.CourtEchoPending)
            {
                good = battle.CourtOnDial;
                remaining = battle.CourtEchoMs;
                fraction = remaining / (boss.Attacks[2].warningMs + 1200f);
                string dir = battle.CourtDialX < battle.X ? "左" : "右";
                if (System.Math.Abs(battle.CourtDialX - battle.X) <= 10) dir = "";
                if (System.Math.Abs(battle.CourtDialY - battle.Y) > 10) dir += battle.CourtDialY < battle.Y ? "上" : "下";
                hint = good ? "青盘已亮 · 站稳等回刻，别离开表盘" :
                    "逆时回刻 · 先离金圈，往" + dir + "走到青盘站稳";
            }
            else if (battle.CourtResult != CourtEchoResult.None)
            {
                string result = battle.CourtResult == CourtEchoResult.Struck ? "旧圈命中" :
                    battle.CourtResult == CourtEchoResult.Guarded ? "挡住回刻" : "已避回刻";
                hint = result + "，核心仍锁 · 汲能离圈或用 " + Tactics.Stop;
                if (!boss.IsWarning) { NoticeHint(s,hint); return; }
            }
            else if (boss.State == EnemyState.Staggered)
                hint = "晷轮倒转 · 下一招封墙，穿过缺口找青色表盘";
            else if (!boss.IsWarning) return;
            else if (boss.CurrentAttack.id == "court_arc")
                hint = "贴身绕背，或迎面 " + Tactics.Counter + " 破防";
            else if (boss.CurrentAttack.id == "court_drain")
                hint = "离开落点，或用 " + Tactics.Stop + " 开核";
            else hint = "穿过亮口，落墙后用 " + Tactics.Strike + " 破墙";

            // While the seal is charging, the threat row times the wall, and the
            // tactical row times the later echo. Then the threat row owns the echo.
            bool timedAbove = boss.IsWarning || battle.CourtEchoPending;
            bool twoClocks = boss.IsWarning && battle.CourtEchoPending;
            if (timedAbove && !twoClocks) NoticeHint(s,hint,good);
            else NoticeHint(s,hint,good,remaining,fraction);
        }

        void NoticePatrol(BattleSimulation battle, NoticeSkin s)
        {
            CombatEnemy scribe = null, mirror = null;
            int count = 0;
            foreach (var enemy in battle.Enemies)
            {
                if (!enemy.IsAlive) continue;
                if (enemy.Definition.id == "court_scribe") scribe = enemy;
                if (enemy.Definition.id != "court_mirror") continue;
                count++;
                if (mirror == null || enemy.IsWarning && (!mirror.IsWarning || enemy.StateMs > mirror.StateMs)) mirror = enemy;
            }
            var gate = battle.CourtWall;
            if (battle.CourtShatterMs > 0 && count > 0)
                NoticeHint(s,"穿口碎镜 · 正面可攻，仍要避开映月落点", true,
                    battle.CourtShatterMs, battle.CourtShatterMs / BattleSimulation.CourtShatterDuration);
            else if (gate != null && gate.Owner == scribe && !gate.Crossed)
            {
                string gap = gate.GapTop - BattleSimulation.Back < 32 ? "上" : "下";
                if (!gate.Active)
                    NoticeHint(s,"复写吏封路 · " + Tactics.Stop + " 或等落墙穿" + gap + "方亮口");
                else if (count > 0)
                    NoticeHint(s,"穿过" + gap + "方亮口 · " + (count > 1 ? "双镜" : "月镜影") + "正面会短暂失守");
                else NoticeHint(s,"复写吏 · 穿" + gap + "方亮口，或用 " + Tactics.Strike + " 破墙");
            }
            else if (scribe != null && scribe.State == EnemyState.Staggered)
                NoticeHint(s,"落笔中断 · 趁现在先清复写吏", true, scribe.StateDurationMs - scribe.StateMs, 1 - scribe.StateProgress);
            else if (mirror != null && mirror.IsWarning)
                NoticeHint(s,"避开脚下落点，绕到持镜真身背后");
            else if (mirror != null && count == 1 && !battle.CourtMirrorGuarded(mirror))
                NoticeHint(s,"月镜影收招 · 正面可攻", true, mirror.StateDurationMs - mirror.StateMs, 1 - mirror.StateProgress);
            else if (count != 0) NoticeHint(s,scribe != null ? "先清复写吏，镜墙就会消失" : "月镜影 · 绕背或等收镜后再打正面");
        }

        void NoticeCart(BattleSimulation battle, NoticeSkin s)
        {
            CombatEnemy rush = null;
            int guards = 0;
            foreach (var foe in battle.Enemies)
            {
                if (!foe.IsAlive || foe.Definition.id != "mine_shield") continue;
                guards++;
                if (foe.IsWarning || foe.IsAttacking) rush = foe;
            }
            var focus = battle.MinePriority;
            string route = battle.EncounterId == "C2-03" ? (battle.EncounterBranch == "C2-A" ? "上道岔" : "下道岔") : "矿车道";
            string move;
            if (rush != null && !rush.AttackResolved && Mathf.Abs(battle.Y - rush.TargetY) <= rush.CurrentAttack.rangeDepth/2 + 12 &&
                (battle.X - rush.X) * rush.Facing >= -rush.Radius && (battle.X - rush.TargetX) * rush.Facing <= rush.Radius)
                move = (rush.TargetY < (BattleSimulation.Back + BattleSimulation.Front)/2 ? "往下" : "往上") + "让开冲锋线";
            else if (battle.MineSlinger != null)
                move = guards == 0 ? "只剩运石手 · 贴近截断抛石" : "绕到盾后 · 先打 1 号运石手";
            else if (focus != null) move = battle.MineShieldRaised(focus) ? "转火 1 号 · 趁它背对你出手" : "转火 1 号 · 收盾时可正面追击";
            else if (ReadyToInterrupt(battle))
                move = $"正面举盾 · 面向它用 {Tactics.Stop}，或绕背";
            else move = "正面举盾 · 引它冲过头再回身追击";
            NoticeHint(s,$"{route} · {guards} 面盾    {move}");
        }

        void NoticeMine(BattleSimulation battle, NoticeSkin s)
        {
            var boss = battle.MineForeman;
            if (boss == null || !boss.IsAlive)
            {
                if (battle.EncounterId == "C2-01" || battle.EncounterId == "C2-02" || battle.EncounterId == "C2-03")
                    NoticeCart(battle,s);
                return;
            }
            Color hot = new Color32(255, 113, 75, 255);
            float advance = boss.StateProgress;
            float seconds = (boss.StateDurationMs-boss.StateMs)/1000;
            float px = Screen.height / (64f * stage.orthographicSize * GUI.matrix.m00);
            const float back = BattleSimulation.Back, front = BattleSimulation.Front;
            float Floor(float y) => 360 + (y - BattleSimulation.Height / 2) * px;
            float Mini(float y) => 165 + (y - back) * 36 / (front - back);
            float Across(float x) => 640 + (x - BattleSimulation.Width / 2) * px;

            void Mark(float x, float y, float w, float h, Color ink)
            {
                FRect(Mathf.RoundToInt(x),Mathf.RoundToInt(y),Mathf.RoundToInt(w),Mathf.RoundToInt(h),ink);
            }
            void Rail(float from, float to, bool hazard)
            {
                if (to <= from) return;
                Color c = hazard ? hot : Jade;
                float y = Floor(from), end = Floor(to);
                Mark(970, Mini(from), 108, Mini(to)-Mini(from), c * new Color(1,1,1,.72f));
                if (end <= y) return;
                float left = 640 + (BattleSimulation.Left - BattleSimulation.Width/2) * px;
                float width = 1280 - 2*left;
                c.a = hazard ? (boss.IsWarning ? .10f + .16f*advance : .45f) : .08f;
                Mark(left, y, width, end-y, c);
                c.a = .90f;
                Mark(left, y, width, 2, c);
                Mark(left, end - 2, width, 2, c);
                // Crosses vs pairs of rails distinguish the active lanes without hue.
                if (!hazard || end-y < 10) return;
                for (float x = left + 22; x < left + width; x += 55)
                {
                    float mid = (y + end) * .5f;
                    Mark(x - 4, mid-4, 3, 3, c); Mark(x + 2, mid-4, 3, 3, c);
                    Mark(x - 1, mid-1, 3, 3, c);
                    Mark(x - 4, mid+2, 3, 3, c); Mark(x + 2, mid+2, 3, 3, c);
                }
            }

            string hint;
            Color bar = Gold;
            float progress = 0;
            string track = battle.MineInnerVent ? "内轨" : "外轨";
            bool warning = battle.MineVenting && battle.MineVentResponse == MineResponse.None;
            bool gauge=warning || (battle.MinePinPresent && !battle.MineHammerStopped);
            if (gauge) FRect(962,160,124,46,s.Ink);
            if (warning)
            {
                float lo = Mathf.Clamp(boss.TargetY - BattleSimulation.MineCoolRadius, back, front);
                float hi = Mathf.Clamp(boss.TargetY + BattleSimulation.MineCoolRadius, back, front);
                Rail(back, lo, !battle.MineInnerVent);
                Rail(lo, hi, battle.MineInnerVent);
                Rail(hi, front, !battle.MineInnerVent);
                int exit = battle.MineExitDirection;
                bar = exit == 0 ? Jade : hot;
                if (exit != 0)
                {
                    // The two chevrons point at a reachable safe rail, even at either depth limit.
                    float x = Across(battle.X) + (battle.X < boss.X ? -45 : 45);
                    float y = Floor(battle.Y) - 17;
                    void Arrows(Color color, float edge)
                    {
                        for (int j = 0; j < 2; j++)
                        for (int i = -4; i <= 4; i++)
                        {
                            float row = y + exit * (j * 13 - Mathf.Abs(i) * 2);
                            Mark(x + i*2 - 3 - edge,row - 1 - edge,6 + 2*edge,4 + 2*edge,color);
                        }
                    }
                    Arrows(Ink,2);
                    Arrows(Jade,0);
                }
                string move = exit == 0 ? "已在安全轨" : exit < 0 ? "上移避险" : "下移避险";
                bool ready = battle.GuardCooldownMs <= 0;
                string counter = ready ? $" / 迎面 {Tactics.Counter}" : "";
                hint = $"{track}泄压 · {move}   叉纹上 {Key(Jump)} 跳起{counter}可反震";
            }
            else if (battle.MineExposed)
            {
                string reward = battle.MineCounterExposure
                    ? (battle.MineVentResponse == MineResponse.Jumped ? "起跳反震" : "精挡反震") + " · 炉心熄火"
                    : "铜栓崩断 · 护链已毁";
                hint = $"{reward}   趁机追击！余 {NoticeTime(boss.StateDurationMs-boss.StateMs)}";
                bar = Jade;
                progress = 1-advance;
            }
            else if (battle.MineHammerStopped)
            {
                hint = "截锤成功 · " + (boss.Phase == 2 ? "本轮不再泄压，趁机追击" :
                    battle.MinePinPresent ? "铜栓还在，下次引锤后侧移" : "趁机追击");
                bar = Jade;
                progress = 1-advance;
            }
            else if (battle.MineVentResponse != MineResponse.None && (battle.MineVenting || boss.State == EnemyState.Recovering))
            {
                hint = track + "泄压 · " + (battle.MineVentResponse switch {
                    MineResponse.Escaped => "避开泄压 · 炉心仍在运转",
                    MineResponse.Blocked => $"已挡住 · 临近喷发迎面 {Tactics.Counter} 可反震",
                    MineResponse.BackTurned => "背对督工受击 · 转身迎锤再挡",
                    MineResponse.Scalded => "被蒸汽灼伤 · 下次沿绿箭头换轨",
                    MineResponse.Jumped => "跳过冲击 · 蒸汽倒灌",
                    _ => "迎面精挡 · 蒸汽倒灌"
                });
                bar = battle.MineVentResponse == MineResponse.BackTurned || battle.MineVentResponse == MineResponse.Scalded ? hot : Jade;
            }
            else if (battle.MinePinPresent)
            {
                float x = Across(BattleSimulation.MinePinX);
                float y = Floor(battle.MinePinY);
                bar = battle.MinePinLocked ? Jade : Gold;
                Mark(x - 31, y-2, 12, 4, bar); Mark(x + 19, y-2, 12, 4, bar);
                Mark(970, Mini(battle.MinePinY)-2, 108, 4, bar);
                Mark(970, Mini(boss.Y)-1, 108, 2, hot);
                string pin = battle.MinePinY < 500 ? "上道岔" : "下道岔";
                hint = pin + " · " + (battle.MinePinLocked ? (boss.IsWarning ? "铜栓已锁定 · 立即移出锤圈断链！" : "落锤砸栓")
                    : boss.IsWarning ? "落锤偏离铜栓 · 移出红圈后再引锤"
                    : "站到金色铜栓旁，引督工举锤再侧移");
            }
            else if (boss.Phase == 2)
            {
                hint = boss.IsWarning && ReadyToInterrupt(battle) && seconds > .35f
                    ? $"炉心过载 · 用 {Tactics.Stop} 截锤可阻止泄压"
                    : "炉心过载 · 让开锤圈，落锤后内外轨交替泄压";
            }
            else hint = "护链已毁 · 留意督工的落锤，贴身打断他的蓄力";
            if (gauge)
            {
                Mark(964, Mini(battle.Y)-4, 120, 8, Ink);
                Mark(967, Mini(battle.Y)-2, 114, 4, Color.white);
            }
            if (gauge) NoticePlate(s,320,162,640,42,hint,19,bar==Jade ? s.Safe : s.Paper,progress);
            else NoticeHint(s,hint,bar==Jade,bar:progress);
        }
    }
}
