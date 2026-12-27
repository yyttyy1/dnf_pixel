using DnfPixel.Combat;
using DnfPixel.MistCrossing;
using UnityEngine;
using static DnfPixel.MistCrossing.PilotEncounter;

namespace DnfPixel.Adventure
{
    internal sealed partial class CombatSliceView
    {
        const int PilotWidth = 192, PilotHeight = 160;
        readonly Sprite[] pilotSprites = new Sprite[64];
        Texture2D pilotAtlas;

        Sprite PilotSprite(int pose)
        {
            if (pilotSprites[pose]) return pilotSprites[pose];
            if (!pilotAtlas) pilotAtlas = Resources.Load<Texture2D>("P4/MistCrossing/pilot");
            if (!pilotAtlas || pilotAtlas.width != PilotWidth * 8 || pilotAtlas.height != PilotHeight * 8)
                return enemyFallback;
            var rect = new Rect(PilotWidth * (pose % 8), PilotHeight * (7 - pose / 8), PilotWidth, PilotHeight);
            return pilotSprites[pose] = Sprite.Create(pilotAtlas, rect, new Vector2(.5f, 12f / PilotHeight),
                32, 0, SpriteMeshType.FullRect);
        }

        internal void ReleasePilotArt()
        {
            foreach (var frame in pilotSprites) if (frame) Object.Destroy(frame);
        }

        internal void DrawPilot(PilotBattle battle, bool stopped, WornAppearance worn)
        {
            var room = battle.Room;
            DrawHero(room, worn);
            EnsureEnemies(1);
            for (int i = 1; i < enemyViews.Count; i++) DrawEnemy(enemyViews[i], null, room.ElapsedMs);
            var v = enemyViews[0];
            v.Warning.enabled = v.Edge.enabled = false;
            v.Shadow.enabled = v.Body.enabled = battle.Boss.IsAlive;
            v.Body.sprite = PilotSprite(battle.Pilot.Pose);
            v.Body.flipX = battle.Pilot.Facing > 0;
            v.Body.sortingOrder = BossY * 3 + 1;
            v.Body.transform.position = v.Shadow.transform.position = Position(BossX, BossY);
            v.Shadow.transform.localScale = new Vector3(2, 1.25f, 1);
            v.Body.color = Color.Lerp(Color.white, new Color(1,.79f,.49f), Mathf.Clamp01(battle.Boss.FlashMs / 160f));
            chapterFx.Draw(room);
        }
    }

    public sealed partial class M4Game
    {
        internal void DrawPilotHud(PilotBattle battle)
        {
            var p = battle.Pilot;
            var room = battle.Room;
            float fit = Mathf.Min(Screen.width / 1280f, Screen.height / 720f);
            float scale = Screen.height / (stage.orthographicSize * 64f * fit);
            int X(int x) => Mathf.RoundToInt(640 + (x - BattleSimulation.Width / 2) * scale);
            int Y(int y) => Mathf.RoundToInt(360 + (y - BattleSimulation.Height / 2) * scale);
            Color hot = new Color32(255, 104, 80, 255);
            void Band(int top, int bottom, bool dashed, bool safe)
            {
                int l = X(Left), r = X(Right), a = Y(top), b = Y(bottom);
                var tint = safe ? Jade : dashed ? Gold : hot;
                TrialLine(l, a, r-l, b-a, new Color(tint.r, tint.g, tint.b, .11f));
                int step = dashed ? 16 : r-l;
                for (int i = l; i < r; i += step)
                {
                    int w = Mathf.Min(dashed ? 10 : step, r-i);
                    TrialLine(i, a, w, 3, tint);
                    TrialLine(i, b-2, w, 3, tint);
                }
                // Double inward chevrons mean the safe lane, not a second attack.
                if (safe) for (int i = l+16; i <= r-16; i += 112)
                    for (int d = -7; d <= 7; d++)
                    {
                        int dy = 12 - Mathf.Abs(d);
                        TrialLine(i+d, a+dy, 2, 3, Ivory);
                        TrialLine(i+d, b-dy-2, 2, 3, Ivory);
                    }
            }
            void Wave(int top, int bottom)
            {
                int l = X(Mathf.Max(Left, p.CrestX-CrestHalf)), r = X(Mathf.Min(Right, p.CrestX+CrestHalf));
                int a = Y(top), b = Y(bottom);
                TrialLine(l,a,r-l+1,b-a+1,new Color(1,.28f,.19f,.37f));
                int edge = p.Direction > 0 ? r : l;
                for (int y = a; y <= b; ++y)
                {
                    int x = edge - (Mathf.Abs((y-a)%18-9)+1)*p.Direction;
                    TrialLine(x-2,y,5,1,Ink);
                    TrialLine(x-1,y,3,1,Ivory);
                }
            }
            if (p.ShowLane) Band(p.LaneY-LaneHalf, p.LaneY+LaneHalf, p.Stage == PilotStage.Tilt, false);
            if (p.GapVisible) Band(p.GapY-GapHalf, p.GapY+GapHalf, false, true);
            if (p.Reflecting)
            {
                Wave(North, p.GapY-GapHalf-1);
                Wave(p.GapY+GapHalf+1, South);
            }
            else if (p.HasCrest) Wave(p.LaneY-LaneHalf, p.LaneY+LaneHalf);
            Panel(22,18,1236,111);
            Label(42,25,343,$"逆桨艄公  {p.Phase}相   {battle.Boss.Health:0}/{BossHp}",body);
            Label(402,25,340,$"生命 {room.Hp:0}   蓝量 {room.Mp:0}",body);
            Label(42,77,590,p.Hint,body);
            Label(660,77,575,Key(DnfPixel.Input.InputActionId.Interact) + "   " + p.SignalHint,small);
            ShowMobility(room);
        }
    }
}
