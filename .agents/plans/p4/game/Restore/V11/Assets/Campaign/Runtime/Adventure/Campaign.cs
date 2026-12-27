using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.SoloTrial;
using static DnfPixel.Adventure.CampaignTables;

namespace DnfPixel.Adventure
{
    // One owner of the live room. A town action only expresses intent; the original services
    // recheck evidence, settle atomically and decide which node can be exposed next.
    internal sealed partial class Campaign
    {
        internal readonly ProgressionService Service;
        internal readonly TrialGate Trial;
        internal readonly List<(string name, string hint, Action go)> Options = new List<(string,string,Action)>();
        internal readonly AdventureSession First;
        readonly ChapterRoute route;
        readonly CombatConfig config;
        CombatBuild regionalBuild;
        string[] regionalSkills;
        internal BattleSimulation Battle { get; private set; }
        internal string Message = "";
        internal int Selected;
        internal bool InTrial => Trial.State != TrialState.Town;
        internal bool InRoom => InTrial || Battle != null;
        internal bool Pending => HuntPending || EndingRetry || EchoPending || First.RewardBlocked || route.PendingNode != null;
        internal bool EndingRetry { get; private set; }
        internal Action ShowSummit;
        internal Action<bool> ShowHomecoming;
        internal int PatrolOffer { get; private set; } = -1;
        internal bool Defeated => Practice != null ? Practice.Done && !Practice.Passed : Battle?.Phase == BattlePhase.Defeated || Trial.State == TrialState.Failed;
        internal bool Cleared => Hunt != null ? Hunt.State == SideHunts.HuntState.Won && !HuntPending :
            Echo != null ? Echo.Victory != null && !EchoPending :
            Practice != null ? Practice.Passed : InTrial ? Trial.State == TrialState.Cleared : First.Active ?
            First.Completed || First.GateReached : Battle != null && route.Phase != ChapterPhase.Fighting && !Defeated && !Pending;
        internal bool Running => InRoom && !Defeated && !Cleared && !Pending;
        internal GameProfile P => Service.Profile;
        internal bool Summoner => P.classId == CharacterClassCatalog.Summoner;
        internal int RoomCount => 16;
        internal bool Ended => P.world.worldFlags.Contains(TrialGate.CompletionFlag);
        internal Action<CombatEvent> Signal;
        internal string LastSignal = "";
        internal string Objective => Options.Count > 0 ? Options[Selected].name : "暂无可用路线";
        internal readonly (SkillDefinition skill, int level)[] SkillChoices;
        internal static readonly InputActionId[] Slots = {
            InputActionId.SkillSlotF, InputActionId.SkillSlotG, InputActionId.SkillSlotH
        };

        internal Campaign(CombatConfig config, string path, string classId = null)
        {
            var common = config;
            journalPath = path;
            Service = new ProgressionService(config, new ProfileStorage(path), classId);
            this.config = config = Service.Catalog.Config;
            SkillChoices = config.progression.Where(row => row.level > 1)
                .SelectMany(row => (row.unlocks ?? Array.Empty<string>()).Where(key => key.StartsWith("skill.", StringComparison.Ordinal))
                    .Select(key => (skill: config.Skill(key.Substring(6)), row.level)))
                .Where(entry => entry.skill.@class == P.classId && SkillLoadout.IsChoice(entry.skill.id)).ToArray();
            First = new AdventureSession(config, Service, true, new WorldService(Service));
            if (!First.OpenChapter(Ledger.Where(r => r.RewardId.StartsWith("c1_")).ToArray(), Routes,
                new ChapterRoomAdapter(), Array.Empty<string>(), out string reason)) throw new InvalidOperationException(reason);
            route = RegionalClaims.Open(Service, Regions, Nodes, Ledger, StartRegional);
            route.Settled=Settled;
            route.SettlementError=()=>Sound("UiError");
            Trial = new TrialGate(Service, route, config, Rules.Single(), Cues, common);
            if (P.echo.Pending != null) Message = "回响胜利已登记，确认领取。";
            else Message = Service.LoadMessage;
            Refresh();
        }

