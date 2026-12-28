using DnfPixel.Combat;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        readonly BattleReport battleReport = new BattleReport();
        GUIStyle reportNumber, reportBadge, reportTip;
        BattleSimulation ReportScene => game?.Practice == null ? game?.Battle : null;

        void ObserveReport(CombatEvent e)
        {
            battleReport.Bind(ReportScene);
            battleReport.Read(e);
        }

        void TickReport(float dt)
        {
            battleReport.Bind(ReportScene);
            if (ReportScene != null && game.Running && focused && !controls.Paused)
                battleReport.Step(Mathf.Clamp(dt, 0, CombatFrameClock.MaxFrameMs / 1000f));
        }

        string ReportCause(string attack)
        {
            if (attack == "mine_vent") return "铜轨泄压";
            if (attack == "court_echo") return "逆时回刻";
            foreach (var a in config.enemyAttacks) if (a.id == attack) return a.name;
            return "敌方攻击";
        }

        void ReportInk(Rect rect, string text, GUIStyle style, Color color, float alpha)
        {
            var old = GUI.color;
            GUI.color = new Color(.05f, .04f, .09f, alpha);
            GUI.Label(new Rect(rect.x + 2, rect.y + 3, rect.width, rect.height), text, style);
            GUI.Label(new Rect(rect.x - 1, rect.y - 1, rect.width, rect.height), text, style);
            color.a = alpha;
            GUI.color = color;
            GUI.Label(rect, text, style);
            GUI.color = old;
        }

        // The two HUDs share damage feedback, but keep their own badges and panels.
        void DrawReport()
        {
            var b = ReportScene;
            if (b == null || !focused || controls.Paused || settingsOpen || Event.current.type != EventType.Repaint) return;
            var r = battleReport;
            r.Bind(b);
            if (reportBadge == null)
            {
                reportBadge = Style(23, Color.white);
                reportTip = Style(21, Ivory);
                reportBadge.alignment = TextAnchor.MiddleCenter;
                reportBadge.wordWrap = false;
                reportBadge.fontStyle = FontStyle.Bold;
            }
            if (game.Defeated && !game.Pending)
            {
                Panel(165,493,950,121);
                Label(188,501,906,$"最后受击 · {ReportCause(r.LastAttack)}     受击 {r.HitsTaken} 次     最长 {r.Best} 连击     破招 {r.Breaks} 次     精准防御 {r.Perfect} 次",small,34);
                Label(188,534,906,r.Advice(Tactics),reportTip,68);
                return;
            }
            if (!game.Running) return;
            // The foreman uses the entire hint row, including a rail gauge at the right.
            int offset = b.EncounterId == "C2-04" ? 67 : 0;
            if (r.Combo >= 2)
            {
                float left = Mathf.Clamp01(1 - (b.ElapsedMs - r.LastHitMs) / BattleReport.WindowMs);
                ReportInk(new Rect(24,153+offset,156,42),r.Combo + " 连击",reportBadge,Gold,Mathf.Clamp01(left * 6));
                TrialLine(48,195+offset,Mathf.RoundToInt(108*left),3,Gold);
            }
            if (r.Notice != null)
                ReportInk(new Rect(1100,164+offset,156,42),r.Notice,reportBadge,r.NoticeGood ? Jade : Ivory,
                    Mathf.Clamp01((1.1f - r.NoticeAge) * 4));
            DrawDamage(b, Gold, new Color(1,.54f,.49f));
        }

        // Nominal visible crowns in atlas pixels, measured from the foot pivot. Do not
        // count raised weapons or use the full transparent 128 / 224 px animation cell.
        static int DamageHeight(BattleSimulation b, int actor)
        {
            if (actor < 0) return b.Summon == null ? 89 : 124;
            var foe = b.Enemies[actor].Definition;
            switch (foe.id)
            {
                case "court_keeper": return 170;
                case "mine_overseer": return 119;
                case "mine_shield": return 63;
                case "rift_siphon": case "court_scribe": case "court_mirror": return 97;
                default: return foe.kind == "boss" ? 141 : 83;
            }
        }

        const int DamageRise = 23;
        readonly GUIContent damageCaption = new GUIContent();

        // Reserve each label's short upward path only once. Expired hits, pause and HUD
        // changes must not pull the remaining numbers into newly vacant positions.
        void PlaceDamage(ref BattleReport.Pop p, int x, int y)
        {
            damageCaption.text = p.Label;
            int half = Mathf.CeilToInt(reportNumber.CalcSize(damageCaption).x * .5f) + 3;
            int best = int.MaxValue;
            for (int row = 0; row <= 2; row++)
            for (int step = 0; step <= 12; step++)
            {
                int dx = (step % 2 == 0 ? 1 : -1) * ((step+1)/2) * 16;
                int cx = Mathf.Clamp(x+dx, half+8, 1272-half);
                int cy = Mathf.Clamp(y-row*39, 226+DamageRise, 557);
                int cost = Mathf.Abs(cx-x) + Mathf.Abs(cy-y);
                if (cost >= best) continue;
                for (int k=0; k<battleReport.Count; k++)
                {
                    var prev = battleReport.Numbers[k];
                    if (prev.HalfWidth == 0 || Mathf.Abs(prev.LabelX-cx) >= half+prev.HalfWidth) continue;
                    int gap = cy-prev.LabelY;
                    // The older label is already rising. A new one above it needs extra room.
                    if (gap < 30 && gap > -(30+DamageRise)) cost += 1000;
                }
                if (cost >= best) continue;
                best = cost;
                p.LabelX = cx; p.LabelY = cy;
                if (cost == 0) break;
            }
            p.HalfWidth = half;
        }

        // A four-point glint follows the *victim*, even for a single pulse that hits
        // several enemies. Player hurt / guard effects belong to MonsterSkillFx.
        void DamageGlint(int x, int y, float age, Color tint)
        {
            float t = Mathf.Clamp01(age / .15f);
            int r = 3 + Mathf.RoundToInt(15*t), n = 2 + Mathf.RoundToInt(9*(1-t));
            tint.a = 1-t*t;
            FRect(x-r-n, y-1, n, 3, tint); FRect(x+r, y-1, n, 3, tint);
            FRect(x-1, y-r-n, 3, n, tint); FRect(x-1, y+r, 3, n, tint);
            if (age >= .067f) return;
            FRect(x-7,y-1,15,3,Color.white); FRect(x-1,y-6,3,13,Color.white);
            FRect(x-3,y-3,7,7,Color.white);
        }

        void DrawDamage(BattleSimulation b, Color hit, Color hurt)
        {
            if (battleReport.Count == 0) return;
            if (reportNumber == null)
            {
                reportNumber = Style(25, Color.white);
                reportNumber.alignment = TextAnchor.MiddleCenter;
                reportNumber.wordWrap = false;
                reportNumber.fontStyle = FontStyle.Bold;
            }
            for (int i=0; i<battleReport.Count; i++)
            {
                ref var p = ref battleReport.Numbers[i];
                int h = DamageHeight(b,p.Actor), x = BellScreenX(p.WorldX);
                if (p.HalfWidth == 0) PlaceDamage(ref p,x,BellScreenY(p.WorldY-h)-17);
                if (p.Actor >= 0 && p.Age < .15f)
                    DamageGlint(x,BellScreenY(p.WorldY-h*.51f),p.Age,hit);
            }
            for (int i=0; i<battleReport.Count; i++)
            {
                var p = battleReport.Numbers[i];
                float left = Mathf.Clamp01(1-p.Age/BattleReport.FloatLife);
                int y = p.LabelY - Mathf.RoundToInt(DamageRise*(1-left*left));
                Color ink = Color.Lerp(p.Actor < 0 ? hurt : hit, Color.white, .65f*Mathf.Clamp01(1-p.Age/.095f));
                ReportInk(new Rect(p.LabelX-p.HalfWidth,y-19,2*p.HalfWidth,38),p.Label,reportNumber,ink,
                    Mathf.Clamp01(left*3));
            }
        }
    }
}
