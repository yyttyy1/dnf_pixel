using DnfPixel.Combat;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        void ShowBoss3(BattleSimulation battle)
        {
            if (battle == null || battle.EncounterId != "C3-04" || !battle.RoomActive) return;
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
                hint = boss.Phase == 2 ? "飞潮扑击　·　离开落点，下次回流留意地面潮印" : "青闪不可破　·　侧移或格挡，准备绕至背后";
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
                    hint += "　 /　" + Key(InputActionId.Break) + " 可破势";
                }
                else if (battle.RiftStamp)
                {
                    bool outside = !battle.InsideRiftStamp(battle.X, battle.Y);
                    good &= outside;
                    hint = good ? "已脱离潮印　·　等待反噬，准备追击" : outside ? "已脱离潮印　·　留在圈外" :
                        battle.OnDryBank(battle.Y) ? "干岸可避潮　·　离开红印才可反噬" : "潮印已锁　·　快出圈！";
                }
                else hint = good ? "回流已逆转　·　靠近司闸追击！" : battle.OnDryBank(battle.Y) ? "已到干岸　·　等待潮退" :
                    "全场回流　·　快去" + (battle.RiftBranch == "C3-A" ? "上方" : "下方") + "绿岸！";
            }
            if (hint == null) return;
            Panel(198, 150, 884, 48);
            Label(216, 151, 852, hint, good ? small : body);
            var before = GUI.color;
            GUI.color = good ? Jade : Gold;
            GUI.DrawTexture(new Rect(198, 194, 884 * Mathf.Clamp01(progress), 4), Texture2D.whiteTexture);
            GUI.color = before;
        }
    }
}
