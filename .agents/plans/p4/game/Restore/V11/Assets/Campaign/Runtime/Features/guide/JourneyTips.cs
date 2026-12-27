using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    // Resolve on display: a cached codex entry can outlive a key change or a new loadout.
    internal readonly struct JourneyTips
    {
        readonly InputProfile keys;
        internal readonly bool Summoner;

        internal JourneyTips(string classId, InputProfile keys)
        {
            Summoner = classId == CharacterClassCatalog.Summoner;
            this.keys = keys;
        }

        internal string Use(InputActionId action, string name)
        {
            var key = keys.GetKey(action);
            return key == InputKey.None ? name + "（需绑键）" : InputKeyCatalog.DisplayName(key) + " " + name;
        }

        internal string Strike => Use(BasicAttack, Summoner ? "手击" : "普攻");
        internal string Stop => Use(Break, Summoner ? "铃鸮截令" : "破势");
        internal string Block => Summoner ? Use(Interact, "护阵") : Use(Guard, "回风守");
        internal string Counter => Summoner ? Use(Interact, "护阵精拦") : Use(Guard, "精挡");
        internal string Leap => Use(Jump, "跳跃");
        internal string Follow => Summoner ? Use(Chase, "召火狐，再按同键追令") : Use(Chase, "追斩");

        internal string Room(string node) => node switch {
            "C1-01" => $"北坡查残灯，西南木牌回镇。白石旁 {Use(Interact, "接战")}，上下让开冲锋后用 {Strike}。",
            "C1-02" => $"斜走避开两个落点，靠近投手后用 {Strike} 回蓝。",
            "C1-03" => $"先让开落石圈，面向冲锋线，用 {Stop} 截停蓄力。",
            "C2-01" => $"车盾横冲蓄力时用 {Stop}，或换轨绕背用 {Strike}。",
            "C2-02" => $"从上下侧道绕到运石手旁，躲开落点后用 {Strike}。",
            "C2-03" => $"引双盾冲向同一轨，换轨切后排。面向投手用 {Strike}。",
            "C3-01" => $"水圈出现就对准桩用 {Stop}。冷却时先出圈。",
            "C3-02" => $"上下让开槌线，贴桩用 {Strike} 回蓝。留 {Stop} 断汲能。",
            "C3-03" => $"双桩蓄力时用 {Stop} 截一个，退上绿岸等水退，别站在槌线上。",
            "C4-01" => $"看脚下找真身。正面持镜时绕背，或等收镜后用 {Strike}。",
            "C4-02" => $"对准书写者，用 {Stop} 打断。墙成形就走亮口，或用 {Strike} 破墙。",
            "C4-03" => $"避开假影，先用 {Stop} 截书写。移到真身背后用 {Strike} 回蓝。",
            _ => null
        };

        internal string Boss(int chapter) => chapter switch {
            0 => $"半血后对齐金铃，锁红再上下闪。撞铃倒地后贴近用 {Strike}，接 {Follow}。",
            1 => $"引锤砸铜栓，锁定后换轨。泄压时离开热轨，或在热轨用 {Leap} 或正面 {Counter} 反震。",
            2 => $"绕背站黄框引回流反噬。潮印盖住司闸，锁红后离圈。反噬时贴近用 {Strike}。",
            3 => $"绕背避弧刃，用 {Stop} 断汲能。穿亮口，亲自踩青盘逆转回刻，开核用 {Strike}。",
            _ => $"起拍、错拍等开窗用 {Strike} 两次。倒流用 {Strike} 或 {Block} 回蓝，接 {Stop}。折线、返照换线追第二镜；留痕贴核连打。"
        };

        // The build filters rewards by profession, level and learned IDs. Only a resolved
        // slot is playable; an unlocked fourth choice does not replace a previous one.
        internal string Lesson(SkillDefinition skill, int level, SkillLoadout slots, CombatBuild build)
        {
            if (!build.HasUnlockedSkill(skill.id)) return $"Lv.{level}   {skill.name}  ·  未学会";
            foreach (var slot in Campaign.Slots)
            {
                if (slots.Resolve(slot, build) != skill.id) continue;
                if (keys.GetKey(slot) == InputKey.None) return skill.name + "  ·  请到设置绑定技能槽";
                string how = skill.id switch {
                    "summoner_drive" => "先" + Use(Chase, "召火狐") + "，前后扫",
                    "summoner_recall" => "召回伙伴，3秒内再发令",
                    "summoner_feather" => "先" + Use(Break, "召铃鸮") + "，锁前方远敌",
                    "summoner_shelter" => "先" + Use(Guard, "召矿甲犰") + "，减伤3秒",
                    SwordForms.Lift => "近身截击，霸体不浮空",
                    SwordForms.Arc => "对准前方，推离小怪",
                    "swordsman_whirlwind" => "站到敌群中间，前后双扫",
                    "swordsman_parry" => Use(Guard, "正面精挡后反击"),
                    "swordsman_skyfall" => "对准前方，趁收招重击",
                    "swordsman_edge_storm" => "面朝核心，开核后出招",
                    _ => "地面施放"
                };
                return Use(slot, skill.name) + "：" + how;
            }
            return skill.name + "  ·  已学，去道场选槽装配";
        }
    }
}