        internal bool SetSkill(InputActionId slot, string expected, string next)
        {
            if (InRoom || Pending) { Message = "请先完成结算并回镇"; return false; }
            if (!Service.TrySetSkill(slot, expected, next, out Message)) { Sound("UiError"); return false; }
            if (expected!=next) Sound("Loadout");
            Message = next == null ? "已卸下技能" : "已装配 · " + config.Skill(next).name;
            return true;
        }

        BattleSimulation StartRegional(string id, string branch)
        {
            Battle = ChapterBattle.Start(Service, id, branch);
            if (Battle == null) return null;
            NewRound();
            regionalBuild = Battle.Build;
            regionalSkills = P.skillLoadout.Snapshot(regionalBuild);
            return Battle;
        }

        internal CombatCommand Command(int x, int y, Func<InputActionId, bool> pressed,
            Func<InputActionId, bool> held = null, bool consumed = false, int? dx = null, int? dy = null)
        {
            if (Practice != null) return Practice.Command(pressed);
            var input = LoadoutCommand(x, y, pressed);
            return Summoner ? SummonControls.Read(x, y, pressed, held ?? (_ => false), consumed, dx, dy, input) : input;
        }

        CombatCommand LoadoutCommand(int x, int y, Func<InputActionId, bool> pressed)
        {
            if (InTrial)
            {
                string Form(int i) => Trial.FormSlot(i) is string id && pressed(Slots[i]) ? id : null;
                return new CombatCommand(x, y, pressed(InputActionId.BasicAttack),
                    pressed(InputActionId.Chase), pressed(InputActionId.Break), pressed(InputActionId.Guard),
                    pressed(InputActionId.Jump), Form(0), Form(1), Form(2));
            }
            if (First.Active) return First.BuildCommand(x, y, pressed);
            string Resolve(InputActionId id, int slot) => pressed(id) && regionalSkills != null && slot < regionalSkills.Length
                ? regionalSkills[slot] : null;
            return new CombatCommand(x, y, pressed(InputActionId.BasicAttack), pressed(InputActionId.Chase),
                pressed(InputActionId.Break), pressed(InputActionId.Guard), pressed(InputActionId.Jump),
                Resolve(InputActionId.SkillSlotF, 0), Resolve(InputActionId.SkillSlotG, 1),
                Resolve(InputActionId.SkillSlotH, 2));
        }

        internal void Refresh()
        {
            if (InRoom || Trail.Active) return;
            ResetSiteOffers();
            PatrolOffer = -1;
            Options.Clear();
            Selected = 0;
            if (OfferFirstChapter()) return;
            var options = route.Options;
            if (options.Main.Count == 0) Message = options.LockedReason;
            foreach (var next in options.Main.Concat(options.Side))
            {
                if (next.Action == ChapterAction.EnterTrial)
                {
                    Options.Add(((Ended ? "已通关 · 再战" : "终局试炼") + " · 抹平者", "查看山门 · 单人挑战、回响追件与回镇补遗", () => {
                        if (ShowSummit != null) ShowSummit();
                        else StartSoloTrial();
                    }));
                    continue;
                }
                if (next.Action == ChapterAction.Resolve) { OfferRumorLead(next); continue; }
                string verb = next.Action == ChapterAction.Fight ? "出发" : next.Action == ChapterAction.Deliver ?
                    "交付" : next.Action == ChapterAction.Choose ? "选路" : "调查";
                string hint = next.Action == ChapterAction.Deliver ? Nodes.Single(x => x.NodeId == next.NodeId).VisibleReturn : Hint(next.NodeId);
                if (next.Action == ChapterAction.Deliver) MarkSiteOffer("notice_board");
                Options.Add((next.NodeId + "   " + verb + " · " + next.Name, hint, () => {
                    if (!route.Enter(next.NodeId)) { Message = "当前路线已变化"; Battle = null; Refresh(); return; }
                    if (next.Action == ChapterAction.Fight) { Message = next.Name; return; }
                    route.OnInteraction(next.NodeId, next.Trigger);
                    Message = route.Message;
                    if (!Pending) { route.ReturnToTown(); Refresh(); }
                }));
            }
            OfferEcho();
            OfferPractice(options);
            OfferFirstBacktrack();
            OfferTowerVisit();
        }

