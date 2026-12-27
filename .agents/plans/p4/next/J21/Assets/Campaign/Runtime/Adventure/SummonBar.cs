using DnfPixel.Combat;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        void SummonBar(SummonPact s)
        {
            Panel(22,634,1236,79);
            string Status(int slot, int cd, string order, string cost)
            {
                int life = s.Life(slot);
                if (life == 0) return cd > 0 ? $"冷却 {cd/120f:0.0}秒" : "召唤 " + cost;
                if (life <= SummonPact.Renewal) return $"剩 {life/120f:0.0}秒 · 长按续约";
                return $"{life/120f:0.0}秒 · " + (cd > 0 ? $"冷却 {cd/120f:0.0}" : order);
            }
            Label(42,637,390,Key(Chase)+" 火狐  "+Status(0,s.FoxCooldown,"追令 20蓝","32蓝"),small,33);
            Label(436,637,393,Key(Break)+" 铃鸮  "+Status(1,s.OwlCooldown,"截令 25蓝","并截令 25蓝"),small,33);
            Label(838,637,398,Key(Guard)+" 矿甲犰  "+Status(2,s.StoneCooldown,"冲撞","22蓝"),small,33);
            string ward = s.Ward > 0 ? "护阵中" : s.WardCooldown > 0 ? $"护阵 {s.WardCooldown/120f:0.0}秒" : "护阵";
            if (game.ClockFight && game.First.BellAvailable)
                foreach (var e in game.Battle.Enemies)
                    if (e.IsAlive && e.Definition.kind == "boss" && e.CurrentAttack != null && (e.IsAttacking || e.IsWarning))
                        ward = "敲钟优先";
            string attack = s.Bond == 100 && s.Active > 0 ? "点按手击 · 长按 0.3秒合击" : "手击回蓝";
            Label(42,672,485,$"{Key(BasicAttack)} {attack}    共鸣 {s.Bond}",small,36);
            Label(540,672,305,$"{Key(Interact)} {ward}    {Key(Jump)} 跳跃",small,36);
            Label(850,672,392,s.Hint ?? (Key(Pause)+" 暂停"),small,36);
        }
    }
}
