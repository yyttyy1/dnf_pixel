using System;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.SummonTactics;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        int guideSkillPage;

        string SkillNote(string id) => id switch {
            SwordForms.Lift => "贴身挑起小怪。霸体不浮空，打断蓄力请用破势。",
            SwordForms.Arc => "朝前挥弧，把小怪推离。出手后不追身。",
            "swordsman_whirlwind" => "站到敌群中间，前后双扫。",
            "swordsman_parry" => $"用 {Key(Guard)} 正面精挡后反击。",
            "swordsman_skyfall" => "面向目标，趁敌人收招时重击。",
            "swordsman_edge_storm" => "对准前方，等弱点暴露再出招。",
            "summoner_drive" => $"用 {Key(Chase)} 召火狐，再令它横扫身边的敌人。",
            "summoner_recall" => "有伙伴时召回，强化三秒内的下一令。会取消待收的折返令。",
            "summoner_feather" => $"用 {Key(Break)} 召铃鸮，锁定前方最远敌人的脚下。",
            "summoner_shelter" => $"用 {Key(Guard)} 召矿甲犰，发令后三秒内受伤减半。",
            OrderState.Arc => $"用 {Key(Chase)} 召火狐。冲出后换位，一秒内再按同槽收回，不再扣蓝。",
            OrderState.Wall => $"用 {Key(Guard)} 召矿甲犰。冲撞后站在垒后，挡一次正面普通飞弹。",
            _ => "站在地面施放。"
        };

        string UseSlot(int owner)
        {
            var action = Campaign.Slots[owner];
            return keys.Profile.GetKey(action) == InputKey.None ? "请先到设置绑定此槽" : $"按 {Key(action)} 施放";
        }

        void Skills()
        {
            var book = game.Book;
            var config = game.Service.Catalog.Config;
            string Name(string id) => id == null ? "空槽" : config.Skill(id).name;
            string slotKey = Key(Campaign.Slots[book.Slot]);
            Panel(48,120,1180,480);
            if (book.Reviewing)
            {
                Label(82,152,1070,book.Study ? "补学并装配" : book.Next == null ? "卸下技能" : "确认装配",title,52);
                Label(82,227,1070,$"第 {book.Slot + 1} 槽   {slotKey}      {Name(book.Previous)}   →   {Name(book.Next)}");
                if (book.Next != null) Label(82,293,1070,$"{UseSlot(book.Slot)} · {SkillNote(book.Next)}",small,62);
                Label(82,371,1070,book.Study ? "确认后同时学会这招并保存槽位。取消则保留原配。" :
                    "只替换所选槽。已学会的招式可以随时回镇换回。",small);
                if (Button(82,492,245,Key(Interact)+"  确认保存",true)) { book.Confirm(); return; }
                if (Button(350,492,245,Key(Pause)+"  取消")) book.Cancel();
                return;
            }
            if (Button(74,133,120,"返回")) { tab = page = 0; return; }
            Label(214,134,311,"技能学习与装配",title,48);
            Label(532,135,668,$"{(game.Summoner ? "召唤师" : "剑士")} Lv.{game.P.level}    到级自动学会，六选三。装配后在地面按槽键施放。",small,46);
            var build = game.Service.CreateBuild();
            var equipped = game.P.skillLoadout.Snapshot(build);
            for (int i = 0; i < Campaign.Slots.Length; ++i)
                if (Button(74+i*304,193,291,$"{i + 1}    {Key(Campaign.Slots[i])}    {Name(equipped[i])}",book.Slot == i))
                { book.Select(i); return; }
            if (equipped[book.Slot] != null && Button(987,193,213,"卸下此槽")) { book.Review(-1); return; }

            int start = book.Page * SkillPage.Rows;
            for (int i = start; i < Math.Min(start + SkillPage.Rows,game.SkillChoices.Length); ++i)
            {
                var (skill, level) = game.SkillChoices[i];
                int y = 255 + (i - start) * 74;
                int owner = Array.IndexOf(equipped,skill.id);
                bool study = SkillBook.CanStudy(game.P,config,skill.id);
                if (i == book.Cursor) TrialLine(74,y+3,4,59,Gold);
                Label(90,y,257,$"Lv.{level}    {skill.name}",body,32);
                Label(353,y,292,$"耗蓝 {skill.mp:0}    基础冷却 {skill.cooldown:0.##} 秒",small,32);
                string status = owner >= 0 ? $"已装第 {owner+1} 槽 · {UseSlot(owner)}" : study ? "已达等级 · 可补学" :
                    build.HasUnlockedSkill(skill.id) ? "已学未装" : game.P.level < level ? $"等级不足 · 差 {level-game.P.level} 级" : "未学会 · 无补学资格";
                Label(650,y,327,status,small,32);
                Label(90,y+32,871,SkillNote(skill.id),small,31);
                if (owner >= 0 && owner != book.Slot)
                    Label(987,y+7,213,"换槽前先卸下",small,50);
                else if (!study && !build.HasUnlockedSkill(skill.id)) Label(987,y+7,213,"未解锁",small,50);
                else if (Button(987,y+7,213,owner >= 0 ? "卸下" : study ? "补学并装配" : "装到所选槽",i == book.Cursor))
                { book.Review(i); return; }
            }
            TrialLine(74,478,1126,1,Gold);
            Label(74,492,713,$"{Key(MoveLeft)} / {Key(MoveRight)} 选槽    {Key(MoveUp)} / {Key(MoveDown)} 选招    {Key(Interact)} 查看变更",small,48);
            if (Button(811,492,131,"上一页")) { book.Turn(-1); return; }
            Label(969,493,78,$"{book.Page+1} / {book.Pages}",body,48);
            if (Button(1060,492,140,"下一页")) { book.Turn(1); return; }
            Label(74,547,1126,game.Summoner ? "章节、回响可用手令。单人试炼不开放这三个槽。长按召唤键续约。" :
                "章节、回响可用。单人试炼仅留痕开核时可用挑星、远岫。护送时也能用回风守。",small,40);
        }

        void GuideSkills(JourneyTips tips)
        {
            var book = game.Book;
            if (guideSkillPage >= book.Pages) guideSkillPage = 0;
            Label(24,244,244,$"道场 · 章节技能   {guideSkillPage+1}/{book.Pages}",guideTip,36);
            if (GuideButton(277,244,148,"翻页",false,35) && book.Pages > 1) guideSkillPage = (guideSkillPage+1)%book.Pages;
            var build = game.Service.CreateBuild();
            int start = guideSkillPage * SkillPage.Rows;
            for (int i = start; i < Math.Min(start + SkillPage.Rows, game.SkillChoices.Length); ++i)
            {
                var (skill, level) = game.SkillChoices[i];
                string text = SkillBook.CanStudy(game.P, game.Service.Catalog.Config, skill.id) ?
                    skill.name + " · 可在道场补学并装配" : tips.Lesson(skill,level,game.P.skillLoadout,build);
                Label(24,282 + (i-start)*52,406,text,guideTip,51);
            }
        }
    }
}
