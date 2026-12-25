using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.World;
using M4.SoloTrial;
using Key = DnfPixel.Input.InputActionId;
using static System.Console;

namespace M4.ManualRoute;

public sealed partial class Town
{
    enum Mode { First, Region, Trial }
    Mode mode;
    BattleSimulation battle;
    CombatBuild entry;
    string last;
    int tick;
    bool IsTrial => mode == Mode.Trial;
    bool Pending => mode == Mode.First ? first.RewardBlocked : mode == Mode.Region && region.PendingNode != null;
    bool Defeated => IsTrial ? trial.State == TrialState.Failed : battle.Phase == BattlePhase.Defeated;
    bool Running => mode switch {
        Mode.Trial => trial.State == TrialState.Fighting,
        Mode.Region => region.Phase == ChapterPhase.Fighting,
        _ => battle.RoomActive && !first.RewardBlocked && !first.GateReached && !first.Completed };

    void Fight(Mode encounter)
    {
        mode = encounter;
        entry = IsTrial ? trial.Build : battle.Build;
        tick = 0;
        last = "";
        WriteLine(IsTrial ? "抹平者 · 单人试炼（只用基础四招与跳跃）" : battle.EncounterId + " · " + battle.CurrentRoomName);
        WriteLine("X 普攻，命中后 A 追斩 | S 破势 | D 回风守 | C 跳跃 | 方向 8上 2下 4左 6右，可用斜向 7913");
        WriteLine("每行一次按键：6 60 向右半秒，6X 24 向右普攻，X 原地普攻，. 120 等一秒。时长 1–120 步，默认 24。输入时暂停。");
        WriteLine("LIVE 实时键盘 | B 放弃本次战斗回镇 | Q 退出");
        while (!closing)
        {
            foreach (var line in Hud()) WriteLine(line);
            if (Pending)
            {
                WriteLine(mode == Mode.First ? first.LastMessage : region.Message);
                var input = Read("结算未写入 · R 原单重试，B 回镇，退出后需重打");
                if (input == "B" && (mode == Mode.Region || Confirm("放弃未写入的结果"))) break;
                if (input == "R")
                {
                    if (mode == Mode.First) first.RetryReward(out _);
                    else region.RetrySettlement();
                }
                continue;
            }
            if (Defeated)
            {
                string answer = Read($"战败 {(IsTrial ? trial.Failure : "")} | R 同房重试，B 回镇");
                if (answer == "B") break;
                if (answer != "R") continue;
                bool ok = mode switch { Mode.First => first.RetryRoom(), Mode.Region => region.RetryRoom(), _ => trial.Retry() };
                if (!ok) { WriteLine("房间已变化，请重新进入。"); break; }
                tick = 0;
                last = "已重新挑战";
                continue;
            }
            if (!Running)
            {
                if (IsTrial && trial.State == TrialState.Cleared) WriteLine("抹平者已击败！本场胜利尚不写入结局。");
                else if (!IsTrial) WriteLine(mode == Mode.First ? first.LastMessage : region.Message);
                break;
            }
            string lineInput = Read("行动");
            if (lineInput == "B" || closing) break;
            if (lineInput == "LIVE") Live();
            else Step(lineInput);
        }
        if (IsTrial) trial.ReturnToTown();
        else if (mode == Mode.First) first.LeaveDungeon(out _);
        else region.ReturnToTown();
        battle = null;
    }

    void Tick(int dx, int dy, Key action)
    {
        if (action == Key.Interact) last = mode == Mode.First && first.UseBell() ? first.LastMessage : "现在无法敲钟";
        string Skill(Key key) => !IsTrial && action == key ? P.skillLoadout.Resolve(key, entry) : null;
        var cmd = new CombatCommand(dx, dy, action == Key.BasicAttack, action == Key.Chase, action == Key.Break,
            action == Key.Guard, action == Key.Jump, Skill(Key.SkillSlotF), Skill(Key.SkillSlotG), Skill(Key.SkillSlotH));
        tick++;
        if (mode == Mode.First)
        {
            first.Tick(cmd);
            while (first.TryDrainEvent(out var ev)) Observe(ev);
        }
        else if (mode == Mode.Region) region.Tick(cmd, Observe);
        else
        {
            trial.Tick(cmd);
            while (trial.TryDrain(out string signal)) last = signal;
        }
    }

