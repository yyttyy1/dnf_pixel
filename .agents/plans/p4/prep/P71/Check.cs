using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Windows.Forms;

namespace DnfPixel.P71
{
    static class Check
    {
        static readonly List<string> trace = new() { "case\tobserved" };
        static void Is(string name, object expected, object actual)
        {
            if (!Equals(expected, actual)) throw new Exception($"{name}: {actual} != {expected}");
            trace.Add($"{name}\t{actual}");
        }

        static string State(StoneDesk d) => JsonSerializer.Serialize(new {
            d.Job, d.Samples, d.Sand, d.Active, d.Locked, d.Acting, d.Remaining, d.LastCastPreset, d.LastCast,
            a = d.Slots(0), b = d.Slots(1), stones = d.Inventory.Select(s => new { s.InstanceId, s.StoneId })
        });

        static void Denials(string job)
        {
            var desk = StoneDesk.Inspect(job);
            var start = State(desk);
            Is(job + " empty", true, desk.Inventory.Length == 0 && desk.Sand == 0 &&
                Enumerable.Range(0, 2).All(i => desk.Slots(i).SequenceEqual(new string[3])));
            var demo = StoneDesk.Rehearse(job);
            var ids = new HashSet<string> { "edge_storm_echo", "echo_shard", "iron_ore", "bogus", "swordsman_star_lift",
                "swordsman_far_arc", "summoner_return_arc", "summoner_step_wall", "segments[].carrier" };
            foreach (var row in File.ReadLines("P29/segments.csv").Skip(1))
            {
                var fields = row.Split(',');
                ids.Add(fields[1]);
                ids.Add(fields[1] + "/" + fields[10]);
            }
            foreach (var row in File.ReadLines("P29/conflicts.csv").Skip(1))
            {
                var fields = row.Split(',');
                foreach (int column in new[] { 2, 4, 7 }) if (fields[column] != "") ids.Add(fields[column]);
            }
            foreach (var id in ids)
            {
                if (desk.TrySet(0, 0, null, id) != "pool_closed" || desk.PreviewRedeem(id) != "incompatible" ||
                    demo.TrySet(1, 0, null, id) != "missing" || demo.PreviewRedeem(id) != "incompatible")
                    throw new Exception("unexpected grant " + id);
            }
            trace.Add($"{job} excluded IDs x 4 checks\t{ids.Count}");
            foreach (var mock in demo.Inventory)
            {
                Is(job + " mock to real", "pool_closed", desk.TrySet(0, 0, null, mock.InstanceId));
                Is(job + " fake redeem", "incompatible", desk.PreviewRedeem(mock.StoneId));
                Is(job + " fake salvage", "missing", desk.PreviewSalvage(mock.InstanceId));
            }
            Is(job + " unchanged", start, State(desk));
        }

        static void Equip(string job, string other)
        {
            var d = StoneDesk.Rehearse(job);
            var items = d.Inventory;
            var alternate = StoneDesk.Rehearse(other).Inventory[0];
            var ids = items.Select(i => i.InstanceId).ToArray();
            string a = ids[0], b = ids[2], c = ids[3];
            Is(job + " wrong owner", "missing", d.TrySet(0, 0, null, alternate.InstanceId));
            Is(job + " wrong pool", "incompatible", d.PreviewRedeem(alternate.StoneId));
            Is(job + " initial", "ok", d.TrySet(0, 0, null, a));
            string before = State(d);
            Is("same instance", "duplicate", d.TrySet(0, 1, null, a));
            Is("same skill different type", "same_skill", d.TrySet(0, 1, null, ids[1]));
            Is("same type different instance", "same_skill", d.TrySet(0, 1, null, ids[4]));
            Is("stale", "stale", d.TrySet(0, 0, null, c));
            Is("bad slot", "invalid", d.TrySet(0, 3, null, b));
            Is("bad preset", "invalid", d.TrySet(-1, 0, null, a));
            d.Slots(0)[0] = "forged";
            d.Inventory[0] = alternate;
            Is("outside edits ignored", before, State(d));
            Is("alternate", "ok", d.TrySet(0, 0, a, ids[1]));
            Is("fill 2", "ok", d.TrySet(0, 1, null, b));
            Is("fill 3", "ok", d.TrySet(0, 2, null, c));
            Is("reuse across rows", "ok", d.TrySet(1, 1, null, b));
            Is("reference only", "ok", d.TrySet(1, 0, null, a));
            before = State(d);
            Is("active takes priority", "equipped", d.PreviewSalvage(b));
            Is("other row blocks", "referenced", d.PreviewSalvage(a));
            Is("free instance", "ok", d.PreviewSalvage(ids[4]));
            Is("enough sand", "ok", d.PreviewRedeem(items[2].StoneId));
            Is("no sand", "no_sand", StoneDesk.Rehearse(job, 0).PreviewRedeem(items[2].StoneId));
            Is("overflow", "invalid", StoneDesk.Rehearse(job, int.MaxValue).PreviewSalvage(a));
            Is("no conversion side effects", before, State(d));
            Is("town switch", "ok", d.TrySwitch(1));
            Is("town switch back", "ok", d.TrySwitch(0));
            Is("remove", "ok", d.TrySet(1, 0, a, null));
            Is("last reference cleared", "ok", d.PreviewSalvage(a));
            Is("room", "ok", d.SetRoom(true));
            Is("start cast", "ok", d.SetAction(true));
            Is("lock A", "locked", d.TrySet(0, 0, ids[1], null));
            Is("lock B", "locked", d.TrySet(1, 0, null, a));
            Is("lock salvage", "locked", d.PreviewSalvage(a));
            Is("lock redeem", "locked", d.PreviewRedeem(items[2].StoneId));
            Is("no mid action", "acting", d.TrySwitch(1));
            Is("stop cast", "ok", d.SetAction(false));
            Is("first free switch", "ok", d.TrySwitch(1));
            Is("old cast", true, d.LastCast.SequenceEqual(d.Slots(0)) && d.LastCastPreset == 0);
            Is("cd", 3600, d.Remaining);
            d.Advance(3599);
            var replay = d.Snapshot();
            replay.LastCast[0] = "mutated";
            Is("reconnect", State(d), State(replay));
            foreach (var x in new[] { d, replay })
            {
                Is("no re-enter reset", "unchanged", x.SetRoom(true));
                Is("tick 3599", "cooldown", x.TrySwitch(0));
                Is("negative time", "invalid", x.Advance(-1));
                Is("1 tick left", 1, x.Remaining);
                x.Advance(1);
                Is("tick 3600", "ok", x.TrySwitch(0));
                Is("free", 1, x.Sand);
            }
            Is("same after reconnect replay", State(d), State(replay));
            replay.SetRoom(false);
            Is("edit on return", "ok", replay.TrySet(0, 1, b, null));
            Is("copy detached", b, d.Slots(0)[1]);
        }

