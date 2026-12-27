using DnfPixel.Combat;
using DnfPixel.Input;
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

        // Reserve the top corners for streak and defence. Floating values use the strip
        // below chapter hints, picking the nearest free column away from high heads/labels.
        void DrawReport()
        {
            var b = ReportScene;
            if (b == null || !focused || controls.Paused || settingsOpen || Event.current.type != EventType.Repaint) return;
            var r = battleReport;
            r.Bind(b);
            if (reportNumber == null)
            {
                reportNumber = Style(28, Color.white);
                reportBadge = Style(23, Color.white);
                reportTip = Style(21, Ivory);
                reportNumber.alignment = reportBadge.alignment = TextAnchor.MiddleCenter;
                reportNumber.wordWrap = reportBadge.wordWrap = false;
                reportNumber.fontStyle = reportBadge.fontStyle = FontStyle.Bold;
            }
            if (game.Defeated && !game.Pending)
            {
                Panel(165,493,950,121);
                Label(188,501,906,$"最后受击 · {ReportCause(r.LastAttack)}     受击 {r.HitsTaken} 次     最长 {r.Best} 连击     破招 {r.Breaks} 次     精准防御 {r.Perfect} 次",small,34);
                Label(188,534,906,r.Advice(Key(InputActionId.Guard),Key(InputActionId.Break),Key(InputActionId.Jump)),reportTip,68);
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
            if (r.Count == 0) return;
            const float scale = 720f / BattleSimulation.Height;
            int used = offset == 0 ? 0 : ((r.Combo >= 2 ? 3 : 0) | (r.Notice == null ? 0 : 3 << 10));
            for (int i = r.Count-1; i >= 0; --i)
            {
                var pop = r.Numbers[i];
                float best = float.PositiveInfinity;
                int column = -1;
                for (int k = 0; k < 12; k++)
                {
                    if ((used & (1 << k)) != 0) continue;
                    float x = 90 + k * 100;
                    float cost = Mathf.Abs(x - pop.WorldX * scale);
                    if (cost >= best) continue;
                    foreach (var foe in b.Enemies)
                        if (foe.IsAlive && foe.Y * scale < 544 && foe.Definition.kind == "boss" &&
                            Mathf.Abs(x - foe.X * scale) < 178) { cost = float.PositiveInfinity; break; }
                    if ((b.Y - b.JumpHeight) * scale < 430 && Mathf.Abs(x - b.X * scale) < 108) continue;
                    if (cost < best) { best = cost; column = k; }
                }
                if (column < 0) continue;
                used |= 1 << column;
                float t = Mathf.Clamp01(pop.Age / BattleReport.FloatLife);
                float y = 223 + Mathf.Round(31 * (1 - t) * (1 - t));
                ReportInk(new Rect(42 + 100 * column,y,96,40),pop.Label,reportNumber,
                    pop.Actor < 0 ? new Color(1,.54f,.49f) : Gold,Mathf.Clamp01((1 - t) * 3));
            }
        }
    }
}
