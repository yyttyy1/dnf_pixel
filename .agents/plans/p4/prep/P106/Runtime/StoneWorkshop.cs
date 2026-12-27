using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Input;
using DnfPixel.P71;
using DnfPixel.P102;
using DnfPixel.P103;
using DnfPixel.P104;
using static DnfPixel.P106.StonePanel;

namespace DnfPixel.P106
{
    // Keyboard navigation and IMGUI use the very same list. A quote replaces all
    // controls with Cancel/Confirm, with Cancel first so a double press is safe.
    internal sealed class StoneWorkshop : IDisposable
    {
        internal sealed class Cell
        {
            internal int X, Y, W;
            internal string Id, Text;
            internal bool Selected, Focus;
        }

        const int PerPage = 5;
        readonly StoneStore[] stores = new StoneStore[2];
        readonly StonePanel[] panels = new StonePanel[2];
        readonly List<Cell> cells = new();
        BattleLock battle;
        int job, page;
        long sequence, revision, run;
        string cursor;
        internal StonePanel Panel => panels[job];
        internal StoneStore Store => stores[job];
        internal bool Closed { get; private set; }

        internal StoneWorkshop(bool samples = false)
        {
            if (!samples) { Closed = true; return; }
            for (int i = 0; i < stores.Length; ++i)
            {
                string role = i == 0 ? "swordsman" : "summoner";
                var s = stores[i] = new StoneStore("p106", "desk-" + i, role, samples:true);
                if (s.SeedSamples() != "ok") throw new InvalidOperationException("Sample seed failed");
                panels[i] = new StonePanel(s, new StoneExchange(s, samples:true), samples:true);
            }
        }

        void Add(int x, int y, int width, string text, string id = null, bool selected = false) =>
            cells.Add(new Cell {X=x, Y=y, W=width, Text=text, Id=id, Selected=selected});

        internal IReadOnlyList<Cell> Draw(string keys)
        {
            cells.Clear();
            if (Closed) return cells;
            var s = Store.Read();
            revision = s.Revision;
            Add(66, 39, 495, "护石工坊   /   样品演练   ·   " + (job == 0 ? "剑士" : "召唤师"));
            Add(582, 39, 318, "护石砂   " + s.Sand);
            if (Panel.Pending != null)
            {
                var q = Panel.Pending;
                bool grind = q.Action == "grind";
                Add(350, 167, 615, grind ? "将所选护石换成一份护石砂？" : "花费一份护石砂兑换下列护石？");
                int position = Array.FindIndex(s.Inventory, item => item.InstanceId == q.InstanceId);
                string number = grind && position >= 0 ? $"库存 {position+1:00}   " : "";
                Add(350, 242, 600, (grind ? "消耗   " : "获得   ") + number + Name(q.StoneId) + "   × 1");
                Add(350, 297, 600, $"护石砂   {q.SandBefore}  →  {q.SandAfter}");
                Add(350, 391, 260, "取消", "cancel");
                Add(638, 391, 260, grind ? "确认换砂" : "确认兑换", "confirm");
            }
            else
            {
                if (!s.Locked) Add(910, 39, 172, job == 0 ? "换召唤师" : "换剑士", "job");
                Add(1094, 39, 114, "返回", "close");
                DrawInventory(s);
                DrawPresets(s);
            }
            Add(68, 568, 1144, Panel.Notice ?? "先选库存，再点槽位装入或替换。两套预设共用库存，样品不会带入正式旅程。");
            Add(68, 629, 1144, keys);
            var focus = cells.FirstOrDefault(c => c.Id != null && c.Id == cursor) ?? cells.First(c => c.Id != null);
            focus.Focus = true; cursor = focus.Id;
            return cells;
        }

        void DrawInventory(StoneState s)
        {
            int last = Math.Max(0, (s.Inventory.Length - 1) / PerPage);
            page = Math.Min(page, last);
            Add(68, 104, 340, $"库存   {s.Inventory.Length} 枚     第 {page + 1} / {last + 1} 页");
            for (int i = 0; i < PerPage && page * PerPage + i < s.Inventory.Length; ++i)
            {
                int index = page * PerPage + i;
                var item = s.Inventory[index];
                bool pick = !Panel.Removing && Panel.Selection == item.InstanceId;
                string refs = (s.Presets[0].Contains(item.InstanceId) ? "甲" : "") + (s.Presets[1].Contains(item.InstanceId) ? "乙" : "");
                Add(66, 155+i*57, 335, $"{index+1:00}   {Name(item.StoneId)}    {refs}",
                    s.Locked ? null : "pick:" + item.InstanceId, pick);
            }
            if (last > 0)
            {
                if (page > 0) Add(66, 444, 160, "上一页", "prev");
                if (page < last) Add(240, 444, 161, "下一页", "next");
            }
            if (!s.Locked)
            {
                Add(66, 502, 160, Panel.Removing ? "退出卸下" : "卸下模式", "remove", Panel.Removing);
                if (!Panel.Removing && Panel.Selection != null) Add(240, 502, 161, "换砂预览", "grind");
            }
        }