        internal bool StartSoloTrial()
        {
            if (!Walking || !Trial.Enter((ulong)P.seed)) { Message = "山门未开放，请核对主线交付。"; return false; }
            NewRound();
            DrainTrial();
            return true;
        }

        void ConfirmEnding()
        {
            bool first = !Ended;
            if (first && !Trial.TryRecordEnding(Trial.PendingEndingId, out Message))
            {
                EndingRetry = true;
                Sound("UiError");
                return;
            }
            EndingRetry = false;
            if (first) Win("TrialVictory");
            Trial.ReturnToTown();
            Refresh();
            Message = first ? "青棠在南门等你交班。" : "已回南门，可重读镇志尾页。";
            ShowHomecoming?.Invoke(first);
        }

        internal void Confirm()
        {
            if (Hunt != null) { if (HuntPending) RecordSeal(); else if (!Running) LeaveHunt(); return; }
            if (Trail.Active) return;
            if (InTrial && Cleared) { ConfirmEnding(); return; }
            if (EchoPending) { PayEcho(); return; }
            if (Practice != null) { Leave(); return; }
            if (Pending)
            {
                if (First.RewardBlocked) { First.RetryReward(out Message); DrainChapter(); }
                else { route.RetrySettlement(); Message = route.Message; }
                if (!InRoom && !Pending) { route.ReturnToTown(); Refresh(); }
                return;
            }
            if (!InRoom) { if (Options.Count > 0) Options[Selected].go(); return; }
            if (Cleared || Defeated) Leave();
        }

        internal void Leave()
        {
            if (Hunt != null) { if (!HuntPending) LeaveHunt(); return; }
            if (Echo != null) { if (!EchoPending) LeaveEcho(); return; }
            if (Practice != null) { EndPractice(); return; }
            if (Pending) return;
            if (InTrial)
            {
                if (Cleared) return; // Only explicit confirmation may settle the last bell.
                Trial.ReturnToTown();
            }
            else if (First.Active)
            {
                var reward = First.LastReward;
                if (!First.LeaveDungeon(out Message)) return;
                if (reward != null) Message = reward.Describe();
            }
            else route.ReturnToTown();
            Battle = null;
            regionalBuild = null;
            regionalSkills = null;
            Refresh();
        }

        internal void Retry()
        {
            if (Hunt != null) { RetryHunt(); return; }
            if (Practice != null) { if (Practice.Done) StartDrill(Practice.CounterMode); return; }
            if (!Defeated || Pending) return;
            if (Echo != null) { Echo.Retry(); NewRound(); Message = "重新挑战回响"; return; }
            if (InTrial) { if (Trial.Retry()) NewRound(); DrainTrial(); }
            else if (First.Active) { if (First.RetryRoom()) NewRound(); }
            else if (route.RetryRoom()) NewRound();
            Message = "重新挑战";
        }

        internal void Tick(CombatCommand command)
        {
            stepSounds.Clear();
            if (Practice != null)
            {
                bool before=Practice.Done;
                Practice.Tick(command, ObserveAudio);
                if (Practice.Done && !before) Sound(Practice.Passed ? "PracticePass" : "PracticeMiss");
                return;
            }
            if (!Running) return;
            if (Hunt != null) { TickHunt(command); return; }
            if (Echo != null) { TickEcho(command); return; }
            if (InTrial) { Trial.Tick(command); DrainTrial(); return; }
            if (First.Active)
            {
                First.Tick(command);
                DrainChapter();
                Message = First.WorldBoss && First.Completed && First.LastReward == null
                    ? (First.HiddenEventResolved ? "点灯人已回镇，整条街都亮了。" : "旧塔的微光还在，回镇后可再次探访。")
                    : First.LastMessage;
            }
            else { route.Tick(command, ObserveAudio); Message = route.Message; }
        }

