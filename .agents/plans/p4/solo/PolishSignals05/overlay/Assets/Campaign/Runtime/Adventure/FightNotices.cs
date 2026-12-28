using DnfPixel.Combat;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // Enemy timing belongs to the target frame. The arena carries the mechanics.
        readonly struct NoticeSkin
        {
            internal readonly int Theme;
            internal readonly Color Ink, Paper, Light, Safe, Heat;
            internal NoticeSkin(int theme, Color ink, Color paper, Color light, Color safe, Color heat)
            { Theme=theme; Ink=ink; Paper=paper; Light=light; Safe=safe; Heat=heat; }
        }

        static readonly NoticeSkin[] NoticeSkins = {
            new NoticeSkin(0, new Color32(16,13,28,231), new Color32(255,247,214,255),
                new Color32(255,216,126,255), new Color32(99,223,255,255), new Color32(255,121,81,255)),
            new NoticeSkin(1, new Color32(23,46,46,236), new Color32(255,244,204,255),
                new Color32(255,206,105,255), new Color32(180,223,91,255), new Color32(255,163,130,255)),
            new NoticeSkin(2, new Color32(8,12,30,235), new Color32(241,252,255,255),
                new Color32(255,200,84,255), new Color32(76,245,252,255), new Color32(255,149,163,255))
        };

        void NoticePlate(NoticeSkin s, int x, int y, int w, int h, string text, int size, Color accent, float bar=-1)
        {
            int cut = s.Theme == 2 ? 10 : s.Theme == 1 ? 6 : 4;
            FRect(x,y+cut,w,h-2*cut,s.Ink);
            FRect(x+cut,y,w-cut-(s.Theme==2 ? 0 : cut),cut,s.Ink);
            FRect(x+(s.Theme==2 ? 0 : cut),y+h-cut,w-cut-(s.Theme==2 ? 0 : cut),cut,s.Ink);
            if (s.Theme == 0)
            {
                FRect(x,y+6,2,h-12,accent); FRect(x+w-2,y+6,2,h-12,accent);
                FRect(x+4,y+h/2-2,4,4,accent); FRect(x+w-8,y+h/2-2,4,4,accent);
            }
            else if (s.Theme == 1)
            {
                FRect(x+6,y+6,4,6,accent); FRect(x+10,y+4,4,4,accent);
                FRect(x+w-10,y+h-12,4,6,accent); FRect(x+w-14,y+h-8,4,4,accent);
            }
            else
            {
                FRect(x+4,y+4,6,6,s.Ink); FRect(x+w-10,y+h-10,6,6,s.Ink);
                FRect(x+10,y,22,2,accent); FRect(x+w-32,y+h-2,22,2,accent);
            }
            if (bar >= 0)
            {
                int n = Mathf.RoundToInt((w-32)*Mathf.Clamp01(bar));
                if (n>0) FRect(x+16,y+h-4,n,3,accent);
            }
            FText(x+14,y,w-28,h-2,text,size,accent,TextAnchor.MiddleCenter,size>=20);
        }

        void FightNotices(int theme)
        {
            var battle = game.Battle;
            if (battle == null) return;
            var skin = NoticeSkins[theme];
            if (battle.RoomActive)
            {
                // Reuse the target already selected by ReadFight for this repaint.
                if (fightRead.Boss)
                {
                    var boss = fightRead.Target;
                    BossTiming(battle,boss,skin);
                    if (battle.EncounterId == "C1-04") BellMarkers(battle,boss);
                    if (boss == battle.MineForeman) MineMarkers(battle,boss,skin);
                    if (game.ClockFight && game.First.BellAvailable && (boss.IsWarning || boss.IsAttacking) &&
                        keys.Profile.GetKey(Interact) != DnfPixel.Input.InputKey.None)
                        NoticeCaption(14,118,220,Key(Interact) + " 敲钟",skin.Safe,TextAnchor.MiddleLeft);
                }
                if (prefs != null && infoUntil > Now)
                    NoticeCaption(854,120,402,prefs.Message,skin.Paper,TextAnchor.MiddleRight);
            }
            NoticeReport(battle,skin);
        }

        void NoticeCaption(int x, int y, int w, string text, Color ink, TextAnchor align)
        {
            FText(x+2,y+2,w,28,text,16,Ink,align,true);
            FText(x,y,w,28,text,16,ink,align,true);
        }

        // Amber travels inward to impact. A broken guard unwinds outward in the
        // opposite colour. Only one active timer: the echo follows the seal.
        void BossTiming(BattleSimulation battle, CombatEnemy boss, NoticeSkin skin)
        {
            float fill;
            bool open = false;
            if (boss.IsWarning) fill = boss.WarningProgress;
            else if (battle.CourtEchoPending && boss == battle.CourtKeeper)
                fill = 1f - battle.CourtEchoMs / 1200f;
            // The Keeper can stagger on a phase change without opening the core.
            else if (boss == battle.CourtKeeper ? battle.CourtCoreOpen :
                     boss.State == EnemyState.Staggered && battle.BellStep != GateBellStep.Lure)
            {
                open = true;
                fill = 1f - boss.StateProgress;
            }
            else return;

            // Lower edges of ForgeTarget, GroveFoe and NeonTarget respectively.
            int cx = skin.Theme == 1 ? 698 : 640;
            int y = skin.Theme == 0 ? 72 : skin.Theme == 1 ? 74 : 78;
            const int wing = 80;
            int n = 2 * Mathf.RoundToInt(wing * .5f * Mathf.Clamp01(fill));
            Color tint = open ? skin.Safe : fill >= .75f ? skin.Heat : skin.Light;
            FRect(cx-wing-8,y,2*wing+16,8,skin.Ink);
            FRect(cx-8,y+8,16,2,skin.Ink);
            FRect(cx-4,y+10,8,2,skin.Ink);
            for (int side=-1; side<=1; side+=2)
            {
                int x = side < 0 ? cx-wing-6 : cx+wing+6-n;
                FRect(x,y+2,n,4,tint);
                if (n > 0) FRect(side < 0 ? x+n-2 : x,y+2,2,4,skin.Paper);
            }
            FRect(cx-4,y+2,8,4,tint);
            FRect(cx-2,y+6,4,2,tint);
            FRect(cx-2,y+2,4,2,skin.Paper);
        }

        void NoticeReport(BattleSimulation b, NoticeSkin s)
        {
            var r=battleReport;
            r.Bind(b);
            if (r.Combo>=2)
                NoticePlate(s,14,162,156,42,$"{r.Combo} 连击",23,s.Light,1-(b.ElapsedMs-r.LastHitMs)/BattleReport.WindowMs);
            if (r.Notice!=null)
                NoticePlate(s,1110,162,156,42,r.Notice,21,r.NoticeGood ? s.Safe : s.Heat);
            DrawDamage(b,s.Light,s.Heat);
        }

        void BellMarkers(BattleSimulation battle, CombatEnemy boss)
        {
            switch (battle.BellStep)
            {
                case GateBellStep.Lure:
                    bool aligned = Mathf.Abs(battle.Y-battle.BellY) <= BattleSimulation.BellLaneHalf;
                    BellTarget(battle,aligned ? Jade : Gold,true);
                    break;
                case GateBellStep.Locked:
                    if (boss.IsWarning || boss.IsAttacking)
                        BellTarget(battle,battle.BellAligned ? Jade : Gold,false);
                    break;
                case GateBellStep.Quake:
                    if (boss.IsWarning || boss.IsAttacking) BellFault(battle,boss);
                    break;
                default:
                    if (battle.BellPreview && !boss.IsWarning && !boss.IsAttacking) BellTarget(battle,Gold,true);
                    break;
            }
        }

        void MineMarkers(BattleSimulation battle, CombatEnemy boss, NoticeSkin s)
        {
            bool warning = battle.MineVenting && battle.MineVentResponse == MineResponse.None;
            if (!warning && (!battle.MinePinPresent || battle.MineHammerStopped)) return;
            Color hot = new Color32(255, 113, 75, 255);
            float px = Screen.height / (64f * stage.orthographicSize * GUI.matrix.m00);
            const float back = BattleSimulation.Back, front = BattleSimulation.Front;
            float Floor(float y) => 360 + (y - BattleSimulation.Height / 2) * px;
            float Mini(float y) => 165 + (y - back) * 36 / (front - back);
            float Across(float x) => 640 + (x - BattleSimulation.Width / 2) * px;

            void Mark(float x, float y, float w, float h, Color ink)
            {
                FRect(Mathf.RoundToInt(x),Mathf.RoundToInt(y),Mathf.RoundToInt(w),Mathf.RoundToInt(h),ink);
            }
            void Rail(float from, float to, bool hazard)
            {
                if (to <= from) return;
                Color c = hazard ? hot : Jade;
                // MineCues draws the actual lanes behind the actors; keep only the inset here.
                Mark(970, Mini(from), 108, Mini(to)-Mini(from), c * new Color(1,1,1,.72f));
            }

            FRect(962,160,124,46,s.Ink);
            if (warning)
            {
                float lo = Mathf.Clamp(boss.TargetY - BattleSimulation.MineCoolRadius, back, front);
                float hi = Mathf.Clamp(boss.TargetY + BattleSimulation.MineCoolRadius, back, front);
                Rail(back, lo, !battle.MineInnerVent);
                Rail(lo, hi, battle.MineInnerVent);
                Rail(hi, front, !battle.MineInnerVent);
                int exit = battle.MineExitDirection;
                if (exit != 0)
                {
                    // The two chevrons point at a reachable safe rail, even at either depth limit.
                    float x = Across(battle.X) + (battle.X < boss.X ? -45 : 45);
                    float y = Floor(battle.Y) - 17;
                    void Arrows(Color color, float edge)
                    {
                        for (int j = 0; j < 2; j++)
                        for (int i = -4; i <= 4; i++)
                        {
                            float row = y + exit * (j * 13 - Mathf.Abs(i) * 2);
                            Mark(x + i*2 - 3 - edge,row - 1 - edge,6 + 2*edge,4 + 2*edge,color);
                        }
                    }
                    Arrows(Ink,2);
                    Arrows(Jade,0);
                }
            }
            else
            {
                float x = Across(BattleSimulation.MinePinX);
                float y = Floor(battle.MinePinY);
                Color bar = battle.MinePinLocked ? Jade : Gold;
                Mark(x - 31, y-2, 12, 4, bar); Mark(x + 19, y-2, 12, 4, bar);
                Mark(970, Mini(battle.MinePinY)-2, 108, 4, bar);
                Mark(970, Mini(boss.Y)-1, 108, 2, hot);
            }
            Mark(964, Mini(battle.Y)-4, 120, 8, Ink);
            Mark(967, Mini(battle.Y)-2, 114, 4, Color.white);
        }
    }
}