        static void Ui()
        {
            using var panel = new DeskPanel();
            void Save(string file)
            {
                // A hidden form does not paint its children. Render each control at
                // its actual client coordinates without exposing a desktop window.
                using var img = new Bitmap(panel.ClientSize.Width, panel.ClientSize.Height);
                using (var g = Graphics.FromImage(img)) g.Clear(panel.BackColor);
                foreach (Control child in panel.Controls) child.DrawToBitmap(img, child.Bounds);
                Is("painted " + file, false, img.GetPixel(465, 28).ToArgb() == panel.BackColor.ToArgb());
                img.Save(file, System.Drawing.Imaging.ImageFormat.Png);
            }
            void Click(string key)
            {
                var b = panel.Controls[key] as Button;
                if (b == null || !b.Enabled) throw new Exception("no button " + key);
                // Invoke the existing button handler without showing a window.
                typeof(Button).GetMethod("OnClick", System.Reflection.BindingFlags.Instance |
                    System.Reflection.BindingFlags.NonPublic).Invoke(b, new object[] { EventArgs.Empty });
            }
            Save("closed.png");
            Click("reason");
            Is("wave has no grant", true, panel.Notice.Contains("提案"));
            Click("reason");
            Is("UI level", true, panel.Notice.Contains("至少需要"));
            Click("reason");
            Is("UI skill missing", true, panel.Notice.Contains("尚未学会"));
            Click("reason");
            Is("UI slot missing", true, panel.Notice.Contains("还没有装入"));
            Click("exchange");
            Is("closed pool", true, panel.Notice.Contains("未开放"));
            Click("practice");
            Click("slot00");
            Click("item1");
            Click("slot01");
            Is("UI conflict", true, panel.Notice.Contains("同一技能"));
            Click("slot10");
            Click("item2");
            Click("slot01");
            Click("slot11");
            Click("item3");
            Click("slot02");
            Click("item4");
            Save("practice.png");
            Is("three occupied", 3, panel.Desk.Slots(0).Count(x => x != null));
            Click("room");
            Click("action");
            Click("use1");
            Is("UI acting", 0, panel.Desk.Active);
            Click("action");
            Click("use1");
            Click("step");
            Click("summon");
            Is("other job empty", true, panel.Desk.Slots(0).All(x => x == null));
            Click("inspect");
            Click("skill12");
            Click("reason");
            Is("summon denied", true, panel.Notice.Contains("没有获准"));
            Click("sword");
            Click("practice");
            Click("resume");
            Is("UI retained CD", 3480, panel.Desk.Remaining);
            Save("locked.png");
            Click("skip");
            Click("use0");
            Is("UI switch back", 0, panel.Desk.Active);
            Click("room");
            Click("clear");
            Click("slot02");
            Is("UI removed", null, panel.Desk.Slots(0)[2]);
        }

        [STAThread]
        static void Main(string[] args)
        {
            Application.SetHighDpiMode(HighDpiMode.DpiUnaware);
            Application.EnableVisualStyles();
            if (args.Contains("--show")) { Application.Run(new DeskPanel()); return; }
            Denials("swordsman");
            Denials("summoner");
            var wave = StoneDesk.Inspect("swordsman");
            string[] skills = new string[3];
            Is("level", "level", wave.InspectWave(43, true, skills));
            Is("learned", "unlearned", wave.InspectWave(44, false, skills));
            Is("bound", "unbound", wave.InspectWave(44, true, skills));
            for (int i = 0; i < 3; i++)
            {
                skills[i] = "swordsman_edge_storm";
                Is("no grant " + i, "proposal_only", wave.InspectWave(44, true, skills));
                skills[i] = null;
            }
            Equip("swordsman", "summoner");
            Equip("summoner", "swordsman");
            Ui();
            File.WriteAllLines("trace.tsv", trace);
            Console.WriteLine($"C# 9: {trace.Count - 1} checks/groups OK, including hidden controls");
        }
    }
}
