using System;
using DnfPixel.Combat;
using DnfPixel.Input;
using Hart = DnfPixel.Combat.Tidehart;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        string HartStatus => game.P.level < Hart.Level ? $"还差 {Hart.Level-game.P.level} 级" :
            keys.Profile.GetKey(InputActionId.Tidehart) == InputKey.None ? "已解锁 · 请绑定" : $"已解锁 · 按 {Key(InputActionId.Tidehart)}";

        string ChapterNote(string id)
        {
            if (game.Summoner)
                for (int pet = 0; pet < 3; ++pet)
                    if (PetVariantBook.Skill(pet) == id && game.Chorus.Selected(pet))
                        return $"章节 · {PetVariantBook.Name(pet)}   {PetVariantBook.Hint(pet)}";
            return SkillNote(id);
        }

        void ChorusBook()
        {
            var page = game.Chorus;
            var build = game.Service.CreateBuild();
            var slots = game.P.skillLoadout.Snapshot(build);
            var cfg = game.Service.Catalog.Config;
            if (Button(74,133,164,"返回技能页")) { page.Close(); return; }
            Label(266,133,200,"契灵合奏",title,50);
            Label(470,133,733,"仅单人章节生效。回响、试炼、远征和练习不开放合奏与变招。",small,50);
            TrialLine(74,190,1126,1,Gold);
            Portrait(-1,85,207);
            Label(162,198,320,$"引潮鹿   /   Lv.{Hart.Level}",body,37);
            Label(482,198,492,$"{HartStatus}    {Hart.EffectiveCost} 蓝 · 冷却 {Hart.CooldownTicks/120f:0.##} 秒",small,37);
            string cost = Hart.EffectiveCost == 0 ? "不耗蓝" : "只扣一次蓝";
            Label(162,236,811,$"有伙伴时按键留岸，移开 {Hart.MinSpan}–{Hart.MaxSpan} 像素，{Hart.DelayTicks/120f:0.##} 秒后再按踏浪。{Hart.WindowTicks/120f:0.##} 秒退潮，{cost}。",small,35);
            if (Button(991,209,209,"设置合奏键",page.Row == 0)) { page.Pick(0); return; }
            TrialLine(74,282,1126,1,Gold);
            for (int pet=0; pet<3; ++pet)
            {
                int y=290 + pet*76;
                var id = PetVariantBook.Skill(pet);
                var action = pet == 0 ? Chase : pet == 1 ? Break : Guard;
                var name = pet == 0 ? "火狐" : pet == 1 ? "铃鸮" : "矿甲犰";
                var slot = Array.IndexOf(slots, id);
                bool chosen = page.Selected(pet);
                string status = slot >= 0 ? Key(Campaign.Slots[slot]) + (chosen ? " · 变招" : " · 原招") :
                    build.HasUnlockedSkill(id) ? "请先装配" : "请先学习";
                Portrait(pet,85,y+2);
                Label(162,y,472,$"{name}   /   {cfg.Skill(id).name}  →  {PetVariantBook.Name(pet)}",body,34);
                Label(641,y,334,$"{Key(action)} 召唤     {status}",small,34);
                Label(162,y+34,820,PetVariantBook.Hint(pet),small,34);
                if (Button(991,y+8,209,slot < 0 ? "去装配" : chosen ? "恢复原招" : "启用变招",page.Row == pet+1))
                { page.Pick(pet+1); return; }
            }
            TrialLine(74,520,1126,1,Gold);
            Label(74,535,1126,$"{Key(MoveUp)} / {Key(MoveDown)} 选择    {Key(Interact)} 确认    {Key(Pause)} 返回      变招沿用原槽与消耗，卸下或退出游戏后恢复原招。",small,47);
        }

        static string Seconds(int ticks) => $"{Math.Ceiling(ticks/12d)/10:0.0}秒";

        string HartPrompt(SummonPact pact)
        {
            var battle = game.Battle;
            var tide = battle.Tide;
            if (!game.Chorus.Chapter) return "仅单人章节可用 · 变招也已停用";
            if (!tide.Enabled) return $"Lv.{Hart.Level} 解锁";
            if (keys.Profile.GetKey(InputActionId.Tidehart) == InputKey.None) return "暂停 → 游戏设置 → 按键设置 · 绑定引潮鹿";
            if (tide.Waiting)
            {
                string next = tide.Age < Hart.DelayTicks ? "换位，稍候再按" :
                    tide.PreviewValid(battle.X,battle.Y) ? "再按踏浪" : $"移开 {Hart.MinSpan}–{Hart.MaxSpan}";
                return $"{next} · 余 {Seconds(Hart.WindowTicks-tide.Age)}";
            }
            if (tide.EchoPending) return "踏浪 · 等待窄线回响";
            if (tide.Cooldown > 0) return $"冷却 {Seconds(tide.Cooldown)}";
            if (pact.Active == 0) return "先召一位伙伴";
            return battle.Mp < Hart.EffectiveCost ? $"蓝量不足 · 需 {Hart.EffectiveCost}" : $"按一次留岸 · {Hart.EffectiveCost} 蓝";
        }

        void ChorusBar(SummonPact pact)
        {
            var tide = game.Battle.Tide;
            Label(42,598,702,$"引潮鹿   {Key(InputActionId.Tidehart)}    {HartPrompt(pact)}",small,28);
            if (tide.Enabled && tide.Hint.Length != 0)
                Label(752,598,481,tide.Hint,small,28);
        }

        string VariantLabel(string id, string original, string status)
        {
            var battle = game.Battle;
            for (int i=0; i<3; ++i)
            {
                if ((battle.PetVariants & (1 << i)) == 0 || PetVariantBook.Skill(i) != id) continue;
                var cue = battle.PetCue(i);
                if (cue.Active)
                {
                    string act = i == 0 ? "纵移出轨" : i == 1 ? (cue.Locked ? "落点已锁" : "再按移灯") :
                        cue.Locked ? "缺口已锁" : "离开旧印";
                    int end = i == 0 || cue.Locked ? cue.Delay : i == 1 ? PetVariantBook.LatchLock : PetVariantBook.GapLock;
                    status = act + " " + Seconds(end-cue.Age);
                }
                return PetVariantBook.Name(i) + "  " + status;
            }
            return original + "  " + status;
        }
    }
}