        void DrainTrial() => ObserveTrial();
    }
}

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        // The save already distinguishes paid XP, actual clears and a durable landmark choice.
        // Never keep a second chapter cursor, and never turn a survey into a clear event.
        bool OfferFirstChapter()
        {
            var choice = P.world.landmarkChoice;
            var next = Routes.Where(r => r.Route == "standard" && !P.claimedRewards.Contains(r.RewardId))
                .OrderBy(r => r.Step).FirstOrDefault();
            if (next == null) return false;
            var way = choice == "unselected" || next.Step < 3 ? "standard" : choice;
            var step = Routes.Single(r => r.Route == way && r.RewardId == next.RewardId);
            if ((way == "bridge" || way == "clock") && (step.Trigger == "claim:route_survey" ||
                step.Trigger == "claim:tower_briefing" || step.Trigger == "clear:C1-04")) MarkSiteOffer(way);
            if (step.Trigger.StartsWith("clear:", StringComparison.Ordinal))
                OfferFirstRoom(way, step.Trigger.Substring(6), false);
            else
            {
                bool survey = step.GrantMode == "backfill";
                string title = FirstReport(step.Trigger, way);
                int xp = Routes.Where(r => r.Route == way && r.Trigger == step.Trigger &&
                        !P.claimedRewards.Contains(r.RewardId))
                    .Sum(r => Ledger.Single(row => row.RewardId == r.RewardId).XP);
                string hint = survey ? $"补齐 {xp} 经验；跳过的房间可补打领物品" : $"交付后获得 {xp} 经验";
                string id = survey ? "town:survey:" + way : "town:" + step.RewardId;
                MarkSiteOffer("notice_board");
                Options.Add(("公告栏 · " + title, hint, () => {
                    var result = First.ClaimChapter(way, step.Trigger, id);
                    ResultSound(result.Ok,"DeliverySuccess",id);
                    Message = result.Ok ? $"{title}  +{result.Reward.experience} 经验" : result.Message;
                    Refresh();
                }));
            }
            if (choice == "unselected" && Routes.Any(r => r.RewardId == next.RewardId && r.GrantMode == "backfill"))
            {
                var town = new WorldService(Service);
                foreach (var row in town.Interactables.Where(r => r.kind == "repair"))
                {
                    var preview = town.PreviewRepair(row.id);
                    string effect = row.outcomeValue == "bridge" ? "侧路勘察后挑战守门人" : "守门人战可敲钟一次";
                    MarkSiteOffer(row.id);
                    Options.Add(("捷径 · 修复" + row.name + "  /  " + effect,
                        preview.CanConfirm ? row.confirmText : preview.Reason, () => ReviewFirstRepair(town, row)));
                }
            }
            OfferFirstBacktrack();
            OfferTowerVisit();
            return true;
        }

        void ReviewFirstRepair(WorldService town, WorldInteractableDefinition row)
        {
            var preview = town.PreviewRepair(row.id);
            if (!preview.CanConfirm) { Message = preview.Reason; Refresh(); return; }
            // Require a deliberate second action, including for a mouse click; cancel is the default.
            Message = row.confirmText;
            Selected = 0;
            ResetSiteOffers();
            ActiveSite = row.id;
            Options.Clear();
            Options.Add(("返回选路", "保留材料，仍可走普通山道", () => { Sound("UiCancel"); Message = "已取消修复"; Refresh(); }));
            Options.Add(("确认修复" + row.name + "   " + preview.Cost, "修复后自动保存，本局不能改选", () => {
                if (InRoom || Pending) return;
                var repair = town.Repair(row.id, "town:repair:" + row.id);
                Message=repair.Message;
                ResultSound(repair.Ok && repair.Code==WorldCode.Ok,SoundBank.Resolve("RepairSuccess",row.id),"repair:"+row.id);
                Refresh();
            }));
        }

        void OfferFirstBacktrack()
        {
            // Only offer the first real gap. ChapterGate still checks prior clears AND claims.
            var gap = Routes.Where(r => r.Route == "standard" && r.Trigger.StartsWith("clear:", StringComparison.Ordinal)
                    && P.claimedRewards.Contains(r.RewardId) && !P.world.worldFlags.Contains(r.Trigger)
                    && Routes.Any(s => s.GrantMode == "backfill" && s.RewardId == r.RewardId))
                .OrderBy(r => r.Step).FirstOrDefault();
            if (gap == null) return;
            string node = gap.Trigger.Substring(6);
            if (ChapterGate.CanEnter(Service, "standard", node, out _)) OfferFirstRoom("standard", node, true);
        }

        void OfferFirstRoom(string way, string node, bool backtrack)
        {
            if (backtrack) PatrolOffer = Options.Count;
            string title = config.chapterRooms.Single(r => r.nodeId == node).name;
            string verb = backtrack ? "补打" : "出发";
            string label = way == "clock" ? " · 钟楼旧门" : way == "bridge" ? " · 哨塔侧路" : "";
            string hint = backtrack ? "勘察已领经验，本次只发首胜物品" : way == "clock" ?
                "守门人预警或出招时按交互键敲钟，每场一次" : Hint(node);
            if (node == "C1-04" && !Rumors.Chapter(1).Done) MarkSiteOffer("cracked_wall");
            if (node == "C1-01")
            {
                trailOffer = Options.Count;
                label = " · 山道前场";
                hint = "进入山道前场。可先上坡调查残灯，靠近东侧白石再确认接战。";
            }
            Options.Add(($"{node}   {verb} · {title}{label}", hint, () => {
                if (First.EnterChapter(way, node, out Message)) { Battle = First.Battle; NewRound(); }
            }));
        }

        internal bool ClockFight => First.Active && First.WorldBoss && P.world.landmarkChoice == "clock";
    }
}

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        internal TideDrill Practice { get; private set; }

        bool PracticeOpen(ChapterOptions options) => !Summoner && !InRoom && !Pending && !First.Active &&
            route.Phase == ChapterPhase.Town && P.level >= 28 && P.level <= 32 &&
            options.Main.Any(s => s.NodeId == "C3-04" && s.Action == ChapterAction.Fight) &&
            P.claimedRewards.Contains("c3_c03_clear") && P.claimedRewards.Contains("c3_q04_record") &&
            !P.claimedRewards.Contains("c3_c04_boss") && TideDrill.Learned(Service.CreateBuild());

        void OfferPractice(ChapterOptions options)
        {
            if (!PracticeOpen(options)) return;
            MarkSiteOffer("dojo");
            Options.Add(("舟册练习  ·  旋风双扫", "1.00 秒出招，前后各扫中一次。无消耗、无奖励。", () => BeginPractice(false)));
            MarkSiteOffer("dojo");
            Options.Add(("舟册练习  ·  精挡反击", "1.18 秒挡，1.70 秒反击。无消耗、无奖励。", () => BeginPractice(true)));
        }

        void BeginPractice(bool counter)
        {
            if (!PracticeOpen(route.Options)) return; // recheck any retained menu callback
            StartDrill(counter);
            Service.SetBattleActive(true);
        }

        void StartDrill(bool counter)
        {
            Practice = new TideDrill(config, counter);
            Battle = Practice.Arena;
            NewRound();
            if (counter) Sound(SoundBank.Resolve("Warning","thrower_stone"),1250);
        }

        void EndPractice()
        {
            Message = Practice.Done ? Practice.Summary : "已结束练习，随时可以再试。";
            Practice = null;
            Battle = null;
            Service.SetBattleActive(false);
            Refresh();
        }
    }

    // Frame-driven form of growth-choice/TidePractice.Round. The arena has no profile,
    // reward, route, storage or hardware input references. The normal simulation owns MP and cooldowns.
    internal sealed class TideDrill
    {
        const string Spin = "swordsman_whirlwind", Counter = "swordsman_parry";
        static readonly string[] Required = { Spin, Counter, "swordsman_guard" };
        internal static bool Learned(CombatBuild build) => Required.All(build.HasUnlockedSkill);
        internal const int Duration = 300;
        internal readonly BattleSimulation Arena;
        internal readonly bool CounterMode;
        internal readonly InputActionId Slot;
        internal readonly string Skill;
        readonly CombatEnemy target;
        readonly float cost;
        internal int Time { get; private set; }
        internal int Hits { get; private set; }
        internal int Perfect { get; private set; }
        internal int Hurt { get; private set; }
        internal int Casts { get; private set; }
        internal float Spent => Casts * cost;
        internal bool Done => Time == Duration;
        internal bool Passed => Done && Casts > 0 && (CounterMode ? Perfect == 1 && Hits == 1 && Hurt == 0 : Hits == 2);
        internal string Name => CounterMode ? "精挡反击" : "旋风双扫";
        internal string Summary => $"{Name} · {(Passed ? "达成" : "未达成")}    命中 {Hits}    精挡 {Perfect}    受击 {Hurt}    技能耗蓝 {Spent:0}";

        internal TideDrill(CombatConfig config, bool counter)
        {
            CounterMode = counter;
            Slot = counter ? InputActionId.SkillSlotG : InputActionId.SkillSlotF;
            var build = new CombatBuild(Required);
            var error = SkillLoadout.Empty.Change(Slot, null, counter ? Counter : Spin, build, out var trial);
            if (error != null) throw new InvalidOperationException(error);
            Skill = trial.Resolve(Slot, build);
            cost = config.Skill(Skill).mp;
            Arena = new BattleSimulation(config, counter, build, trial.Snapshot(build));
            Arena.StartRoom(1);
            target = Arena.Enemies[0];
            foreach (var other in Arena.Enemies.Skip(1))
            {
                other.Health = 0;
                other.State = EnemyState.Dead;
                other.Y = -500; // the shared view draws a name even for dead enemies
            }
            target.Health = 1000;
            target.X = Arena.X + (counter ? 48 : 200);
            target.Y = Arena.Y;
            if (!counter) return; // stationary AI; no incoming telegraph for the crossing dummy
            target.CurrentAttack = config.EnemyAttack("thrower_stone");
            target.TargetX = Arena.X;
            target.TargetY = Arena.Y;
            target.State = EnemyState.Warning;
            target.StateDurationMs = 150 * CombatFrameClock.TickMs;
        }

        internal CombatCommand Command(Func<InputActionId, bool> pressed) => new CombatCommand(
            guard: CounterMode && pressed(InputActionId.Guard), equippedSkillId: pressed(Slot) ? Skill : null);

        internal void Tick(CombatCommand input, Action<CombatEvent> signal)
        {
            if (Done) return;
            int t = ++Time;
            target.X = Arena.X + (CounterMode ? 48 : t < 135 || t > 200 ? 200 : t < 167 ? 48 : -48);
            if (CounterMode && t == 150)
            {
                target.State = EnemyState.Attacking;
                target.StateMs = 0;
                target.StateDurationMs = target.CurrentAttack.activeMs;
                target.AttackResolved = false;
            }
            // Ignore movement held through a menu or carried over on the second tick of a render frame.
            Arena.Tick(new CombatCommand(guard: CounterMode && input.Guard,
                equippedSkillId: input.EquippedSkillId == Skill ? Skill : null));
            while (Arena.TryDrainEvent(out var e))
            {
                if (e.Type == CombatEventType.PerfectBlocked) ++Perfect;
                if (e.Type == CombatEventType.PlayerHurt) ++Hurt;
                if (e.Type == CombatEventType.ActionStarted && e.Detail == Skill) ++Casts;
                if (e.Type == CombatEventType.Hit && e.Detail == Skill) ++Hits;
                signal?.Invoke(e);
            }
            if (CounterMode && t == 150)
            {
                target.State = EnemyState.Recovering;
                target.StateMs = 0;
                target.StateDurationMs = Duration * CombatFrameClock.TickMs;
            }
        }
    }
}

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        // Derive the visible page from keyboard selection. Mouse page turns never enter a room.
        internal const int TownRows = 5;
        internal int TownPage => Selected / TownRows;
        internal int TownPages => (Options.Count + TownRows - 1) / TownRows;

        internal void TurnTownPage(int direction)
        {
            if (InRoom || Pending || TownPages < 2) return;
            Selected = ((TownPage + direction + TownPages) % TownPages) * TownRows;
        }

        string TowerRoute => P.world.landmarkChoice == "unselected" ? "standard" : P.world.landmarkChoice;

        internal bool CanRevisitTower => !InRoom && !Pending && !First.Active && route.Phase == ChapterPhase.Town &&
            P.world.worldFlags.Contains("clear:C1-04") && P.claimedRewards.Contains("c1_c04_boss") &&
            !P.claimedRewards.Contains("c1_h01_lamplighter") && !P.world.discoveredEvents.Contains(WorldService.HiddenEventId) &&
            ChapterGate.CanEnter(Service, TowerRoute, "C1-04", out _);

        void OfferTowerVisit()
        {
            if (!CanRevisitTower) return;
            string way = TowerRoute;
            string path = way == "clock" ? "钟楼旧门" : way == "bridge" ? "哨塔侧路" : "普通山道";
            MarkSiteOffer("cracked_wall");
            Options.Add(("C1-04   回访 · 旧塔微光 · " + path, "墙缝里还有微光。等守门人发怒，借它的冲势试试。", () => {
                if (!CanRevisitTower || TowerRoute != way) return;
                if (First.EnterChapter(way, "C1-04", out Message)) { Battle = First.Battle; NewRound(); }
            }));
        }
    }
}

