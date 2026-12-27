using DnfPixel.Combat;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        void ShowBoss3(BattleSimulation battle)
        {
            if (battle == null || !battle.RoomActive || !battle.EncounterId.StartsWith("C3-", System.StringComparison.Ordinal)) return;
            string shore = battle.RiftBranch == "C3-A" ? "上方" : "下方";
            if (battle.EncounterId != "C3-04")
            {
                ShowRiftShoals(battle, shore);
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
                hint = battle.RiftRebounded ? $"逆潮反噬　·　{reward}　·　趁开闸追击！" :
                    boss.Phase == 2 && boss.StateDurationMs == 900 ? "闸冠碎裂　·　下一击锁定落点，闪开后引潮印压住司闸" : "闸心外露　·　追击！";
            }
            else if (boss.IsWarning && boss.CurrentAttack.id == "rift_flash")
            {
                hint = boss.Phase == 2 ? "飞扑已锁点　·　干岸也会中招，纵移离开落点" : "青闪不可破　·　上下错开，准备绕背";
                progress = 1 - boss.WarningProgress;
            }
            else if (boss.IsWarning && boss.CurrentAttack.id == "rift_reflux")
            {
                progress = battle.RiftSealed ? (boss.StateDurationMs - boss.StateMs) / (boss.StateDurationMs - battle.RiftSealAt)
                    : 1 - boss.StateMs / battle.RiftSealAt;
                good = battle.RiftLinked;
                if (!battle.RiftSealed)
                {
                    hint = battle.RiftStamp ? (good ? "已罩住司闸　·　等印变红再出圈" : "引潮印贴近司闸　·　锁定后出圈可反噬") :
                        (good ? "闸线接通　·　站稳至锁定" : "绕到司闸背后金框内　·　锁定时引潮反噬");
                    if (!good && battle.BreakCooldownMs <= 0 && battle.Mp >= 25)
                        hint += "　/　近身 " + Key(InputActionId.Break) + " 破势";
                }
                else if (battle.RiftStamp)
                {
                    good = battle.RiftCounterReady;
                    string exit = battle.RiftExitDepth < 0 ? "向上出圈" : "向下出圈";
                    if (battle.RiftEscaped) hint = good ? "司闸已入印　·　留在圈外等反噬" : "未罩住司闸　·　留在圈外避潮";
                    else if (battle.OnDryBank(battle.Y)) hint = battle.RiftLinked ?
                        "干岸免汲能　·　仍在印内，" + exit + "才反噬" : "未罩住司闸　·　留在干岸避潮";
                    else hint = (battle.RiftLinked ? "已锁住司闸" : "未罩住司闸") + "　·　" + exit + "！";
                }
                else hint = good ? "回流已逆转　·　靠近司闸追击！" : battle.OnDryBank(battle.Y) ? "已到干岸　·　等待潮退" :
                    "全场回流　·　快去" + (battle.RiftBranch == "C3-A" ? "上方" : "下方") + "绿岸！";
            }
            else if (boss.State == EnemyState.Approaching && boss.AttackSequence == 0)
                hint = boss.Phase == 1 ? shore + "绿带只挡汲能　·　先躲青闪，再绕到司闸背后" : "飞扑将至　·　亮圈后离开落点";
            else if (boss.State == EnemyState.Recovering && boss.AttackSequence % 2 == 1)
                hint = boss.Phase == 1 ? "回流将至　·　可绕背引潮，或退到" + shore + "绿带" : "下一招汲能　·　留意脚下的圈或背后金框";
            if (hint != null) TideBanner(hint, good, progress);
        }

        void ShowRiftShoals(BattleSimulation battle, string shore)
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
                hint = battle.RiftBranch == null ? "守堤者突槌　·　上下让开直线" : "守堤者突槌　·　干岸也会中招，上下让开直线";
            else if (!post) return;
            else if (battle.RiftBranch != null)
                hint = dry ? "已到" + shore + "干岸　·　汲能无效" + (warden ? "，留意突槌" : "") : "潮眼　·　退至" + shore + "绿带可避汲能";
            else if (next != null || battle.ElapsedMs < 900)
                hint = battle.BreakCooldownMs > 0 || battle.Mp < 25 ? "破势未就绪　·　离开紫色水域避开汲能" :
                    "汲能不能格挡　·　靠近水桩，读条时按 " + Key(InputActionId.Break) + " 破势";
            else return;
            TideBanner(hint, dry && next?.CurrentAttack.id != "rift_hammer", next == null ? 0 : 1 - next.WarningProgress);
        }

        void TideBanner(string hint, bool good, float progress)
        {
            Panel(198, 150, 884, 48);
            Label(216, 151, 852, hint, good ? small : body);
            var before = GUI.color;
            GUI.color = good ? Jade : Gold;
            GUI.DrawTexture(new Rect(198, 194, 884 * Mathf.Clamp01(progress), 4), Texture2D.whiteTexture);
            GUI.color = before;
        }
    }
}
