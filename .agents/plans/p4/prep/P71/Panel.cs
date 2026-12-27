using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Windows.Forms;

namespace DnfPixel.P71
{
    // Offline shell only. Build the Runtime files without this shell for the game.
    sealed class DeskPanel : Form
    {
        static readonly Color Ink = Hex(0x151c2a), Slate = Hex(0x232e40), Soft = Hex(0x334258),
            Paper = Hex(0xf8f1db), Gold = Hex(0xf4be75), Mint = Hex(0x84dfc8), Faded = Hex(0xb4c2d7);
        static Color Hex(int rgb) => Color.FromArgb(rgb >> 16, rgb >> 8 & 255, rgb & 255);
        readonly List<Control> body = new();
        readonly Font title = new Font("Microsoft YaHei UI", 23, FontStyle.Bold, GraphicsUnit.Pixel);
        readonly Font strong = new Font("Microsoft YaHei UI", 16, FontStyle.Bold, GraphicsUnit.Pixel);
        readonly Font small = new Font("Microsoft YaHei UI", 15, GraphicsUnit.Pixel);
        readonly string[][] segments = File.ReadLines("P29/segments.csv").Skip(1).Select(line => line.Split(',')).ToArray();
        readonly StoneDesk[] practice = { StoneDesk.Rehearse("swordsman"), StoneDesk.Rehearse("summoner") };
        readonly StoneDesk[] inspect = { StoneDesk.Inspect("swordsman"), StoneDesk.Inspect("summoner") };
        readonly string[][] names = {
            new[] { "岚纹  ·  迎风", "岚纹  ·  回旋", "灯纹  ·  余焰", "钟纹  ·  清音", "岚纹  ·  迎风" },
            new[] { "月纹  ·  初弦", "月纹  ·  满弦", "星纹  ·  微光", "霜纹  ·  凝露", "月纹  ·  初弦" }
        };
        int job, selected, target, example;
        bool samples, clear;
        string notice;
        internal StoneDesk Desk => (samples ? practice : inspect)[job];
        internal string Notice => notice;

        internal DeskPanel()
        {
            Text = "暮铃镇  /  护石工坊    ·    离线预览";
            ClientSize = new Size(960, 610);
            AutoScaleMode = AutoScaleMode.None;
            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            BackColor = Ink;
            DoubleBuffered = true;
            DrawPage();
        }

        protected override void Dispose(bool disposing)
        {
            base.Dispose(disposing);
            if (disposing) { title.Dispose(); strong.Dispose(); small.Dispose(); }
        }

        void TextAt(string text, int x, int y, int w, int h, Color color, Font font = null, Color? bg = null)
        {
            body.Add(new Label { Text = text, Bounds = new Rectangle(x, y, w, h), ForeColor = color,
                BackColor = bg ?? Ink, Font = font ?? small, TextAlign = ContentAlignment.MiddleLeft, UseMnemonic = false });
        }

        void Key(string id, string caption, int x, int y, int w, int h, Action run, bool lit = false, bool allowed = true)
        {
            if (!allowed)
            {
                // Disabled native buttons use a system color intended for light backgrounds.
                body.Add(new Label { Name = id, Bounds = new Rectangle(x, y, w, h), Text = caption,
                    Font = small, TextAlign = ContentAlignment.MiddleCenter, ForeColor = Faded, BackColor = Slate });
                return;
            }
            var b = new Button { Name = id, Text = caption, Bounds = new Rectangle(x, y, w, h),
                FlatStyle = FlatStyle.Flat, BackColor = lit ? Mint : Slate, ForeColor = lit ? Ink : Paper,
                Font = lit ? strong : small, Cursor = Cursors.Hand, UseMnemonic = false };
            b.FlatAppearance.BorderColor = lit ? Mint : Soft;
            b.FlatAppearance.MouseOverBackColor = lit ? Gold : Soft;
            b.Click += (_, _) => {
                notice = null;
                run();
                DrawPage();
                Controls[id]?.Focus();
            };
            body.Add(b);
        }

        void Change(int index, bool mock)
        {
            job = index;
            samples = mock;
            selected = target = example = 0;
            clear = false;
        }

        static string Explain(string code) => code switch {
            "incompatible" or "pool_closed" => "该职业的正式护石池尚未开放。",
            "locked" => "战中已封存两套预设，返镇后可改配或转换。",
            "acting" => "请先收招，再切换预设。",
            "cooldown" => "切换尚在冷却。",
            "same_skill" => "同一技能只能装一枚，换一组纹样试试。",
            "duplicate" => "这枚已装在同一预设。",
            "unchanged" => "当前配置没有变化。",
            "equipped" => "已装备，请先卸下。",
            "referenced" => "备用预设仍在使用。",
            "no_sand" => "护石砂不足。",
            "missing" => "当前库存没有这枚护石。",
            "level" => "至少需要 44 级。",
            "unlearned" => "尚未学会刃风。",
            "unbound" => "刃风还没有装入技能栏。",
            "proposal_only" => "仅有形态提案，尚未开放。",
            "town" => "请先模拟进本。",
            _ => "条件不符，已保留原配置。"
        };

