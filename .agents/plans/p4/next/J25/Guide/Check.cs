using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

internal static class GuideCheck
{
    static int rows;
    static StreamWriter output;
    static void Require(bool ok, string message) { if (!ok) throw new Exception(message); }
    static void Main()
    {
        var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        using (output = File.CreateText("lessons.tsv"))
        {
            output.WriteLine("job\tkeys\tscope\ttext");
            foreach (string job in new[] { "summoner", "swordsman" })
                Test(new Campaign(config, Path.GetFullPath(job + "-private.json"), job));
        }
        Console.WriteLine($"PASS: {rows} tips, both jobs, default/remap/unbound, four chapters + trial, codex, defeat, skill gates and swaps");
    }

    static void Test(Campaign game)
    {
        bool caster = game.P.classId == "summoner";
        var config = game.Service.Catalog.Config;
        var book = new CodexBook(config);
        Require(book.Entries.Length == 12 && book.Chapters.All(c => c.Length == 4), "codex coverage");
        var forbidden = caster ? new[] { "破势", "追斩", "回风守", "精挡", "普攻", "旋风", "招架", "天落", "刃风" }
            : new[] { "手击", "截令", "护阵", "追令", "铃鸮", "火狐", "齐驱", "回哨", "落羽", "镇场" };
        var names = caster ? new[] { "齐驱", "回哨", "落羽", "镇场" } : new[] { "旋风", "招架", "天落", "刃风" };
        Require(game.SkillChoices.Select(c => c.level).SequenceEqual(new[] { 14,22,32,44 }) &&
            game.SkillChoices.Select(c => c.skill.name).SequenceEqual(names), "wrong projected gates");
        var keys = InputProfile.CreateDefault();
        var tips = new JourneyTips(game.P.classId, keys);
        void Bind(InputActionId action, InputKey key) => Require(keys.Assign(action,key,
            BindingConflictResolution.Overwrite).Changed, "binding " + action);
        foreach (var mode in new[] { "default", "remap", "unbound", "long" })
        {
            if (mode == "remap")
            {
                Bind(BasicAttack,InputKey.J); Bind(Chase,InputKey.K); Bind(Break,InputKey.L);
                Bind(Guard,InputKey.I); Bind(Interact,InputKey.O); Bind(Jump,InputKey.Space);
                Bind(SkillSlotF,InputKey.B); Bind(SkillSlotG,InputKey.N); Bind(SkillSlotH,InputKey.P);
            }
            if (mode == "unbound")
            {
                Bind(QuickSave,InputKey.L); Bind(QuickSave,InputKey.I); Bind(QuickSave,InputKey.O);
                Bind(QuickSave,InputKey.P);
            }
            if (mode == "long")
            {
                Bind(BasicAttack,InputKey.PageDown); Bind(Chase,InputKey.LeftAlt); Bind(Break,InputKey.LeftShift);
                Bind(Guard,InputKey.LeftControl); Bind(Interact,InputKey.RightControl); Bind(Jump,InputKey.PageUp);
                Bind(SkillSlotF,InputKey.RightShift); Bind(SkillSlotG,InputKey.RightAlt); Bind(SkillSlotH,InputKey.Enter);
            }
            void Record(string scope, string text)
            {
                Require(!string.IsNullOrEmpty(text) && !forbidden.Any(text.Contains), scope + ": " + text);
                if (!scope.StartsWith("slot")) Require(!names.Any(text.Contains), "requires optional skill " + text);
                else Require(text.Sum(c => c > 127 ? 1d : .65d) <= 23.5, "long slot hint: " + text);
                output.WriteLine($"{game.P.classId}\t{mode}\t{scope}\t{text}");
                ++rows;
            }
            string stop = mode == "unbound" ? "需绑键" : (mode == "default" ? "S " : mode == "long" ? "左Shift " : "L ") + (caster ? "铃鸮截令" : "破势");
            string counter = mode == "unbound" ? "需绑键" : caster ? mode == "default" ? "Z 护阵精拦" : "O 护阵精拦"
                : mode == "default" ? "D 精挡" : "I 精挡";
            if (mode == "long") counter = caster ? "右Ctrl 护阵精拦" : "左Ctrl 精挡";
            for (int i = 0; i <= 4; ++i) Record("boss-"+i, tips.Boss(i));
            Require(tips.Boss(1).Contains(counter) && tips.Boss(3).Contains(stop) && tips.Boss(4).Contains(stop), "wrong chapter binding");
            foreach (var room in config.chapterRooms.Where(c => !c.nodeId.EndsWith("-04")))
                Record(room.nodeId, tips.Room(room.nodeId));
            foreach (var move in book.Entries.SelectMany(e => e.Phases).SelectMany(p => p))
            {
                var response = move.Advice(tips);
                Record("codex-"+move.Name, move.Tell+response);
                if (move.Name == "铜轨泄压") Require(response.Contains(counter), response);
                if (move.Name == "漏刻汲能") Require(response.Contains(stop), response);
            }
            var battle = new BattleSimulation(config);
            battle.StartEncounter("C2-04", "C2-A");
            if (caster) battle.EnableSummoner();
            var report = new BattleReport();
            report.Bind(battle);
            foreach (string attack in config.enemyAttacks.Select(a => a.id).Concat(new[]{"mine_vent","court_echo","other"}))
            {
                report.Read(new CombatEvent(CombatEventType.PlayerHurt, detail:attack));
                var advice = report.Advice(tips);
                Record("defeat-"+attack, advice);
                if (attack == "mine_vent" || attack == "court_arc") Require(advice.Contains(counter), advice);
                if (attack == "court_drain" || attack == "mine_cart") Require(advice.Contains(stop), advice);
            }
            battle.RetryRoom(); report.Bind(battle);
            Require(report.LastAttack == null && report.HitsTaken == 0, "retry leaked previous hit");
            foreach (var route in new[] { "C3-A", "C3-B" })
            {
                battle.StartEncounter("C3-04",route); report.Bind(battle);
                report.Read(new CombatEvent(CombatEventType.PlayerHurt,detail:"rift_reflux"));
                string advice = report.Advice(tips);
                Require(advice.Contains(route == "C3-A" ? "上方绿岸" : "下方绿岸"), advice);
                Record("bank-" + route,advice);
            }
            var full = game.P.Clone();
            full.level = 50;
            var factory = new CombatBuildFactory(game.Service.Catalog);
            foreach (var (skill,level) in game.SkillChoices)
            {
                var p = game.P.Clone();
                full.unlockedSkills.Add(skill.id);
                p.level = level;
                string Hint() => tips.Lesson(skill,level,p.skillLoadout,factory.Create(p));
                Require(Hint().Contains("未学会"),"level alone unlocked a skill");
                p.unlockedSkills.Add(skill.id); p.level--;
                Require(Hint().Contains("未学会"),"early grant bypassed gate");
                Record("slot-before-" + level,Hint());
                ++p.level;
                Require(Hint().Contains("选槽装配"),"missing loadout prompt");
                Record("slot-empty-"+level,Hint());
                foreach (var slot in Campaign.Slots)
                {
                    Require(SkillLoadout.Empty.Change(slot,null,skill.id,factory.Create(p),out var changed) == null, "slot failed");
                    p.skillLoadout = changed;
                    string hint = Hint();
                    string expected = keys.GetKey(slot) == InputKey.None ? "设置绑定" : InputKeyCatalog.DisplayName(keys.GetKey(slot))+" "+skill.name;
                    Require(hint.Contains(expected), "wrong slot: "+hint);
                    if (caster && mode == "remap" && level != 22)
                        Require(hint.Contains(level == 14 ? "K 召火狐" : level == 32 ? "L 召铃鸮" : "I 召矿甲犰"), hint);
                    Record("slot-"+slot,hint);
                }
            }
            var built = factory.Create(full);
            var slots = SkillLoadout.Empty;
            var choices = game.SkillChoices;
            for (int i=0; i<4; ++i)
            {
                Require(slots.Change(Campaign.Slots[i%3], i<3 ? null : choices[0].skill.id, choices[i].skill.id,
                    built, out var next) == null, "swap");
                slots = next;
            }
            Require(tips.Lesson(choices[0].skill,14,slots,built).Contains("选槽装配"), "old slot leaked");
            string replaced = tips.Lesson(choices[3].skill,44,slots,built);
            Require(replaced.StartsWith(InputKeyCatalog.DisplayName(keys.GetKey(SkillSlotF))+" "+names[3]), replaced);
            Record("slot-replaced", replaced);
        }
    }
}
