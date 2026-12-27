using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static readonly string[] CodexChapters = { "一　暮铃山道", "二　回声铜矿", "三　逆潮裂谷", "四　月痕深庭" };
        static readonly string[] CodexFrames = { "蓄力", "出招", "收招" };
        static readonly Color CodexPanel = new Color32(40, 43, 62, 255), CodexDim = new Color32(188, 197, 216, 255),
            CodexEdge = new Color32(78, 83, 105, 255), CodexDark = new Color32(21, 24, 38, 255),
            CodexRed = new Color32(255, 149, 119, 255);
        CodexBook codexBook;
        string codexClass;
        GUIStyle codexBody, codexTag, codexName;
        int codexIndex, codexPhase, codexMove, codexPlace;
        float codexTime, codexLast;
        bool codexStop, codexSlow;
        Texture2D codexMap, codexSheet, codexDown;
        string codexMapPath, codexSheetPath;

        void DrawCodex(Rect area)
        {
            if (codexBook == null || codexClass != game.P.classId)
            {
                codexClass = game.P.classId;
                CodexSelect(0);
                codexBook = new CodexBook(game.Service.Catalog.Config);
                codexBody = Style(18, Ivory);
                codexBody.padding = new RectOffset();
                codexTag = new GUIStyle(codexBody) {fontSize = 16, wordWrap = false};
                codexName = new GUIStyle(codexBody) {fontSize = 22, wordWrap = false};
            }
            var saved = GUI.color;
            try
            {
                CodexFill(0, 0, area.width, area.height, CodexDark);
                for (int i = 0; i < CodexChapters.Length; ++i)
                {
                    int count = 0;
                    var chapter = codexBook.Chapters[i];
                    foreach (var place in chapter) if (place.Cleared(game.P)) ++count;
                    if (CodexTab(i * 226, 0, 222, 40, CodexChapters[i] + "    " + count + "/" + chapter.Length, codexIndex / 3 == i))
                    {
                        CodexSelect(i * 3);
                        return;
                    }
                }

                var current = codexBook.Entries[codexIndex];
                int start = codexIndex / 3 * 3;
                for (int i = 0; i < 3; ++i)
                {
                    var entry = codexBook.Entries[start + i];
                    int y = 48 + i * 94;
                    bool selected = start + i == codexIndex;
                    if (CodexTab(0, y, 178, 88, "", selected))
                    {
                        CodexSelect(start + i);
                        return;
                    }
                    CodexText(14, y + 9, 158, 33, entry.Enemy.name, selected ? Gold : Ivory, codexName);
                    CodexText(14, y + 45, 158, 29, entry.Role, selected ? Jade : CodexDim, codexTag);
                }

                CodexFill(478, 48, 422, 276, CodexPanel);
                bool boss = current.Phases.Length > 1;
                CodexText(490, 52, 170, 37, "生命  " + current.Enemy.maxHp.ToString("0"), Ivory);
                if (boss)
                {
                    for (int i = 0; i < 2; ++i)
                        if (CodexTab(660 + 117 * i, 54, 112, 33, i == 0 ? "一阶段" : "半血后", i == codexPhase))
                        {
                            codexPhase = i;
                            CodexReplay(0);
                            return;
                        }
                }
                else CodexText(662, 52, 228, 37, "普通敌人", CodexDim, codexTag, true);
                var moves = current.Phases[codexPhase];
                int width = 406 / moves.Length;
                for (int i = 0; i < moves.Length; ++i)
                    if (CodexTab(488 + width * i, 94, width - 4, 36, moves[i].Name, codexMove == i))
                    {
                        CodexReplay(i);
                        return;
                    }

                var move = moves[codexMove];
                CodexText(491, 137, 394, 24, "读招    /    预警 " + (move.WarningMs / 1000f).ToString("0.##") + " 秒", Gold, codexTag);
                CodexText(491, 161, 394, 50, move.Tell, Ivory);
                CodexFill(491, 219, 392, 1, CodexEdge);
                CodexText(491, 228, 394, 22, Tactics.Summoner ? "召唤师 · 应对" : "剑士 · 应对", Jade, codexTag);
                CodexText(491, 250, 394, 72, move.Advice(Tactics), Ivory);

                var room = current.Places[codexPlace];
                CodexFill(0, 332, 900, 118, CodexPanel);
                CodexText(12, 337, 103, 35, "出没地点", Gold);
                for (int i = 0; i < current.Places.Length; ++i)
                {
                    var habitat = current.Places[i];
                    if (CodexTab(117 + i * 122, 338, 117, 36, habitat.Name + (habitat.Cleared(game.P) ? " · 胜" : ""), codexPlace == i))
                    {
                        codexPlace = i;
                        return;
                    }
                }
                CodexText(610, 337, 274, 36, room.Status(game.P), room.Cleared(game.P) ? Jade : Gold, codexBody, true);
                CodexText(12, 378, 875, 33, "房间首胜　" + room.Grants, Ivory);
                CodexText(12, 413, 875, 29, room.Extras == "" ? "同一房间只结算一次，重复击败敌人不会重复掉落。" : room.Extras, CodexDim, codexTag);
                CodexPreview(move, room, boss);
            }
            finally { GUI.color = saved; }
        }

        void CodexSelect(int index)
        {
            codexIndex = index;
            codexPhase = codexPlace = 0;
            CodexReplay(0);
        }

        void CodexReplay(int index)
        {
            codexMove = index;
            codexTime = 0;
            codexLast = Time.unscaledTime;
            codexStop = false;
        }

        void CodexPreview(CodexBook.Move move, CodexBook.Habitat room, bool boss)
        {
            // Playback deliberately holds each pose for equal time. Real warning time is listed separately.
            float now = Time.unscaledTime;
            if (!codexStop) codexTime = (codexTime + Mathf.Clamp(now - codexLast, 0f, .1f) * (codexSlow ? 4 : 8)) % 24f;
            codexLast = now;
            int frame = (int)codexTime, section = frame / 8;
            var tint = section == 0 ? Gold : section == 1 ? CodexRed : Jade;
            if (codexMapPath != room.Background)
            {
                codexMapPath = room.Background;
                codexMap = Resources.Load<Texture2D>(codexMapPath);
            }
            if (codexSheetPath != move.Path)
            {
                codexSheetPath = move.Path;
                codexSheet = Resources.Load<Texture2D>(codexSheetPath);
                codexDown = move.DownPath == null ? null : Resources.Load<Texture2D>(move.DownPath);
            }
            GUI.color = Color.white;
            if (codexMap) GUI.DrawTextureWithTexCoords(new Rect(186, 48, 284, 230), codexMap, new Rect(.31f, .18f, .38f, .55f));
            CodexFill(186, 48, 284, 230, new Color32(12, 16, 32, 95));
            CodexFill(288, 238, 80, 6, new Color32(13, 19, 33, 162));
            GUI.color = Color.white;
            bool down = section == 2 && codexDown;
            if (codexSheet)
            {
                var rect = boss ? new Rect(216, 55, 224, 196) : new Rect(232, 65, 192, 192);
                var src = new Rect((frame % 8) / 8f, down ? 0f : (3 - section) / 6f, 1 / 8f, 1 / 6f);
                GUI.DrawTextureWithTexCoords(rect, down ? codexDown : codexSheet, src);
            }
            else CodexText(202, 130, 252, 40, "暂时无法显示动作", Ivory, codexBody, true);
            CodexFill(186, 247, 284, 27, new Color32(12, 16, 32, 218));
            CodexText(194, 247, 272, 26, "分解演示    " + (down ? "倒地" : CodexFrames[section]) + "    " + (frame % 8 + 1) + " / 8", tint, codexTag, true);
            CodexFill(186, 274, 284, 4, CodexEdge);
            CodexFill(186, 274, 284 * (frame + 1) / 24f, 4, tint);
            if (CodexTab(186, 284, 92, 40, codexStop ? "继续" : "暂停", false)) codexStop = !codexStop;
            if (CodexTab(282, 284, 92, 40, "下一帧", false)) { codexStop = true; codexTime = (frame + 1) % 24; }
            if (CodexTab(378, 284, 92, 40, "慢放", codexSlow)) codexSlow = !codexSlow;
        }

        static void CodexFill(float x, float y, float w, float h, Color color)
        {
            GUI.color = color;
            GUI.DrawTexture(new Rect(x, y, w, h), Texture2D.whiteTexture);
            GUI.color = Color.white;
        }

        void CodexText(int x, int y, int w, int h, string text, Color color, GUIStyle style = null, bool center = false)
        {
            style = style ?? codexBody;
            style.normal.textColor = color;
            style.alignment = center ? TextAnchor.MiddleCenter : TextAnchor.MiddleLeft;
            GUI.Label(new Rect(x, y, w, h), text, style);
        }

        bool CodexTab(int x, int y, int w, int h, string text, bool active)
        {
            var rect = new Rect(x, y, w, h);
            bool hot = rect.Contains(Event.current.mousePosition);
            Color shade = active ? new Color32(73, 61, 57, 255) : new Color32(53, 57, 79, 255);
            CodexFill(x, y, w, h, hot ? CodexEdge : shade);
            if (active) CodexFill(x, y + h - 3, w, 3, Gold);
            if (text.Length > 0) CodexText(x, y, w, h, text, active ? Gold : Ivory, w < 135 ? codexTag : codexBody, true);
            return GUI.Button(rect, GUIContent.none, GUIStyle.none);
        }
    }
}
