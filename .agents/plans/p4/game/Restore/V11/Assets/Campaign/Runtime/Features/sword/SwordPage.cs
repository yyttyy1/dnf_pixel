using System;
using DnfPixel.Input;
using UnityEngine;

using DnfPixel.Combat;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static readonly InputActionId[] SwordKeys = {
            InputActionId.BasicAttack, InputActionId.Chase, InputActionId.Break, InputActionId.Guard,
            InputActionId.SkillSlotF, InputActionId.SkillSlotG, InputActionId.SkillSlotH
        };
        SwordYard swordRoom = new SwordYard();
        SwordDrillView drill;
        int swordChoice = -1;
        GUIStyle swordButton, swordCaption, swordHeading, swordNote;
        Texture2D swordKnight, swordDummy, swordMountain, swordSlash;

        void SwordReset()
        {
            var previous = swordRoom;
            swordRoom = new SwordYard();
            previous.Slots.CopyTo(swordRoom.Slots, 0);
            swordChoice = -1;
        }

        void SwordPress(int slot)
        {
            if (swordChoice < 0) swordRoom.Request(slot);
            else if (slot > 0)
            {
                swordRoom.Equip(slot, swordChoice);
                swordChoice = -1;
            }
        }

        void TickSword(float dt)
        {
            bool Down(InputActionId id) => UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(id));
            if (drill != null)
            {
                if (Down(InputActionId.Retry)) { drill = new SwordDrillView(config); return; }
                if (drill.Advance(dt, keys.Axis(InputActionId.MoveLeft, InputActionId.MoveRight), Down)) game.Sound("Hit");
                return;
            }
            if (Down(InputActionId.Retry)) { SwordReset(); return; }
            for (int slot = 0; slot < SwordKeys.Length; ++slot)
                if (Down(SwordKeys[slot])) { SwordPress(slot); break; }
            int previous = swordRoom.Damage;
            bool complete = swordRoom.Medal;
            swordRoom.Advance(dt, keys.Axis(InputActionId.MoveLeft, InputActionId.MoveRight));
            if (!complete && swordRoom.Medal) game.Sound("PracticePass");
            else if (swordRoom.Damage > previous) game.Sound("Hit");
        }

        void DrawSword(Rect area)
        {
            if (swordButton == null)
            {
                swordButton = new GUIStyle(GUI.skin.button) {
                    font = font, fontSize = 16, alignment = TextAnchor.MiddleCenter, wordWrap = false,
                    padding = new RectOffset(2,2,2,2), fixedWidth = 0, fixedHeight = 0
                };
                swordHeading = Style(20, Gold);
                swordCaption = Style(16, Ivory);
                swordNote = Style(15, Jade);
                swordKnight = Resources.Load<Texture2D>("P4/sword/knight");
                swordDummy = Resources.Load<Texture2D>("P4/sword/dummy");
                swordMountain = Resources.Load<Texture2D>("P4/sword/mountain");
                swordSlash = Resources.Load<Texture2D>("P4/slash/skills");
            }
            var room = swordRoom;
            bool Press(int x, int y, int w, int h, string text, bool marked = false)
            {
                var old = GUI.backgroundColor;
                GUI.backgroundColor = marked ? new Color(1,.69f,.30f) : new Color(.50f,.64f,.87f);
                bool hit = GUI.Button(new Rect(x,y,w,h), text, swordButton);
                GUI.backgroundColor = old;
                return hit;
            }

            if (drill != null)
            {
                var b = drill.Room;
                Label(10,0,250,"剑士 · 战役试招",swordHeading,36);
                Label(273,0,335,$"蓝量 {b.Mp:0} / {b.MaxMp:0}    累计伤害 {drill.View.Damage}",swordCaption,36);
                GUI.BeginGroup(new Rect(10,38,597,267));
                DrawSwordArena(drill.View,true);
                GUI.EndGroup();
                Label(10,310,603,$"与木偶相距 {Math.Abs(b.X-b.Enemies[0].X):0}　面朝{(b.Facing > 0 ? "右" : "左")}　普攻命中回 8 蓝",swordCaption,34);
                void Test(int i, string id, string name, InputActionId key)
                {
                    float cool = b.GetSkillCooldownMs(id);
                    string status = cool > 0 ? $"{cool/1000:0.0} 秒" : b.GetSkillAvailability(id) == SkillAvailability.LowMp ? "蓝量不足" : Key(key);
                    if (Press(10+201*i,348,195,60,name+"   "+status,b.EquippedSkillId==id)) drill.Press(key);
                }
                if (Press(10,348,195,60,"普攻   "+Key(InputActionId.BasicAttack))) drill.Press(InputActionId.BasicAttack);
                Test(1,SwordForms.Lift,"挑星",InputActionId.SkillSlotF);
                Test(2,SwordForms.Arc,"远岫",InputActionId.SkillSlotG);
                Label(10,413,597,Key(InputActionId.MoveLeft)+" / "+Key(InputActionId.MoveRight)+" 移动及转向  ·  出剑后锁定朝向",swordNote,31);
                if (Press(626,0,264,42,"返回十招练习")) { drill = null; return; }
                Label(627,53,265,"试招使用基础面板与临时键槽，不改变角色装配。",swordCaption,64);
                for (int i = 0; i < 2; ++i)
                {
                    var skill = config.Skill(i == 0 ? SwordForms.Lift : SwordForms.Arc);
                    var hit = skill.segments[1].events[0];
                    int y = 122 + 105*i;
                    Label(627,y,265,$"{skill.name}　{skill.mp} 蓝　冷却 {skill.cooldown:0.#} 秒",swordNote,32);
                    Label(627,y+31,265,$"前方 {hit.size[0]}　伤害 {hit.damage}\n"+(i == 0 ? "近截 · 短浮空" : "定向长弧 · 推离"),swordCaption,64);
                }
                Label(627,330,265,"霸体目标仅受伤害。",swordNote,43);
                if (Press(626,395,264,44,"重练   "+Key(InputActionId.Retry))) drill = new SwordDrillView(config);
                return;
            }
            Label(10, 0, 157, "山道 · 剑技场", swordHeading, 36);
            Label(173, 0, 255, "最高 " + room.Best + " 连    累计伤害 " + room.Damage, swordCaption, 36);
            Label(443, 0, 170, room.Medal ? "十二连击  已达成" : "目标  十二连击", swordNote, 36);
            GUI.BeginGroup(new Rect(10, 38, 597, 267));
            DrawSwordArena(room);
            GUI.EndGroup();
            Label(10, 308, 140, "剑意  " + room.Focus + " / 100", swordHeading, 35);
            Label(157, 309, 450, swordChoice < 0 ? room.Notice :
                "装配「" + SwordYard.Book[swordChoice].Name + "」：点下方技能槽，或按对应键", swordCaption, 34);

            for (int i = 0; i < room.Slots.Length; i++)
            {
                int id = room.Slots[i];
                int x = 10 + i * 86;
                string line = room.Cool[id] > 0 ? (room.Cool[id] / 1000f).ToString("0.0") + " 秒" :
                    room.Focus < SwordYard.Book[id].Cost ? "需 50" : Key(SwordKeys[i]);
                if (Press(x, 348, 81, 60, SwordYard.Book[id].Name + "\n" + line,
                    swordChoice >= 0 ? i > 0 : room.Active == id)) SwordPress(i);
            }
            Label(10, 413, 597, Key(InputActionId.MoveLeft) + " / " + Key(InputActionId.MoveRight) +
                " 移动   ·   施招自动转向   ·   浮空追击 +25%   ·   命中后按下一招", swordNote, 31);

            Label(627, 0, 140, "剑谱 · 选六招", swordHeading, 36);
            if (Press(770,0,120,37,"战役试招")) { swordChoice = -1; drill = new SwordDrillView(config); return; }
            Label(627, 39, 266, "先选招，再点技能槽。再选一次取消。", swordCaption, 49);
            for (int i = 0; i < SwordYard.Book.Length; i++)
            {
                int slot = Array.IndexOf(room.Slots, i);
                string use = i == 0 ? "固定" : slot < 0 ? "备选" : Key(SwordKeys[slot]);
                if (Press(626 + i % 2 * 135, 94 + i / 2 * 43, 130, 39,
                    SwordYard.Book[i].Name + "  " + use, i == swordChoice))
                {
                    if (i == 0) { swordChoice = -1; room.Request(0); }
                    else swordChoice = swordChoice == i ? -1 : i;
                }
            }
            var move = SwordYard.Book[swordChoice >= 0 ? swordChoice : Math.Max(0, room.Active)];
            Label(627, 310, 268, move.Name + "   " + move.Damage + " × " + move.Hits + "    冷却 " +
                (move.Cooldown / 1000f).ToString("0.##") + " 秒", swordNote, 34);
            Label(627, 340, 266, move.Hint, swordCaption, 50);
            if (Press(626, 395, 264, 44, "重练 · 保留搭配   " + Key(InputActionId.Retry))) SwordReset();
        }

        readonly SwordDrillArt drillArt = new SwordDrillArt();
        void DrawSwordArena(SwordYard room, bool practice = false)
        {
            if (Event.current.type != EventType.Repaint) return;
            var color = GUI.color;
            void Fill(float x, float y, float w, float h, Color c)
            {
                GUI.color = c;
                GUI.DrawTexture(new Rect(x,y,w,h), Texture2D.whiteTexture);
                GUI.color = color;
            }
            void Cell(Texture2D sheet, int cols, int rows, int n, int face, float x, float y, int w, int h)
            {
                if (!sheet) return;
                float u = (n % cols + (face < 0 ? 1 : 0)) / (float)cols;
                var uv = new Rect(u, 1 - (n / cols + 1) / (float)rows, face / (float)cols, 1f / rows);
                var rect = new Rect(Mathf.Round(x) - w / 2, Mathf.Round(y) - h / 2, w, h);
                GUI.DrawTextureWithTexCoords(rect, sheet, uv, true);
            }

            if (swordMountain) GUI.DrawTexture(new Rect(0,0,597,267), swordMountain);
            var shade = new Color32(35,21,40,116);
            Fill(room.Player-26, 209, 52, 6, shade);
            Fill(room.Dummy-23, 209, 46, 6, shade);
            int pose = room.Walking ? 8 + room.Clock / 75 % 8 : room.Clock / 195 % 6;
            float rise = 0;
            if (room.Active >= 0)
            {
                var move = SwordYard.Book[room.Active];
                pose = 16 + 16 * move.Pose + (room.Age < move.Wind ? room.Age * 7 / move.Wind :
                    7 + (room.Age - move.Wind) * 9 / (move.End - move.Wind));
                if (room.Active == 3 && room.Age < move.Wind) rise = 42 * Mathf.Sin(Mathf.PI * room.Age / move.Wind);
            }
            float lift = 56 * Mathf.Sin(Mathf.PI * room.Launch / 700);
            float rebound = room.HitFlash > 80 ? (room.Dummy > room.Player ? 3 : -3) : 0;
            int dummyPose = room.HitFlash > 0 ? 6 + (170-room.HitFlash) * 4 / 170 : room.Clock / 125 % 6;
            Cell(swordDummy,5,2,dummyPose,room.Dummy > room.Player ? 1 : -1,room.Dummy + rebound,174-lift,96,96);
            if (practice)
                drillArt.Draw(new Rect(Mathf.Round(room.Player)-128,33,256,192),drill.Room,Appearance);
            else Cell(swordKnight,8,8,pose,room.Facing,room.Player,150-rise,192,144);
            if (!practice && room.Active >= 0 && room.Active != 8)
            {
                int remaining = SwordYard.Book[room.Active].Wind - room.Age;
                if (remaining > 0 && remaining <= 50)
                    Cell(swordSlash,6,10,room.Active*6,room.Facing,room.Player+62*room.Facing,171-rise,146,134);
            }
            if (!practice && room.FxLife > 0)
            {
                int frame = Math.Min(5, 1 + (240 - room.FxLife) / 48);
                bool ring = room.Fx == 4 || room.Fx == 6 || room.Fx == 9;
                int width = ring ? 325 : room.Fx == 5 ? 220 : 146;
                Cell(swordSlash,6,10,room.Fx*6+frame,room.FxFace,room.FxX,171-(ring ? 0 : lift/2),width,ring ? 176 : 134);
            }
            if (!practice && room.Wave > 0)
                Cell(swordSlash,6,10,48 + (565-room.Wave) / 40 % 6,room.WaveFace,room.WaveX,170,103,94);
            if (room.HitFlash > 0)
            {
                int x = (int)room.Dummy - 25, y = 72 - (int)lift + room.HitFlash / 8;
                Fill(x, y, 56, 27, Ink);
                Label(x+5, y, 50, "−" + room.Last, swordHeading, 27);
            }
            if (practice) return;
            Fill(10, 10, 152, 35, Ink);
            Label(19, 10, 141, room.Combo + " 连  " + (room.CanLink ? "可接招" : room.Launch > 0 ? "浮空" : ""), swordHeading, 35);
            Fill(10, 45, 152f * room.Chain / SwordYard.ChainMax, 4, Gold);
            Fill(0, 261, 597, 6, Ink);
            Fill(0, 261, 597f * room.Focus / 100, 6, Jade);
        }
    }
}
