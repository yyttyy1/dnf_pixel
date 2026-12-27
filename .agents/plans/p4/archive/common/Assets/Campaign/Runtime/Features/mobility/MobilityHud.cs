using DnfPixel.Combat;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        GUIStyle windCaption;

        void ShowMobility(BattleSimulation b)
        {
            if (b == null || !b.RoomActive || game.Practice != null) return;
            if (windCaption == null)
            {
                windCaption = Style(17, Ivory);
                windCaption.wordWrap = false;
                windCaption.clipping = TextClipping.Clip;
            }
            string wind = b.WindTicks > 0 ? $"{Key(Jump)} 高跳  {b.WindTicks/120f:0.0}s" :
                b.WindCooldown > 0 ? $"冷却 {b.WindCooldown/120f:0.0}s" : $"激活后 {Key(Jump)} 高跳";
            string cut = b.Traversing ? $"第 {b.Crossing} 段  ·  " + (b.Crossing == 3 ? "终斩" : "可转向续按") :
                b.LinkRemaining > 0 ? $"续按第 {b.Crossing+1} 段  {b.LinkRemaining/120f:0.0}s" :
                b.CrossingCooldown > 0 ? $"冷却 {b.CrossingCooldown/120f:0.0}s" :
                b.Mp < 12 ? "需要 12 蓝" : "方向 + 连按三次";
            Card(760,221,Key(Updraft)+"  借风印",wind,Jade,b.WindTicks>0 ? b.WindTicks/(float)BattleSimulation.WindLife :
                1-b.WindCooldown/(float)BattleSimulation.WindRest);
            if (b.Summon != null)
            {
                int wait = b.Summon.BlinkCooldown;
                Card(989,257,Key(Traverse)+"  星隙移",wait > 0 ? $"冷却 {wait/120f:0.0}s" : "方向 + 瞬移",
                    Gold,1-wait/(float)SummonPact.BlinkRest);
                return;
            }
            Card(989,257,Key(Traverse)+"  折霞三渡",cut,Gold,b.LinkRemaining>0 ? b.LinkRemaining/(float)BattleSimulation.LinkTicks :
                b.Traversing ? (float)b.CrossingTick/b.CrossingLength : 1-b.CrossingCooldown/(float)BattleSimulation.CrossingRest);

            void Card(int x, int w, string name, string status, Color tint, float ratio)
            {
                GUI.color = new Color32(51,51,76,245);
                GUI.DrawTexture(new Rect(x,22,w,54), Texture2D.whiteTexture);
                GUI.color = tint;
                GUI.DrawTexture(new Rect(x,73,w*ratio,3), Texture2D.whiteTexture);
                GUI.color = Color.white;
                windCaption.normal.textColor = tint;
                Label(x+8,22,w-16,name,windCaption,25);
                windCaption.normal.textColor = Ivory;
                Label(x+8,47,w-16,status,windCaption,24);
            }
        }
    }
}
