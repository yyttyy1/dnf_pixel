using System.Collections.Generic;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed partial class TownCanvas
    {
        readonly Dictionary<string, Texture2D> landmarks = new Dictionary<string, Texture2D>();

        internal Texture2D LandmarkImage(string id)
        {
            if (!landmarks.TryGetValue(id, out var image))
                landmarks.Add(id, image = Load("Rumors/" + id, 128, 96));
            return image;
        }

        internal static string LandmarkLayer(TownRumors r, int chapter)
        {
            var item = r.Chapter(chapter);
            if (!item.Known) return null;
            return chapter switch {
                2 => item.Done ? "shift_lit" : "shift",
                3 => item.Done ? "ferry_lit" : r.RiverOpen ? "ferry_rope" : "ferry",
                4 => item.Done ? "well_lit" : "well",
                _ => null
            };
        }

        void DrawLandmarks(TownRumors r, int left, int top, float scale)
        {
            void Layer(int x, int y, string id)
            {
                if (id == null) return;
                var rect = new Rect(left + x*scale, top + y*scale, 128*scale, 96*scale);
                if (rect.x < 1280 && rect.y < 720 && rect.xMax > 0 && rect.yMax > 0)
                    GUI.DrawTexture(rect, LandmarkImage(id));
            }
            Layer(659, 95, LandmarkLayer(r, 2));
            Layer(88, 510, LandmarkLayer(r, 3));
            Layer(488, 468, LandmarkLayer(r, 4));
            if (r.FirstCopper) Layer(659, 95, "copper");
            if (r.MountainGate) Layer(656, 680, "gate");
        }
    }

    public sealed partial class M4Game
    {
        bool ResidentLandmark(int index)
        {
            int chapter = index switch { 0 => 2, 1 => 3, 2 => 1, 3 => 4, _ => 0 };
            if (chapter == 0) return false;
            var rumor = game.Rumors.Chapter(chapter);
            if (index == 0 && rumor.Done)
            {
                if (Button(266, 386, 604, "严砧 · 查看轨铜来源")) ShowRailCopper();
                return true;
            }
            if (!rumor.Available && !rumor.Done) return false;
            string action = rumor.Done ? (chapter == 1 ? "带路 · 回访点灯人旧址" : chapter == 3 ? "灯下重看两岸" : "井边重看亮口") : "带路 · " + rumor.Name;
            if (Button(266, 386, 604, action) && game.TrackRumor(chapter)) SetAtlas(AtlasPage.Closed);
            return true;
        }

        // J10 adds the optional partial implementation. The ordinary forge is still usable alone.
        partial void TryRailCopperMap(ref bool opened);
        void ShowRailCopper()
        {
            bool opened = false;
            TryRailCopperMap(ref opened);
            if (!opened) SetAtlas(AtlasPage.Forge);
        }

        void DrawRumorPanel()
        {
            int chapter = game.RumorPanel;
            var r = game.Rumors;
            var item = r.Chapter(chapter);
            Label(871,151,334,chapter == 3 && !r.RiverOpen ? "无灯船号" :
                item.Name + (item.Done ? " · 后日谈" : " · 传闻"),title);
            if (!item.Done || chapter == 2)
            {
                var art = canvas.LandmarkImage(TownCanvas.LandmarkLayer(r, chapter));
                GUI.DrawTexture(new Rect(906,206,256,192), art);
                if (item.Done)
                {
                    if (Button(879,428,309,"严砧 · 查看轨铜来源"))
                    {
                        world.Close(); SyncPanel(); ShowRailCopper();
                    }
                    return;
                }
                string clue = !item.Available ? "舟册上只有船号。先替镇里重开水路。" : chapter switch {
                    2 => "七下收工铃，架上六面牌。数一数空格。",
                    3 => "无灯船号：苇七。系紧缆绳，牵它回来。",
                    _ => "暗点在右上。对照水面，上下倒转、左右不变。"
                };
                Label(881,395,306,clue,small,84);
            }
            else if (chapter == 3) DrawShoreLesson();
            else DrawStarLesson();
        }

        // Short looping diagrams use the character's selected bank and mirror passage.
        void DrawShoreLesson()
        {
            bool high = game.P.world.worldFlags.Contains("choice:C3-A");
            bool retreat = (int)(Time.unscaledTimeAsDouble * .75) % 2 != 0;
            TrialLine(877,222,312,160,new Color32(32,71,100,255));
            TrialLine(877,222,312,40,high ? Jade : Gold);
            TrialLine(877,342,312,40,high ? Gold : Jade);
            Label(882,270,156,"逆潮 · 回流区",body,50);
            TrialLine(1080,286,30,30,new Color32(235,104,73,255));
            TrialLine(1122,retreat ? high ? 232 : 352 : 291,20,20,Ink);
            TrialLine(1126,retreat ? high ? 236 : 356 : 295,12,12,Ivory);
            Label(881,397,306,(high ? "东泄口 · 青色上岸" : "西泄口 · 青色下岸") + "\n" +
                (retreat ? "锁红就撤上干岸，仍要躲扑击。" : "白点带着潮印接近红色司闸。"),small,95);
        }

        void DrawStarLesson()
        {
            bool high = game.P.world.worldFlags.Contains("choice:C4-A");
            int y = high ? 234 : 349;
            int phase = (int)(Time.unscaledTimeAsDouble * 1.2) % 3;
            var seal = new Color32(188,76,66,255);
            TrialLine(889,213,285,163,new Color32(55,47,88,255));
            TrialLine(907,286,36,24,seal);
            TrialLine(1008,high ? 259 : 213,24,117,seal);
            TrialLine(1008,y-15,24,30,Gold);
            TrialLine(1098,281,38,38,Jade);
            int x = phase == 0 ? 925 : phase == 1 ? 1020 : 1117;
            int py = phase == 2 ? 300 : y;
            TrialLine(x-10,py-10,20,20,Ink);
            TrialLine(x-6,py-6,12,12,Ivory);
            Label(881,397,306,(high ? "晨星台 · 上方亮口" : "暮星台 · 下方亮口") + "\n" +
                (phase == 0 ? "白点先离开旧脚位。" : phase == 1 ? "穿过金色亮口。" : "站上青盘等回刻，再攻核心。"),small,95);
        }
    }
}