        void Tell(string code, string success) => notice = code == "ok" ? success : Explain(code);

        void DrawPage()
        {
            SuspendLayout();
            foreach (var old in body) old.Dispose();
            body.Clear();
            TextAt("暮铃镇    /    护石工坊", 24, 13, 350, 38, Paper, title);
            TextAt(samples ? "虚构样品  ·  只在本窗口内演练" : "只读图鉴  ·  正式护石池未开放", 24, 54, 420, 26, Gold);
            Key("sword", "剑士", 456, 24, 90, 40, () => Change(0, samples), job == 0);
            Key("summon", "召唤师", 550, 24, 94, 40, () => Change(1, samples), job == 1);
            Key("inspect", "查看兼容", 678, 24, 125, 40, () => Change(job, false), !samples);
            Key("practice", "样品试配", 807, 24, 129, 40, () => Change(job, true), samples);
            if (samples) Inventory(); else Catalog();
            Rows();
            if (samples) Room(); else Proposal();
            string hint = samples ? (clear ? "点选要卸下的槽位。" : "先选左侧样品，再点槽位装入或替换。两套预设可共用一枚样品。")
                                  : "查看条件不会取得护石。要体验配装和切换，请选择右上方「样品试配」。";
            TextAt("   " + (notice ?? hint), 24, 548, 912, 42, notice == null ? Faded : Gold, small, Slate);
            Controls.AddRange(body.ToArray());
            ResumeLayout(false);
        }

        void Rows()
        {
            TextAt("三槽预设", 382, 98, 150, 30, Paper, strong);
            TextAt(!samples ? "未开放    /    三槽皆空" : Desk.Locked ? "战斗中    /    配置锁定" : "镇内    /    可自由试配", 716, 98, 220, 30, Gold);
            for (int r = 0; r < 2; r++)
            {
                int p = r;
                string[] row = Desk.Slots(p);
                int y = 145 + 92 * r;
                bool active = p == Desk.Active;
                string label = p == 0 ? "甲" : "乙";
                Key("use" + p, label + (active ? " · 当前" : " · 切换"), 382, y, 108, 80,
                    () => Tell(Desk.TrySwitch(p), "已切至预设" + label + "，不消耗护石砂。"), active && samples, samples);
                for (int i = 0; i < 3; i++)
                {
                    int slot = i;
                    string id = row[i];
                    int idx = Array.FindIndex(Desk.Inventory, s => s.InstanceId == id);
                    string text = idx < 0 ? "槽 " + (i + 1) + "\n空" : "0" + (idx + 1) + "\n" + names[job][idx];
                    Key($"slot{r}{i}", text, 498 + 148 * i, y, 141, 80, () => {
                        string next = clear ? null : Desk.Inventory[selected].InstanceId;
                        Tell(Desk.TrySet(p, slot, id, next), $"预设{label}  ·  槽 {slot + 1}  " + (clear ? "已卸下。" : "已更新。"));
                    }, idx == selected && !clear, samples);
                }
            }
        }

        IGrouping<string, string[]>[] Groups() => segments.Where(r => r[0] == Desk.Job).GroupBy(r => r[1])
            .OrderByDescending(g => g.Key == "swordsman_edge_storm").ToArray();

        void Catalog()
        {
            var skills = Groups();
            TextAt("技能图鉴    /    " + skills.Length + " 招", 24, 98, 302, 30, Paper, strong);
            for (int i = 0; i < skills.Length; i++)
            {
                int k = i;
                Key("skill" + i, skills[i].First()[2], 24 + (i % 2) * 158, 145 + i / 2 * 45,
                    152, 39, () => target = k, target == i);
            }
            TextAt(job == 0 ? "挑星、远岫：新增招式，暂未开放。" : "折返令、踏垒令：新增指令，暂未开放。",
                24, 470, 330, 56, Faded);
        }

