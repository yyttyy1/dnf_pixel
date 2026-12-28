using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    // Optional decoration. The existing cues own every danger mask and outcome label.
    internal sealed class ChapterSkillFx : IDisposable
    {
        [Serializable] sealed class Sheet
        {
            public int frameWidth, frameHeight, columns;
            public Clip[] clips;
        }

        [Serializable] sealed class Clip
        {
            public string id, @event, detail, anchor;
            public int start, count, pivotX, pivotY;
            public float fps;
            [NonSerialized] public Sprite[] sprites;
            [NonSerialized] public string[] details;
        }

        // A cue belongs to a particular spawn, even when two actors cast the same skill.
        struct Cue
        {
            public Clip clip;
            public CombatEnemy owner;
            public string detail;
            public int phase;
            public float at, activeMs, x, y;
            public bool mirror;
        }

        readonly Transform root;
        readonly List<Cue> active = new List<Cue>();
        readonly List<SpriteRenderer> pool = new List<SpriteRenderer>();
        readonly Dictionary<string, Clip[]> sheets = new Dictionary<string, Clip[]>();
        CombatEnemy[] room;
        Clip[] clips;
        bool coreOpen;
        const int Contact = 1830;
        int groundOrder, used;

        public ChapterSkillFx(Transform parent)
        {
            root = new GameObject("Chapter decorations").transform;
            root.SetParent(parent, false);
        }

        static Clip[] Load(string key)
        {
            string path = "P4/chapterfx/" + key;
            var data = Resources.Load<TextAsset>(path + "-clips");
            var atlas = Resources.Load<Texture2D>(path);
            if (!data || !atlas) return Array.Empty<Clip>();
            Sheet sheet;
            try { sheet = JsonUtility.FromJson<Sheet>(data.text); }
            catch (ArgumentException) { return Array.Empty<Clip>(); }
            if (sheet?.clips == null) return Array.Empty<Clip>();
            int w = sheet.frameWidth, h = sheet.frameHeight, cols = sheet.columns;
            if (w <= 0 || h <= 0 || cols <= 0 || atlas.width % w != 0 || atlas.width / w != cols ||
                atlas.height % h != 0) return Array.Empty<Clip>();
            int cells = cols * (atlas.height / h);
            var ids = new HashSet<string>();
            foreach (var c in sheet.clips)
            {
                if (c == null || string.IsNullOrEmpty(c.id) || !ids.Add(c.id) || string.IsNullOrEmpty(c.@event) ||
                    (c.anchor != "source" && c.anchor != "target" && c.anchor != "point") ||
                    c.start < 0 || c.count < 1 || c.count > cells - c.start || !(c.fps > 0 && c.fps <= 120) ||
                    c.pivotX < 0 || c.pivotX > w || c.pivotY < 0 || c.pivotY > h) return Array.Empty<Clip>();
            }
            atlas.filterMode = FilterMode.Point;
            atlas.wrapMode = TextureWrapMode.Clamp;
            foreach (var c in sheet.clips)
            {
                c.details = (c.detail ?? "").Split('|');
                c.sprites = new Sprite[c.count];
                var pivot = new Vector2((float)c.pivotX / w, 1f - (float)c.pivotY / h);
                for (int i = 0; i < c.count; ++i)
                {
                    int cell = c.start + i;
                    var rect = new Rect(cell % cols * w, atlas.height - (cell / cols + 1) * h, w, h);
                    c.sprites[i] = Sprite.Create(atlas, rect, pivot, 32, 0, SpriteMeshType.FullRect);
                }
            }
            return sheet.clips;
        }

        bool Bind(BattleSimulation b)
        {
            if (!root || b == null || !b.RoomActive) { Clear(); return false; }
            if (room != b.Enemies)
            {
                Clear();
                room = b.Enemies;
                string id = b.EncounterId;
                string key = id.StartsWith("C2-", StringComparison.Ordinal) ? "mine" :
                    id.StartsWith("C3-", StringComparison.Ordinal) ? "rift" :
                    id.StartsWith("C4-", StringComparison.Ordinal) ? "court" : null;
                if (key == null) return false;
                if (!sheets.TryGetValue(key, out clips)) sheets.Add(key, clips = Load(key));
                // Rift banks start at -6, water at 1. Elsewhere the warning fill starts at 2.
                groundOrder = key == "rift" ? -7 : 1;
            }
            return clips != null && clips.Length > 0;
        }

        // Campaign.Signal runs after settlement of each tick, before the following tick.
        public void Signal(BattleSimulation b, CombatEvent e)
        {
            if (!Bind(b)) return;
            string kind;
            switch (e.Type)
            {
                case CombatEventType.EnemyWarning: kind = "EnemyWarning"; break;
                case CombatEventType.EnemyAttack: kind = "EnemyAttack"; break;
                case CombatEventType.WallStunned:
                    if (e.SourceId != b.MineForeman?.InstanceId || !(e.Damage > 0) ||
                        !(e.Detail == "mine.pin" && b.MineChainCut || e.Detail == "mine.recoil" && b.MineCounterExposure)) return;
                    kind = "WallStunned";
                    break;
                case CombatEventType.MpDrained:
                    if (!(e.Damage > 0) || e.TargetId != "player") return;
                    kind = "MpDrained";
                    break;
                case CombatEventType.Interrupted:
                    if (e.SourceId != "player" || (e.Detail == "rift_rebound" && !b.RiftRebounded)) return;
                    kind = "Interrupted";
                    break;
                default: return;
            }
            string actor = e.Type == CombatEventType.Interrupted ? e.TargetId : e.SourceId;
            foreach (var owner in room)
            {
                if (owner.InstanceId != actor || !owner.IsAlive) continue;
                if (e.Type == CombatEventType.Interrupted && owner.State != EnemyState.Staggered) return;
                if (e.Detail == "rift_rebound" && owner.Definition.id != "rift_lockmaster") return;
                if (e.Detail == "court_script" && owner.Definition.id != "court_scribe") return;
                Start(b, owner, kind, e.Detail, e.X, e.Y);
                break;
            }
        }

        void Start(BattleSimulation b, CombatEnemy owner, string kind, string detail, float x, float y)
        {
            foreach (var c in clips)
            {
                if (c.@event != kind || Array.IndexOf(c.details, detail) < 0) continue;
                var cue = new Cue { owner = owner, clip = c, phase = owner.Phase, detail = detail,
                    at = b.ElapsedMs, activeMs = owner.StateDurationMs, mirror = c.anchor != "point" && owner.Facing < 0,
                    x = c.anchor == "target" ? owner.TargetX : x, y = c.anchor == "target" ? owner.TargetY : y };
                // WallStunned is emitted at the foreman, not at the severed pin.
                if (detail == "mine.pin") { cue.x = BattleSimulation.MinePinX; cue.y = b.MinePinY; }
                active.Add(cue);
            }
        }

        static bool Age(BattleSimulation b, Cue cue, out float ms)
        {
            var e = cue.owner;
            ms = e.StateMs;
            if (!e.IsAlive || cue.phase != e.Phase) return false;
            switch (cue.clip.@event)
            {
                case "CourtCoreOpen": return b.CourtCoreOpen;
                case "EnemyWarning": return e.IsWarning && e.CurrentAttack?.id == cue.detail;
                case "Interrupted": case "WallStunned": return e.State == EnemyState.Staggered;
                case "EnemyAttack":
                    if (cue.detail == "court_echo") break; // The old footprint fires even on escape or reversal.
                    if (e.IsAttacking) return e.CurrentAttack?.id == cue.detail;
                    if (e.State != EnemyState.Recovering || cue.detail == "mine_cart" || cue.detail == "rift_hammer") return false;
                    ms += cue.activeMs;
                    return true;
            }
            // Settled point events have no ongoing cast. Never sample wall time.
            ms = b.ElapsedMs - cue.at;
            return ms >= 0;
        }

        public void Draw(BattleSimulation b)
        {
            if (!Bind(b)) return;
            if (!coreOpen && b.CourtCoreOpen) Start(b, b.CourtKeeper, "CourtCoreOpen", "", 0, 0);
            coreOpen = b.CourtCoreOpen;
            int count = 0;
            for (int i = 0; i < active.Count;)
            {
                Cue cue = active[i];
                Clip clip = cue.clip;
                if (!Age(b, cue, out float ms) || ms * clip.fps >= 1000 * clip.count)
                {
                    active.RemoveAt(i);
                    continue;
                }
                ++i;
                // Mine circles settle one tick after the tell ends, at the captured target.
                if (clip.anchor == "target" && !cue.owner.AttackResolved) continue;
                if (pool.Count == count)
                {
                    var r = new GameObject("Chapter cue").AddComponent<SpriteRenderer>();
                    r.transform.SetParent(root, false);
                    pool.Add(r);
                }
                var view = pool[count++];
                // Windups, trails and area decoration stay behind the fighters. A settled
                // point or target burst must remain visible even under the keeper's feet.
                view.sortingOrder = clip.anchor != "source" || clip.@event == "Interrupted" ||
                    clip.@event == "WallStunned" ? Contact : groundOrder;
                view.sprite = clip.sprites[(int)(ms * clip.fps / 1000f)];
                view.flipX = cue.mirror;
                view.transform.position = clip.anchor == "source" ? CombatSliceView.Position(cue.owner.X, cue.owner.Y) :
                    CombatSliceView.Position(cue.x, cue.y);
                view.enabled = true;
            }
            HideExtra(count);
        }

        void HideExtra(int count)
        {
            for (int i = count; i < used; ++i) pool[i].enabled = false;
            used = count;
        }

        public void Clear()
        {
            HideExtra(0);
            active.Clear();
            coreOpen = false;
            room = null;
            clips = null;
        }

        public void Dispose()
        {
            Clear();
            foreach (var sheet in sheets.Values)
                foreach (var clip in sheet)
                    foreach (var sprite in clip.sprites) if (sprite) Object.Destroy(sprite);
            sheets.Clear();
            if (root) Object.Destroy(root.gameObject);
        }
    }
}
