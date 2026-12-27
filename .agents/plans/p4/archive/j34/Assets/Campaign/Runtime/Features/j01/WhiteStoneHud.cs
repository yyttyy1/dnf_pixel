using System;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        Texture2D j01Field, j01Markers, j01Guard;
        double j01NextPath;

        string GateAdvice()
        {
            if (!game.GateLead || (game.Message != "新档" && game.Message != "已读取存档")) return game.Message;
            return "青棠：巡山偶守着门外的白石。先看它脚下。";
        }

        void DrawGateLead(string journalSite = null)
        {
            if (Event.current.type != EventType.Repaint) return;
            var gate = Array.Find(mapSites, p => p.id == (journalSite ?? game.TrackedSite ?? (world.Destination >= 0 ? "south_ring" : "gate")));
            var lens = world.Nav.Lens;
            int tx = (gate.x - lens.X)*2, ty = (gate.y - lens.Y)*2;
            // Share GuideHud's mask, search and last result. A marker is never a move command.
            if (world.Near != gate.id)
            {
                if (guideDestination != gate.id || guideBridge != world.Visual.BridgeOpen || Now >= j01NextPath)
                {
                    UpdateGuidePath(gate.id, gate.x, gate.y);
                    j01NextPath = Now + .2;
                }
                var path = guidePath.Points;
                for (int i = path.Count - 1; i >= 0; i -= 4)
                {
                    int x = (path[i] % TownWalkV02.Width - lens.X)*2;
                    int y = (path[i] / TownWalkV02.Width - lens.Y)*2;
                    if (x < 12 || x > 1268 || y < 92 || y > 705) continue;
                    if (Math.Abs(x - lens.FootX*2) < 38 && Math.Abs(y - lens.FootY*2) < 44) continue;
                    TrialLine(x-6,y-4,12,9,Ink);
                    TrialLine(x-4,y-2,8,5,Gold);
                }
            }
            if (tx < 26 || tx > 1254 || ty < 122 || ty > 705) return;
            for (int i = 0; i < 4; ++i)
            {
                int r = 15 - i*4;
                TrialLine(tx-r-2,ty-23+i*4,r*2+4,7,Ink);
                TrialLine(tx-r,ty-22+i*4,r*2,4,Gold);
            }
        }

        void DrawTrailWorld()
        {
            if (Event.current.type != EventType.Repaint) return;
            if (!j01Field) j01Field = Resources.Load<Texture2D>("P4/monsters/field");
            if (!j01Markers) j01Markers = Resources.Load<Texture2D>("P4/j01/markers");
            if (!j01Guard) j01Guard = Resources.Load<Texture2D>(EnemyPose.SheetPath("watcher_guard"));
            var trail = game.Trail;
            GUI.DrawTexture(new Rect(0,0,1280,720), j01Field);
            void Marker(int i, int x, int y) => GUI.DrawTextureWithTexCoords(
                new Rect(x*2-48,y*2-92,96,96),j01Markers,new Rect(i/3f,0,1/3f,1),true);
            Marker(0,WhiteStoneTrail.SignX,WhiteStoneTrail.SignY);
            Marker(1,WhiteStoneTrail.LampX,WhiteStoneTrail.LampY);
            Marker(2,WhiteStoneTrail.StoneX,WhiteStoneTrail.StoneY);
            bool east = trail.PatrolMs >= 1920;
            int frame = (int)(trail.PatrolMs / 80) % 8;
            int guardX = 501 + (int)(Math.Abs(trail.PatrolMs - 1920) / 24);
            int guardY = 265 - (guardX - 501) / 4;
            TrialLine(guardX*2-44,guardY*2-5,88,10,new Color32(50,32,42,80));
            GUI.DrawTextureWithTexCoords(new Rect(guardX*2-96,guardY*2-170,192,192),j01Guard,
                new Rect((frame + (east ? 1 : 0))/8f,4/6f,east ? -1/8f : 1/8f,1/6f),true);
            canvas.DrawWalker(world,2*(int)Math.Round(trail.X),2*(int)Math.Round(trail.Y));
        }

        void DrawTrailHud()
        {
            var trail = game.Trail;
            Panel(18,16,670,68);
            Label(38,29,350,"暮铃山道   /   白石坡",title);
            Label(397,29,275,"走近东侧白石",small);
            if (Button(907,24,145,world.Running ? "改步行" : "改跑步")) world.Running = !world.Running;
            if (Button(1060,24,192,Key(Pause) + "   暂停")) { controls.SetPaused(true); EnterPause(); return; }
            TrailTag(111,279,"南门",TrailStop.Sign);
            TrailTag(317,123,"残灯",TrailStop.Lamp);
            TrailTag(458,157,"白石",TrailStop.Stone);
            Panel(18,634,1244,74);
            string text = trail.Near switch {
                TrailStop.Stone => "巡山偶在石阶上来回走动。准备好了再接战。",
                TrailStop.Sign => "沿木牌的方向回镇，稍后仍能从南门上山。",
                TrailStop.Lamp when trail.Inspected => "灯罩上有一道和盾沿齐高的裂口。前面断了路，沿坡下去吧。",
                TrailStop.Lamp => "这盏灯早就熄了。罩子上似乎有道裂口……",
                _ => trail.Inspected ? "坡上没有通路。往东去白石，或到西南木牌回镇。" :
                    "北侧缓坡可以调查残灯，西南木牌可以回镇。"
            };
            Label(39,640,827,text,body,60);
            string prompt = trail.Prompt(keys);
            if (prompt == null)
                Label(875,650,363,Key(MoveLeft)+"  "+Key(MoveUp)+"  "+Key(MoveDown)+"  "+Key(MoveRight)+"   移动",small);
            else if (Button(882,646,357,prompt,true)) { world.TouchTrail(); SyncPanel(); DrawStage(); }
        }

        void TrailTag(int x, int y, string name, TrailStop stop)
        {
            // Keep the western label off the hero when walking back past the sign.
            if (Math.Abs(game.Trail.X-x) < 48 && Math.Abs(game.Trail.Y-y-24) < 43)
                y = (int)game.Trail.Y - 68;
            Panel(x*2-43,y*2-17,86,34);
            Label(x*2-22,y*2-17,66,name,game.Trail.Near == stop ? small : body,34);
        }
    }
}