        void DrawPresets(StoneState s)
        {
            int active = Panel.Active(s);
            Add(438, 104, 746, s.Locked ? "战中锁定   ·   收招后免费切换，已出招式沿用原形态" : "预设   /   同一套内每个技能限一枚");
            for (int i = 0; i < StoneDesk.PresetCount; ++i)
            {
                int y = 155 + i*65;
                Add(435, y, 154, (i == 0 ? "甲" : "乙") + (active == i ? " · 当前" : " · 切换"), "switch:" + i, active == i);
                for (int j = 0; j < StoneDesk.Width; ++j)
                {
                    int k = Array.FindIndex(s.Inventory, x => x.InstanceId == s.Presets[i][j]);
                    Add(600 + j*205, y, 196, k < 0 ? $"空槽 {j+1}" : $"{k+1:00} {Name(s.Inventory[k].StoneId)}",
                        s.Locked ? null : $"slot:{i}:{j}");
                }
            }
            if (s.Locked)
            {
                int ticks = Panel.Remaining(s);
                Add(438, 289, 750, ticks > 0 ? $"切换冷却   {(ticks+StoneDesk.Hz-1)/StoneDesk.Hz} 秒" : "切换就绪   /   冷却 30 秒");
                Add(435, 350, 160, "出招", "cast");
                Add(608, 350, 180, "推进 1 秒", "step");
                Add(801, 350, 188, "推进 30 秒", "wait");
                Add(1002, 350, 196, "模拟重连", "resume");
            }
            else
            {
                Add(438, 289, 754, "定向兑换   /   一份护石砂换一枚，同职业限定");
                for (int i = 0; i < 3; ++i) Add(435+i*258, 350, 248, Name(s.Pool[i]), "redeem:" + s.Pool[i]);
            }
            Add(438, 418, 750, "兼容检查   /   " + Explain(Panel.Compatibility));
            if (job == 0) Add(435, 502, 264, "切换刃风条件", "inspect");
            Add(920, 502, 278, s.Locked ? "模拟返镇" : "模拟进本", "room");
        }

        internal string Key(InputActionId key)
        {
            if (Closed) return "pool_closed";
            var buttons = Draw("").Where(c => c.Id != null).ToArray();
            switch (key)
            {
                case InputActionId.Pause: return Press(Panel.Pending == null ? "close" : "cancel");
                case InputActionId.Interact: return Press(cursor);
                case InputActionId.MoveUp: case InputActionId.MoveLeft:
                case InputActionId.MoveDown: case InputActionId.MoveRight:
                    int delta = key == InputActionId.MoveUp || key == InputActionId.MoveLeft ? -1 : 1;
                    int pos = Array.FindIndex(buttons, x => x.Id == cursor);
                    cursor = buttons[(pos + delta + buttons.Length) % buttons.Length].Id;
                    return "move";
                default: return "ignored";
            }
        }

        internal string Press(string id)
        {
            if (Closed) return "pool_closed";
            if (id == null || !cells.Any(c => c.Id == id)) return "hidden";
            cells.Clear(); // exactly one activation per frame, including IMGUI repaints
            cursor = id;
            switch (id)
            {
                case "close": Dispose(); return "closed";
                case "job": job = 1-job; page = 0; return "ok";
                case "prev": --page; return "ok";
                case "next": ++page; return "ok";
                case "room": return ToggleRoom();
                case "cast":
                    var sample = new BattleLock.Sample("sample", "actor", 0, 3000, 3000, Array.Empty<BattleLock.Pulse>());
                    return Panel.Tell(battle.Cast(0, ++sequence, sample), "出招中，推进一秒即可收招。");
                case "step": case "wait":
                    battle.Advance((id == "step" ? 1 : 30) * BattleLock.Hz);
                    return Panel.Tell("ok", "已推进演练时间。");
                case "resume":
                    battle = battle.Resume(battle.Capture());
                    return Panel.Tell("ok", "已恢复当局预设和剩余冷却。");
            }
            string result = Panel.Command(id, revision);
            if (id == "confirm" && result == "ok" && Panel.Selection != null)
                page = Array.FindIndex(Store.Read().Inventory, x => x.InstanceId == Panel.Selection) / PerPage;
            return result;
        }

        string ToggleRoom()
        {
            bool enter = battle == null;
            string code = Store.SetRoom(enter);
            if (code != "ok") return Panel.Tell(code, null);
            if (enter)
            {
                sequence = 0;
                battle = BattleLock.Open("p106:" + ++run, Store.Read(), samples:true);
                code = Panel.BindBattle(() => battle.Active(0), () => battle.Remaining(0),
                    preset => battle.TrySwitch(0, preset, ++sequence));
            }
            else { battle.Close(); battle = null; }
            return Panel.Tell(code, enter ? "两套预设已封存，演练中不能改配或转换。" : "已恢复进本前的配装。");
        }

        public void Dispose()
        {
            if (Closed) return;
            battle?.Close();
            foreach (var s in stores) s.Dispose();
            Closed = true;
        }
    }
}
