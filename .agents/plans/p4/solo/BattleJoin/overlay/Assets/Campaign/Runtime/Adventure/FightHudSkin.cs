using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // The choice belongs to this game instance, independently of TownLook and the save.
        int fightTheme;
        static readonly string[] fightTitles = { "熔金双仪", "苔灯旅团", "霓虹断层" };
        static readonly string[] fightTabs = { "A", "B", "C" };
        readonly GUIContent fightCaption = new GUIContent();
        GUIStyle fightLabel;
        int hoverSlot, hoverCenter;

        bool UsesSwordHud => !game.InTrial && game.Practice == null && game.Battle != null && game.Battle.Summon == null;

        void DrawSwordHud()
        {
            // IMGUI needs the same controls in the same order for down, up and repaint.
            // Only the four buttons consume input. Switching a skin never flushes a combo.
            for (int i = 0; i < fightTabs.Length; i++)
                if (GUI.Button(FightButtonRect(i), GUIContent.none, GUIStyle.none)) fightTheme = i;
            if (GUI.Button(FightButtonRect(3), GUIContent.none, GUIStyle.none))
            {
                controls.SetPaused(true);
                EnterPause();
                return;
            }
            if (Event.current.type != EventType.Repaint) return;

            var color = GUI.color;
            var content = GUI.contentColor;
            var background = GUI.backgroundColor;
            try
            {
                GUI.color = GUI.contentColor = GUI.backgroundColor = Color.white;
                hoverSlot = -1;
                var frame = ReadFight();
                switch (fightTheme)
                {
                    case 1: DrawGrove(frame); break;
                    case 2: DrawNeon(frame); break;
                    default: DrawForge(frame); break;
                }
                FightNotices(fightTheme);
                DrawFightSwitch();
                if (hoverSlot >= 0 && hoverSlot < frame.Slots.Length) DrawFightTip(frame.Slots[hoverSlot]);
            }
            finally
            {
                GUI.color = color;
                GUI.contentColor = content;
                GUI.backgroundColor = background;
            }
        }

        void FRect(int x, int y, int w, int h, Color c)
        {
            if (w > 0 && h > 0) TrialLine(x, y, w, h, c);
        }

        void FText(int x, int y, int w, int h, string text, int size, Color color,
            TextAnchor align = TextAnchor.MiddleCenter, bool bold = false)
        {
            if (w <= 0 || h <= 0 || string.IsNullOrEmpty(text)) return;
            fightLabel ??= new GUIStyle { font = font, clipping = TextClipping.Clip, richText = false, wordWrap = false };
            fightLabel.fontStyle = bold ? FontStyle.Bold : FontStyle.Normal;
            fightLabel.alignment = align;
            fightLabel.normal.textColor = color;
            fightLabel.fontSize = size;
            fightCaption.text = text;
            var extent = fightLabel.CalcSize(fightCaption);
            while (fightLabel.fontSize > 10 && (extent.x > w || extent.y > h))
            {
                fightLabel.fontSize--;
                extent = fightLabel.CalcSize(fightCaption);
            }
            if (extent.x > w)
            {
                int length = text.Length;
                do
                {
                    length--;
                    if (length > 0 && char.IsHighSurrogate(text[length - 1])) length--;
                    fightCaption.text = text.Substring(0, length) + "…";
                } while (length > 0 && fightLabel.CalcSize(fightCaption).x > w);
            }
            fightLabel.Draw(new Rect(x, y, w, h), fightCaption, false, false, false, false);
        }

        void FHover(int index, int x, int y, int w, int h)
        {
            if (!new Rect(x, y, w, h).Contains(Event.current.mousePosition)) return;
            hoverSlot = index;
            hoverCenter = x + w / 2;
        }

        static Rect FightButtonRect(int index) => index < 3
            ? new Rect(1058 + index * 48, 50, 44, 36) : new Rect(1202, 50, 64, 36);

        (Color ink, Color plate, Color trim, Color accent, Color text) FightColors() => fightTheme switch
        {
            1 => (GroveInk.Edge, GroveInk.Spruce, GroveInk.Moss, GroveInk.Lime, GroveInk.Ivory),
            2 => (NeonInk, NeonPlate, NeonSteel, NeonIce, NeonWhite),
            _ => (ForgeInk, ForgeIron, ForgeBrass, ForgeLight, ForgeIvory)
        };

        void FightTile(int x, int y, int w, int h, Color color)
        {
            if (fightTheme == 1) GroveCut(x, y, w, h, color);
            else if (fightTheme == 2) NeonCut(x, y, w, h, color);
            else
            {
                FRect(x + 4, y, w - 8, h, color);
                FRect(x, y + 4, 4, h - 8, color);
                FRect(x + w - 4, y + 4, 4, h - 8, color);
            }
        }

        void DrawFightSwitch()
        {
            var c = FightColors();
            var pointer = Event.current.mousePosition;
            FightTile(1054, 12, 216, 102, c.ink);
            FRect(1066, 14, 192, 2, c.trim);
            FRect(1066, 14, 38, 2, c.accent);
            string room = game.Battle.CurrentRoomName;
            if (game.Echo != null) room = "回响 · " + room;
            FText(1064, 17, 196, 30, room, 18, c.text, TextAnchor.MiddleCenter, true);

            int preview = fightTheme;
            for (int i = 0; i < 4; i++)
            {
                Rect rect = FightButtonRect(i);
                int x = (int)rect.x, w = (int)rect.width;
                bool selected = i == fightTheme, over = rect.Contains(pointer);
                if (over && i < 3) preview = i;
                FightTile(x, 50, w, 36, selected ? c.accent : over ? c.trim : c.plate);
                FRect(x + 6, 50, w - 12, 2, over || selected ? c.text : c.trim);
                FText(x + 2, 50, w - 4, 34, i == 3 ? "暂停" : fightTabs[i], i == 3 ? 16 : 19,
                    selected ? c.ink : c.text, TextAnchor.MiddleCenter, true);
            }
            FText(1064, 87, 128, 24, (preview == fightTheme ? "界面 · " : "切换 · ") + fightTitles[preview], 15, c.accent);
            if (keys.Profile.GetKey(Pause) != InputKey.None)
                FText(1202, 87, 64, 24, Key(Pause), 14, c.text);
        }

        void DrawFightTip(FightSlot slot)
        {
            var c = FightColors();
            const int width = 376;
            int x = Mathf.Clamp(hoverCenter - width / 2, 14, 1266 - width);
            FightTile(x, 508, width, 72, c.ink);
            FRect(x + 10, 510, width - 20, 2, c.trim);
            FRect(hoverCenter - 8, 578, 16, 4, c.accent);
            FRect(hoverCenter - 4, 582, 8, 4, c.accent);
            FightTile(x + 10, 518, 76, 26, c.plate);
            FText(x + 14, 518, 68, 26, slot.Key, 16, c.accent, TextAnchor.MiddleCenter, true);
            FText(x + 96, 516, 156, 30, slot.Name, 18, c.text, TextAnchor.MiddleLeft, true);
            string note = slot.Note;
            if (!string.IsNullOrEmpty(note) && char.IsDigit(note[0]) && note.Contains(".")) note += " 秒";
            FText(x + 252, 516, 108, 30, note, 16, c.accent, TextAnchor.MiddleRight);
            FText(x + 14, 546, width - 28, 28, slot.Detail, 16, c.text, TextAnchor.MiddleLeft);
        }
    }
}
