using DnfPixel.Combat;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        void SummonBar(SummonPact s)
        {
            Panel(22,624,1236,89);
            string Status(int slot, int cd, string order, string cost)
            {
                int life = s.Life(slot);
                if (life == 0) return cd > 0 ? $"冷却 {cd/120f:0.0}秒" : "召唤 " + cost;
                if (life <= SummonPact.Renewal) return $"剩 {life/120f:0.0}秒 · 长按续约";
                return $"{life/120f:0.0}秒 · " + (cd > 0 ? $"冷却 {cd/120f:0.0}" : order);
            }
            Label(42,626,390,Key(Chase)+" 火狐  "+Status(0,s.FoxCooldown,"追令 20蓝","32蓝"),small,28);
            Label(436,626,393,Key(Break)+" 铃鸮  "+Status(1,s.OwlCooldown,"截令 25蓝","并截令 25蓝"),small,28);
            Label(838,626,398,Key(Guard)+" 矿甲犰  "+Status(2,s.StoneCooldown,"冲撞","22蓝"),small,28);
            for (int i = 0; i < Campaign.Slots.Length; ++i)
            {
                var id = game.Battle.SummonSlot(i);
                int k = SummonPact.ChoiceSlot(id);
                string text = "空槽";
                if (k >= 0)
                {
                    float cd = game.Battle.GetSkillCooldownMs(id) / 1000;
                    int active = k == 1 ? s.Recall : k == 2 ? s.Feather : k == 3 ? s.Shelter : 0;
                    string hint = game.Battle.GetSkillAvailability(id) switch {
                        SkillAvailability.NeedsPartner => k == 0 ? "需火狐" : k == 2 ? "需铃鸮" : k == 3 ? "需矿甲犰" : "需伙伴",
                        SkillAvailability.NeedsTarget => "面向目标",
                        SkillAvailability.LowMp => "蓝量不足",
                        SkillAvailability.Busy => "稍候",
                        _ => ""
                    };
                    text = SummonPact.ChoiceName(k) + "  " + (cd > 0 ?
                        (active > 0 ? $"生效 {active/120f:0.0}  " : "") + $"冷却 {cd:0.0}秒" :
                        $"{SummonPact.ChoiceCost(k)}蓝  {hint}");
                }
                Label(42 + 398*i,654,394,Key(Campaign.Slots[i])+" "+text,small,28);
            }
            string ward = s.Ward > 0 ? "护阵中" : s.WardCooldown > 0 ? $"护阵 {s.WardCooldown/120f:0.0}秒" : "护阵";
            if (game.ClockFight && game.First.BellAvailable)
                foreach (var e in game.Battle.Enemies)
                    if (e.IsAlive && e.Definition.kind == "boss" && e.CurrentAttack != null && (e.IsAttacking || e.IsWarning))
                        ward = "敲钟优先";
            string attack = s.Bond == 100 && s.Active > 0 ? "点按手击 · 长按 0.3秒合击" : "手击回蓝";
            Label(42,682,485,$"{Key(BasicAttack)} {attack}    共鸣 {s.Bond}",small,28);
            Label(540,682,305,$"{Key(Interact)} {ward}    {Key(Jump)} 跳跃",small,28);
            Label(850,682,392,s.Hint ?? (Key(Pause)+" 暂停"),small,28);
        }
    }
}
