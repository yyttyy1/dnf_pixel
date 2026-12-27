using System;
using DnfPixel.Combat;

namespace DnfPixel.Adventure
{
    // Per visible enemy. A retry replaces the CombatEnemy, even at the same spawn slot.
    // No local clock: repeated draws of a paused tick must keep the same walk pose.
    internal sealed class EnemyPose
    {
        CombatEnemy subject;
        string lastAttack, pathSuffix;
        float x, y, time;
        int phase;
        bool walking, transitioning;

        public string Path { get; private set; }
        public string BasePath { get; private set; }
        public bool Boss { get; private set; }
        public int Row { get; private set; }
        public int Column { get; private set; }

        public static string SheetPath(string id)
        {
            switch (id)
            {
                case "mine_shield": case "mine_slinger": case "mine_overseer": return "P4/beast2/" + id;
                case "rift_siphon": case "rift_warden": case "rift_lockmaster": return "P4/beast3/" + id;
                case "court_mirror": case "court_scribe": case "court_keeper": return "P4/beast4/" + id;
                default: return "P4/beast1/" + id;
            }
        }

        public void Read(CombatEnemy enemy, float elapsedMs)
        {
            var id = enemy.Definition.id;
            if (enemy != subject || elapsedMs < time)
            {
                subject = enemy;
                BasePath = SheetPath(id);
                Boss = enemy.Definition.kind == "boss";
                lastAttack = pathSuffix = null;
                walking = transitioning = false;
                time = elapsedMs;
                phase = enemy.Phase;
            }
            if (elapsedMs != time)
                walking = x != enemy.X || y != enemy.Y;
            x = enemy.X; y = enemy.Y; time = elapsedMs;

            if (enemy.State != EnemyState.Staggered) transitioning = false;
            else if (enemy.Phase > phase) transitioning = true;
            phase = enemy.Phase;
            // Recovery clears CurrentAttack; remember the actual cast, not its rotation index.
            if (enemy.CurrentAttack != null) lastAttack = enemy.CurrentAttack.id;
            if (enemy.State == EnemyState.Approaching || enemy.State == EnemyState.Staggered) lastAttack = null;

            string suffix = phase > 1 ? "_p2" : "";
            switch (lastAttack)
            {
                case "gate_slam": suffix = phase > 1 ? "_p2_slam" : "_slam"; break;
                case "gate_wall_charge": suffix = "_p2_wall"; break;
                case "rift_flood": suffix = "_flood"; break;
                case "rift_reflux": suffix = phase > 1 ? "_p2_reflux" : "_reflux"; break;
                case "court_drain": suffix = phase > 1 ? "_p2_drain" : "_drain"; break;
                case "court_seal": suffix = phase > 1 ? "_p2_seal" : "_seal"; break;
            }

            Column = Frame(enemy.StateProgress);
            switch (enemy.State)
            {
                case EnemyState.Warning:
                    Row = 2;
                    if (id == "stone_thrower") Column = StoneGrip(enemy.StateMs);
                    break;
                case EnemyState.Attacking: Row = 3; break;
                case EnemyState.Recovering: Row = 4; break;
                case EnemyState.Staggered:
                    Row = 5;
                    if (id == "gatekeeper")
                    {
                        if (transitioning) { suffix = "_extra"; Row = 0; }
                        else if (enemy.ChargeHitWall || enemy.StateDurationMs >= 2000) suffix = "_extra";
                        else if (enemy.StateDurationMs == 1800) { suffix = "_extra"; Row = phase; }
                    }
                    break;
                default:
                    Row = walking ? 1 : 0;
                    int duration = Boss ? 800 : walking ? 640 : id == "stone_thrower" ? 1200 : 960;
                    Column = Frame(elapsedMs % duration / duration);
                    if (id == "gatekeeper" && enemy.FlashMs > 0)
                    {
                        suffix = "_extra";
                        Row = phase + 2;
                        Column = Frame(1 - enemy.FlashMs / 320f);
                    }
                    break;
            }
            if (suffix == pathSuffix) return;
            pathSuffix = suffix;
            Path = BasePath + suffix;
        }

        static int Frame(float progress) => Math.Max(0, Math.Min(7, (int)(progress * 8)));

        // First frame without the rock is exactly the launch tick of MonsterSkillFx.
        static int StoneGrip(float t) => t < 90 ? 0 : t < 180 ? 1 : t < 285 ? 2 : t < 380 ? 3 :
            t < 450 ? 4 : t < 540 ? 5 : t < 675 ? 6 : 7;
    }
}