        void Proposal()
        {
            var group = Groups()[target];
            var skill = group.First();
            bool wave = group.Key == "swordsman_edge_storm";
            string status = wave ? "刃风 · 留岚    /    仅提案" : skill[2] + "    /    不可装配";
            TextAt(status, 382, 346, 460, 30, Gold, strong);
            TextAt($"等级 {skill[4]}      消耗 {skill[8]} MP      基础冷却 {int.Parse(skill[9]) / 120d:0.##} 秒", 382, 382, 554, 28, Paper);
            string info = wave ? "构想：中段的三次刃风离手，剑士可提前收招。\n即使学会并装入技能栏，也不能装备或兑换这枚护石。"
                : job == 1 ? "这条召唤指令没有可独立改造的招式段。\n伙伴命中和指令回执也不能作为改造目标。"
                : $"原招共 {group.Count()} 段，目前没有获准改造的部分。\n装备提供的回蓝、冷却和伤害效果不能重复取得。";
            TextAt(info, 382, 410, 554, 65, Faded);
            Key("reason", wave ? $"核对条件  {example + 1} / 4" : "核对装配条件", 382, 483, 179, 40, () => {
                if (!wave) { notice = "这招没有获准改造的部分。"; return; }
                var labels = new[] { "44 级，已装入技能栏", "43 级", "44 级，未学", "44 级，已学但未装备技能" };
                var equipped = new[] { example == 0 ? group.Key : null, null, null };
                notice = labels[example] + "：" + Explain(Desk.InspectWave(example == 1 ? 43 : 44, example != 2, equipped));
                example = (example + 1) % labels.Length;
            });
            Key("exchange", "预览兑换", 572, 483, 151, 40,
                () => notice = Explain(Desk.PreviewRedeem(wave ? "edge_storm_echo" : group.Key)));
        }

        void Inventory()
        {
            TextAt("共享样品    /    护石砂 " + Desk.Sand, 24, 98, 300, 30, Paper, strong);
            var items = Desk.Inventory;
            for (int i = 0; i < items.Length; ++i)
            {
                int k = i;
                var bindings = (Desk.Slots(0).Contains(items[i].InstanceId) ? "甲" : "")
                             + (Desk.Slots(1).Contains(items[i].InstanceId) ? "乙" : "");
                Key("item" + i, $"0{i + 1}     {names[job][i]}       {(bindings == "" ? "闲置" : bindings)}",
                    24, 145 + i * 46, 310, 40, () => { selected = k; clear = false; }, !clear && selected == i);
            }
            Key("clear", "卸下模式", 24, 382, 150, 38, () => clear = !clear, clear);
            Key("reset", "重置练习", 182, 382, 152, 38, () => {
                practice[job] = StoneDesk.Rehearse(Desk.Job);
                Change(job, true);
            }, false, !Desk.Locked);
            var item = items[selected];
            string salvage = Desk.PreviewSalvage(item.InstanceId);
            string redeem = Desk.PreviewRedeem(item.StoneId);
            TextAt($"0{selected + 1}    转换预览  ·  不扣除", 24, 436, 330, 30, Gold, strong);
            TextAt("拆解    " + (salvage == "ok" ? "这枚样品 → 1 份护石砂" : Desk.Locked ? "战中锁定" : Explain(salvage)),
                24, 467, 330, 26, Faded);
            TextAt("兑换    " + (redeem == "ok" ? "1 份护石砂 → 同款一枚" : Desk.Locked ? "战中锁定" : Explain(redeem)),
                24, 495, 330, 26, Faded);
        }

        void Room()
        {
            string cd = Desk.Remaining == 0 ? "可切换" : $"还需 {Desk.Remaining / 120d:0.00} 秒";
            TextAt("战斗演练    /    " + (Desk.Acting ? "动作中" : cd), 382, 346, 554, 32, Gold, strong);
            string cast = Desk.LastCastPreset == null ? "尚未释放招式。" :
                $"上次释放：预设{(Desk.LastCastPreset == 0 ? "甲" : "乙")}，{Desk.LastCast.Count(v => v != null)} 枚样品。切换不改变已释放招式。";
            TextAt(cast, 382, 380, 553, 30, Paper);
            TextAt("进本锁定两套配置，收招后可切换。切换冷却 30 秒，手动推进时间。", 382, 414, 555, 35, Faded);
            Key("room", Desk.Locked ? "返镇" : "模拟进本", 382, 475, 104, 48,
                () => Tell(Desk.SetRoom(!Desk.Locked), Desk.Locked ? "已锁定预设。" : "已回到镇内。"));
            Key("action", Desk.Acting ? "收招" : "出招", 494, 475, 92, 48,
                () => Tell(Desk.SetAction(!Desk.Acting), Desk.Acting ? "正在出招。" : "已收招。"), Desk.Acting, Desk.Locked);
            Key("step", "+1 秒", 594, 475, 90, 48, () => Desk.Advance(StoneDesk.Hz), false, Desk.Locked);
            Key("skip", "+30 秒", 692, 475, 98, 48, () => Desk.Advance(StoneDesk.SwitchTicks), false, Desk.Locked);
            Key("resume", "模拟重连", 798, 475, 138, 48, () => {
                practice[job] = Desk.Snapshot();
                notice = "已恢复试配现场，保留原预设和剩余冷却。";
            }, false, Desk.Locked);
        }
    }
}