namespace DnfPixel.Adventure
{
    // The journal is a view of one visit to town. No callbacks, profile or service references
    // are kept: a delivery, repair, battle or reload is reflected on the next open.
    internal sealed class JournalBook
    {
        internal readonly JournalChapter[] Chapters = { new JournalChapter(), new JournalChapter(),
            new JournalChapter(), new JournalChapter() };
        internal readonly List<JournalTask> Tasks = new List<JournalTask>();
        internal readonly string[] Actions;
        internal readonly int Selected;
        internal int Current => Array.FindLastIndex(Chapters, c => c.Known);

        internal JournalBook(string[] actions, int selected) { Actions = actions; Selected = selected; }
    }

    internal sealed class JournalChapter
    {
        internal readonly List<(string title, string state, bool todo)> Rows = new List<(string,string,bool)>();
        internal string Summary, Note = "", Side = "";
        internal bool Known => Rows.Count != 0;
    }

    internal sealed partial class Campaign
    {
        internal JournalBook ReadJournal()
        {
            var book = new JournalBook(Options.Select(o => o.name).ToArray(), Selected);
            var progress = route.Options;
            bool Paid(string id) => P.claimedRewards.Contains(id);
            bool Flag(string id) => P.world.worldFlags.Contains(id);
            bool Offered(string id) => book.Actions.Any(a => a.StartsWith(id + " ", StringComparison.Ordinal));
            string Summary(string prefix)
            {
                var required = Ledger.Where(r => r.Required == 1 && r.RewardId.StartsWith(prefix, StringComparison.Ordinal));
                var fights = required.Where(r => r.Kind == "encounter");
                var tasks = required.Where(r => r.Kind == "story");
                return $"实战首胜  {fights.Count(r => Flag(r.Trigger))}/{fights.Count()}     委托完成  {tasks.Count(r => Paid(r.RewardId))}/{tasks.Count()}";
            }

            var first = book.Chapters[0];
            first.Summary = Summary("c1_");
            var path = Routes.Where(r => r.Route == "standard").OrderBy(r => r.Step).ToArray();
            var next = path.FirstOrDefault(r => !Paid(r.RewardId));
            var choice = P.world.landmarkChoice;
            bool repairing = book.Actions.Any(a => a.StartsWith("确认修复", StringComparison.Ordinal));
            bool surveying = book.Actions.Any(a => a.StartsWith("公告栏", StringComparison.Ordinal) && a.Contains("勘察"))
                && choice != "unselected";
            bool gap = false;
            for (int i = 0; i < path.Length; ++i)
            {
                var row = path[i];
                if (row.Trigger == "claim:tower_briefing" && (row == next || Paid(row.RewardId)))
                    first.Rows.Add(("守门人简报", Paid(row.RewardId) ? "已听取 · 已领" : "待听取", !Paid(row.RewardId)));
                if (!row.Trigger.StartsWith("clear:", StringComparison.Ordinal)) continue;
                string id = row.Trigger.Substring(6);
                bool won = Flag(row.Trigger), paid = Paid(row.RewardId), done = Paid(path[i + 1].RewardId);
                if (!won && !paid && !Offered(id) && !(row == next && repairing)) continue;
                string state;
                if (won)
                    state = done ? "实战已通关 · 委托已领" : surveying ? "实战已通关 · 待勘察交付" : "实战已通关 · 待交付";
                else if (paid && Routes.Any(r => r.RewardId == row.RewardId && r.GrantMode == "backfill"))
                {
                    gap = true;
                    state = Offered(id) ? "勘察已领经验 · 可补打" : "勘察已领经验 · 待补前一战";
                }
                else state = repairing ? "待选路" : "待出发";
                first.Rows.Add((id + "  " + config.chapterRooms.Single(r => r.nodeId == id).name, state, !done || !won));
            }
            if (choice == "bridge") first.Note = "断桥已修 · 本局不能修钟楼。";
            else if (choice == "clock") first.Note = "钟楼已修 · 本局不能修桥。";
            else if (book.Actions.Any(a => a.Contains("修复"))) first.Note = "修桥、修钟楼只能选其一，确认后不能改选。";
            else if (Paid("c1_q04_tower_briefing")) first.Note = "普通山道 · 未修复地标。";
            if (gap) first.Note += " 补打只领首胜物品。";
            if (Paid("c1_h01_lamplighter")) first.Side = "点灯人 · 已救出，奖励已领。整条街的灯都亮了。";
            else if (Flag("clear:C1-04"))
                first.Side = book.Actions.Any(a => a.StartsWith("C1-04 ") && a.Contains("回访"))
                    ? "传闻 · 旧塔的墙缝里还有微光，可以回访。" : "镇口的灯已亮起。";

            for (int i = 1; i < book.Chapters.Length; ++i)
            {
                var chapter = book.Chapters[i];
                var region = Regions.Single(r => r.Chapter == "C" + (i + 1));
                var nodes = Nodes.Where(n => n.AreaId == region.AreaId).ToArray();
                bool resolved = nodes.Any(n => n.EncounterKind == "hidden" && Paid(n.RewardIds));
                string rumor = "";
                chapter.Summary = Summary("c" + (i + 1) + "_");
                foreach (var node in nodes)
                {
                    string id = node.NodeId;
                    if (node.EncounterKind == "hidden")
                    {
                        if (Paid(node.RewardIds)) chapter.Side = node.Name + " · 已领。" + node.VisibleReturn;
                        else if (Offered(id) && progress.Side.Any(step => step.NodeId == id))
                        {
                            bool pastBoss = nodes.Any(n => n.EncounterKind == "boss" && progress.Changes.ContainsKey(n.NodeId));
                            chapter.Side = node.Name + (pastBoss ? " · 可补做  " : " · 可调查  ") + Rumors.Chapter(i + 1).Directions;
                        }
                        continue;
                    }
                    if (node.EncounterKind == "branch")
                    {
                        if (Flag("choice:" + id) && Paid(node.RewardIds)) chapter.Rows.Add((node.Name, "已选路 · 已领", false));
                        else if (Offered(id))
                        {
                            var available = nodes.Where(n => n.EncounterKind == "branch" && Offered(n.NodeId)).ToArray();
                            if (node == available[0])
                                chapter.Rows.Add((string.Join(" / ", available.Select(n => n.Name)), "待选路", true));
                        }
                        continue;
                    }
                    bool won = Flag("clear:" + id);
                    if (!won && !Offered(id)) continue;
                    bool delivered = progress.Changes.TryGetValue(id, out var change);
                    chapter.Rows.Add((id + "  " + node.Name, delivered ? "实战已通关 · 已交付" :
                        won ? "实战已通关 · 待交付" : "待出发", !delivered));
                    // Never use an uncommitted VisibleReturn or a hidden node's teaching hint as a clue.
                    if (!delivered) continue;
                    chapter.Note = "回报 · " + change;
                    if (node.EncounterKind == "elite") rumor = change;
                }
                if (!resolved && rumor.Length > 0) chapter.Note = "传闻 · " + rumor;
                if (region.Chapter == "C4" && progress.Main.Any(s => s.Action == ChapterAction.EnterTrial))
                    chapter.Rows.Add(("终局试炼", Ended ? "已通关 · 可再战" : "可挑战", !Ended));
            }
            ListJournalTasks(book, progress);
            return book;
        }
    }
}