    void Observe(CombatEvent ev)
    {
        last = ev.Type switch {
            CombatEventType.Hit => $"命中 {ev.Damage:0.#}", CombatEventType.PlayerHurt => $"受伤 {ev.Damage:0.#}",
            CombatEventType.PerfectBlocked => "精准格挡", CombatEventType.Blocked => "格挡", CombatEventType.Interrupted => "打断",
            CombatEventType.MpDrained => "法力被吸取", CombatEventType.BreakFailed => "破势失败", CombatEventType.WallStunned => "撞墙硬直",
            CombatEventType.EnemyDied => "击倒", CombatEventType.RoomCleared => "已清房", _ => last };
    }

    IEnumerable<string> Hud()
    {
        if (IsTrial)
        {
            var c = cues[trial.Step];
            yield return $"{c.Name} · {trial.LocalTick}/{c.LastTick} 步   开窗 {c.OpenTick}   HP {trial.Hp:0.#}  MP {trial.Mp:0.#}  核心 {trial.BossHp:0.#}";
            yield return $"我 ({trial.X:0},{trial.Y:0}) {trial.Action}   目标 ({trial.TargetX},{trial.TargetY})   {last}";
            yield return c.Kind switch { Mechanic.Beat => "开窗后对准目标打两下，可 X 接 A。",
                Mechanic.Drain => $"每 {c.PulseEvery} 步脉冲。普攻或格挡回蓝后用 S。",
                Mechanic.Fold => "换线打第一镜，再移动或追斩打第二镜。", _ => "回中线攻击核心。" };
            yield break;
        }
        var b = battle;
        yield return $"{tick} 步  我 ({b.X:0},{b.Y:0}) {(b.Facing < 0 ? '<' : '>')}  HP {b.Hp:0.#}/{b.MaxHp}  MP {b.Mp:0.#}/{b.MaxMp}  {b.Action}  {last}";
        string Ready(string skill, float ms) => !entry.HasUnlockedSkill(skill) ? "锁" : ms > 0 ? $"{ms/1000f:0.0}s" : "可";
        string[] extra = P.skillLoadout.Snapshot(entry);
        yield return $"X {b.BasicCooldownMs/1000f:0.0}s   A {(b.CanChase ? "追击!" : "—")}   S {Ready("swordsman_break", b.BreakCooldownMs)}   D {Ready("swordsman_guard", b.GuardCooldownMs)}" +
            (mode == Mode.First && first.BellAvailable ? "   Z 敲钟" : "");
        if (extra.Any(id => id != null)) yield return string.Join("  ", extra.Select((id, i) => id == null ? "" :
            $"{"FGH"[i]} {SkillName(id)} {b.GetSkillAvailability(id)} {b.GetSkillCooldownMs(id)/1000f:0.0}s"));
        foreach (var e in b.Enemies.Where(e => e.IsAlive))
        {
            string state = e.State switch { EnemyState.Warning => "预警", EnemyState.Attacking => "出招",
                EnemyState.Staggered => "硬直", EnemyState.Recovering => "收招", _ => "接近" };
            yield return $"  {e.Definition.name} ({e.X:0},{e.Y:0}) {(e.Facing < 0 ? '<' : '>')}  HP {e.Health:0.#}  {state}" +
                (b.MineShieldRaised(e) ? " 举盾" : "");
            if (e.CurrentAttack != null && (e.IsWarning || e.IsAttacking))
            {
                string target = e.CurrentAttack.shape switch {
                    "line" => $"沿 Y={e.ChargeAxisY:0} 向{(e.ChargeDirection < 0 ? "左" : "右")}",
                    "court_wall" => $"封墙 X={e.TargetX:0} 缺口 Y={e.TargetY:0}",
                    _ => $"目标 ({e.TargetX:0},{e.TargetY:0})" };
                yield return $"    {e.CurrentAttack.name} {(e.StateDurationMs-e.StateMs)/1000f:0.00}s  {target} {(e.IsInterruptible ? "可打断" : "")}";
            }
        }
        if (b.MineLinkActive) yield return "铜线保护后排";
        if (b.RiftBranch != null) yield return b.OnDryBank(b.Y) ? "已在干岸" : b.OnDryBank(BattleSimulation.Back) ? "干岸在上" : "干岸在下";
        if (b.CourtWall?.Active == true) yield return $"光墙 {b.CourtWall.LeftX:0}–{b.CourtWall.RightX:0}  缺口 Y {b.CourtWall.GapTop:0}–{b.CourtWall.GapBottom:0}";
        if (b.CourtCoreOpen) yield return "核心已暴露";
    }
}
