using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    // Decorations only. The view keeps its exact warning masks; the simulation owns all contacts.
    internal sealed class MonsterSkillFx : IDisposable
    {
        [Serializable] sealed class Catalog { public Clip[] clips = null; }
        [Serializable] sealed class Clip
        {
            public string id = null;
            public int ms = 0;
            public int[] frames = null; // start ms, left, bottom, width, height, pivot X, pivot Y from top
            public int[] pins = null;   // warning ms * 8, right-facing offset from feet (Y down)
            [NonSerialized] public Sprite[] sprites;
        }

        const string Path = "P4/monsterfx/";
        const int Foreground = 1850;
        readonly Transform root;
        readonly Dictionary<string, Clip> clips = new Dictionary<string, Clip>();
        readonly List<SpriteRenderer> pool = new List<SpriteRenderer>();
        int used;
        CombatEnemy[] room;
        string reaction;
        float at, hitX, hitY;
        bool pending, mirror;

        public MonsterSkillFx(Transform parent)
        {
            root = new GameObject("Mountain attack effects").transform;
            root.SetParent(parent, false);
            var atlas = Resources.Load<Texture2D>(Path + "mountain");
            var data = Resources.Load<TextAsset>(Path + "cues");
            if (!data || !atlas || atlas.width != 2048 || atlas.height != 1024) return;
            atlas.filterMode = FilterMode.Point;
            atlas.wrapMode = TextureWrapMode.Clamp;
            foreach (var c in JsonUtility.FromJson<Catalog>(data.text).clips)
            {
                var f = c.frames;
                c.sprites = new Sprite[f.Length / 7];
                for (int i = 0; i < f.Length; i += 7)
                {
                    var rect = new Rect(f[i+1], f[i+2], f[i+3], f[i+4]);
                    var pivot = new Vector2(f[i+5] / rect.width, 1 - f[i+6] / rect.height);
                    c.sprites[i/7] = Sprite.Create(atlas, rect, pivot, 32, 0, SpriteMeshType.FullRect);
                }
                clips.Add(c.id, c);
            }
        }

        // Observed after settlement via Campaign.Signal. Never consume the shared event queue.
        public void Signal(CombatEvent e)
        {
            if (e.Type == CombatEventType.PlayerHurt) reaction = "strike";
            else if ((e.Type == CombatEventType.Blocked || e.Type == CombatEventType.PerfectBlocked)
                     && e.SourceId == "player") reaction = "guard";
            else return;
            pending = true;
            hitX = e.X;
            hitY = e.Y;
        }

        public void Draw(BattleSimulation battle, bool stopped)
        {
            if (clips.Count == 0 || battle == null || !battle.RoomActive)
            {
                Clear();
                return;
            }
            if (room != battle.Enemies)
            {
                if (!pending) reaction = null;
                room = battle.Enemies;
            }
            // Enemy state time already includes hit-stop and pause. Repaint the current snapshot
            // even when stopped: retrying a room must not leave the last cast on screen.
            int previous = used;
            used = 0;
            // Casts belong to the mountain; the player's hit spark and guard arc are
            // shared responses in every chapter, triggered only by settled events.
            if (battle.EncounterId.Length == 0 || battle.EncounterId.StartsWith("C1-", StringComparison.Ordinal))
                foreach (var e in room) if (e.IsAlive) DrawEnemy(e);
            float heroScale = battle.Summon == null ? LayeredHeroSprites.SwordsmanScale : 1f;
            if (pending)
            {
                pending = false;
                mirror = battle.Facing > 0;
                // Events carry ground Y. Snapshot the contact once; jump height is in world pixels.
                if (battle.Summon == null)
                {
                    // J51 guard hands sit ~30 px forward and 48 px high. The arc itself extends forward.
                    hitY -= battle.JumpHeight + 48f * heroScale;
                    if (reaction == "guard") hitX += battle.Facing * 18f * heroScale;
                }
                else hitY -= 56f;
                at = battle.ElapsedMs;
            }
            if (reaction != null)
            {
                float age = battle.ElapsedMs-at;
                if (age < 0 || age >= clips[reaction].ms) reaction = null;
                else Play(reaction, age, hitX, hitY, mirror, Foreground+3, heroScale);
            }
            HideTo(previous);
        }

        void DrawEnemy(CombatEnemy e)
        {
            float t = e.StateMs;
            int d = e.ChargeDirection < 0 ? -1 : 1;
            int behind = Mathf.RoundToInt(e.Y)*3;
            if (e.State == EnemyState.Staggered)
            {
                if (e.ChargeHitWall)
                {
                    Play("recoil", t, e.X+d*e.Radius, e.Y-52, d<0);
                    Play("giddy", t, e.X, e.Y-155, d<0);
                }
                else Play("broken", t, e.X, e.Y-(e.Definition.kind == "boss" ? 82 : 47), d<0);
                return;
            }

            // EnemyBrain clears CurrentAttack on entering recovery. The five moves have unique
            // recovery durations within each enemy, so this also works across skipped frames.
            var attack = e.CurrentAttack;
            if (e.State == EnemyState.Recovering)
                foreach (var a in e.Attacks) if (a.recoveryMs == e.StateDurationMs) { attack = a; break; }
            if (attack == null) return;
            if (e.IsWarning)
            {
                // Weapon glints sit on the caster. Keep a nearer actor in front of
                // them, reserving the foreground for the moving rock and contacts.
                int weapon = behind + 2;
                float left = e.StateDurationMs-t;
                switch (attack.id)
                {
                    case "watcher_charge": Pin("flint", left, e, d, weapon); break;
                    case "gate_charge": Pin("latch", left, e, d, weapon); break;
                    case "gate_wall_charge": Pin("split", left, e, d, weapon); break;
                    case "gate_slam":
                        Pin("crown", left-90, e, d, weapon);
                        Pin("drop", left, e, d, behind);
                        break;
                    case "thrower_stone":
                        Pin("quartz", left-300, e, d, weapon);
                        if (left <= 300) Flight(e, d, 300-left);
                        break;
                }
                return;
            }
            if (attack.id == "thrower_stone")
            {
                if (e.IsAttacking) Flight(e, d, 300);
                else Play("geode", t, e.TargetX, e.TargetY, d<0);
            }
            else if (attack.id == "gate_slam")
            {
                // First AdvanceAttack resolves the area, not the preceding state transition.
                if (!e.AttackResolved) return;
                float age = e.IsAttacking ? Mathf.Max(0, t-BattleSimulation.TickMs) :
                    t+attack.activeMs-BattleSimulation.TickMs;
                Play("fault", age, e.TargetX, e.TargetY, d<0, 1);
                Play("anvil", age, e.TargetX, e.TargetY, d<0);
            }
            else if (attack.shape == "line")
            {
                string trail = attack.id == "watcher_charge" ? "pennant" :
                    attack.id == "gate_charge" ? "braid" : "shred";
                Play(e.IsAttacking ? trail : "brake", t, e.X, e.Y, d<0, behind);
            }
        }

        void Flight(CombatEnemy e, int d, float ms)
        {
            // Begin at the last held pose retained by the sprite sheet, then join the full arc.
            var pins = clips["quartz"].pins;
            float u = ms/300f, sx = e.X+d*pins[pins.Length-2], sy = e.Y+pins[pins.Length-1];
            Play("cast", ms, sx, sy, d<0, Mathf.RoundToInt(e.Y)*3 + 2);
            sx = Mathf.Lerp(sx, e.X+d*37, ms/30);
            sy = Mathf.Lerp(sy, e.Y-73, ms/30);
            float x = Mathf.Lerp(sx, e.TargetX, u);
            float y = Mathf.Lerp(sy, e.TargetY-10, u)-280*u*(1-u);
            Play("stone", (int)(u*8)%8, x, y, d>0, Foreground+1);
        }

        void Pin(string name, float remaining, CombatEnemy e, int d, int order)
        {
            var c = clips[name];
            if (remaining <= 0 || remaining > c.ms) return;
            int i = c.pins.Length-3;
            while (i > 0 && c.pins[i] > e.StateMs*8) i -= 3;
            Play(name, c.ms-remaining, e.X+d*c.pins[i+1], e.Y+c.pins[i+2], d<0, order);
        }

        void Play(string name, float ms, float x, float y, bool flip, int order = Foreground, float scale = 1f)
        {
            var c = clips[name];
            if (ms < 0 || ms >= c.ms) return;
            int index = c.sprites.Length-1;
            while (index > 0 && c.frames[7*index] > ms) --index;
            if (pool.Count == used)
            {
                var item = new GameObject("Mountain cue").AddComponent<SpriteRenderer>();
                item.transform.SetParent(root, false);
                pool.Add(item);
            }
            var view = pool[used++];
            view.enabled = true;
            view.sortingOrder = order;
            view.transform.position = CombatSliceView.Position(x,y);
            view.transform.localScale = new Vector3(scale,scale,1);
            view.flipX = flip;
            view.sprite = c.sprites[index];
        }

        void HideTo(int count)
        {
            for (int i = used; i < count; i++) pool[i].enabled = false;
        }

        public void Clear()
        {
            int previous = used;
            used = 0;
            HideTo(previous);
            room = null;
            pending = false;
            reaction = null;
        }

        public void Dispose()
        {
            Clear();
            foreach (var c in clips.Values)
                foreach (var s in c.sprites) if (s) Object.Destroy(s);
            clips.Clear();
            if (root) Object.Destroy(root.gameObject);
        }
    }
}
