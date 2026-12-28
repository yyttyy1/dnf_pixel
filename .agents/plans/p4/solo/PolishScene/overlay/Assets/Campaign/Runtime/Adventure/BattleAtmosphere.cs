using System;
using DnfPixel.Combat;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    // Campaign backgrounds use a 1194 x 672 grid. Keep the lights tied to the painted
    // fixtures, and keep the floor free of moving marks that resemble attack tells.
    internal sealed class BattleAtmosphere : IDisposable
    {
        enum Room { None, Hill, Bell, Mine, Water, Court }
        Room room;
        bool boss;
        string current;
        readonly Texture2D atlas;
        readonly Sprite small, regular, heavy, giant, glow, pool, fleck, ripple;
        readonly SpriteRenderer[] lamps = new SpriteRenderer[2], spills = new SpriteRenderer[2];
        readonly SpriteRenderer[] dust = new SpriteRenderer[12];

        public BattleAtmosphere(Func<string, Sprite, int, SpriteRenderer> layer)
        {
            atlas = new Texture2D(256, 192, TextureFormat.RGBA32, false) {
                name = "Battle ground light", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            var pixels = new Color32[atlas.width * atlas.height];
            small = Stamp(0, 0, 48, 12, Contact);
            regular = Stamp(48, 0, 58, 14, Contact);
            heavy = Stamp(106, 0, 68, 16, Contact);
            giant = Stamp(0, 16, 100, 22, Contact);
            glow = Stamp(144, 16, 112, 112, Light);
            pool = Stamp(0, 128, 256, 64, Light);
            fleck = Stamp(0, 40, 4, 4, (x,y) => White(Mathf.Abs(x)+Mathf.Abs(y) < 1 ? 255 : 0));
            ripple = Stamp(4, 40, 20, 4, (x,y) => White(y > 0 ? (x < .55f ? 240 : 0) : (x > .12f ? 134 : 0)));
            atlas.SetPixels32(pixels);
            atlas.Apply(false, true);
            for (int i = 0; i < lamps.Length; ++i)
            {
                lamps[i] = layer("Reflected lamplight", glow, -79);
                spills[i] = layer("Light on stone", pool, -80);
            }
            for (int i = 0; i < dust.Length; ++i) dust[i] = layer("Distant motes", fleck, -70);
            Use(null);

            Sprite Stamp(int left, int bottom, int w, int h, Func<float, float, Color32> paint)
            {
                for (int y = 0; y < h; ++y)
                for (int x = 0; x < w; ++x)
                    pixels[(bottom + y) * atlas.width + left + x] = paint((2*x+1f)/w-1, (2*y+1f)/h-1);
                return Sprite.Create(atlas, new Rect(left,bottom,w,h), new Vector2(.5f,.5f), 32, 0, SpriteMeshType.FullRect);
            }
        }

        static Color32 White(int a) => new Color32(255,255,255,(byte)a);

        static Color32 Light(float x, float y)
        {
            float falloff = Mathf.Max(0, 1 - x*x - y*y);
            return White(Mathf.RoundToInt(21 * falloff * falloff) * 12);
        }

        static Color32 Contact(float x, float y)
        {
            // Shallow penumbra, then two darker points directly beneath the soles.
            float r = x*x+y*y;
            float foot = Mathf.Abs(x)-.39f;
            int alpha = r >= 1 ? 0 : r > .72f ? 38 : r > .47f ? 70 : 100;
            if (foot*foot + y*y < .125f) alpha = 158;
            return new Color32(26, 20, 45, (byte)alpha);
        }

        internal void GroundHero(SpriteRenderer shadow, BattleSimulation battle)
        {
            shadow.sprite = battle.Summon == null ? small : heavy;
            float lift = Mathf.Clamp01(battle.JumpHeight / BattleSimulation.JumpPeakPixels);
            shadow.color = new Color(1, 1, 1, 1 - .5f * lift);
        }

        internal Sprite Footprint(bool isBoss, string id)
        {
            if (isBoss) return giant;
            switch (id)
            {
                case "stone_thrower": case "mine_slinger": case "court_scribe": return small;
                case "rift_siphon": case "rift_warden": return heavy;
                default: return regular;
            }
        }

        internal void Use(string path)
        {
            if (current == path && room != Room.None) return;
            current = path;
            switch (path)
            {
                case "P4/monsters/field": case "P4/monsters/pair": case "P4/monsters/sentry": room = Room.Hill; break;
                case "P4/monsters/available": case "P4/monsters/used": room = Room.Bell; break;
                case "P4/mine/field": case "P4/mine/boss": room = Room.Mine; break;
                case "P4/rift/field": case "P4/rift/boss": room = Room.Water; break;
                case "P4/court/field": case "P4/court/boss": room = Room.Court; break;
                default: room = Room.None; break;
            }
            boss = path != null && path.EndsWith("/boss", StringComparison.Ordinal);
            for (int i = 0; i < lamps.Length; ++i)
                lamps[i].enabled = spills[i].enabled = room != Room.None && room != Room.Water;
            foreach (var mote in dust)
            {
                mote.enabled = room != Room.None;
                mote.sprite = room == Room.Water ? ripple : fleck;
            }
        }

        internal void Draw(float elapsedMs)
        {
            if (room == Room.None) return;
            float t = elapsedMs * .001f;
            for (int i = 0; i < lamps.Length; ++i)
            {
                float pulse = .5f + .5f * Mathf.Sin(2.1f*t + i*2.4f);
                switch (room)
                {
                    case Room.Court: Lamp(i, i == 0 ? (boss ? 303 : 189) : (boss ? 891 : 1005), 315, .15f + .14f*pulse); break;
                    case Room.Mine: Lamp(i, i == 0 ? (boss ? 471 : 467) : (boss ? 723 : 831), boss ? 342 : 276, .12f + .1f*pulse); break;
                    case Room.Hill: Lamp(i, i == 0 ? 266 : 524, i == 0 ? 173 : 132, .065f + .035f*pulse); break;
                    case Room.Bell: Lamp(i, i == 0 ? 224 : 937, 185, .09f + .05f*pulse); break;
                }
            }
            for (int i = 0; i < dust.Length; ++i)
            {
                // All phase, position and brightness come from the battle tick, even on resume/retry.
                bool left = (i & 1) == 0;
                float phase = Mathf.Repeat(t / ((room == Room.Water ? 1.6f : 4.6f) + .39f*(i % 5)) + .38197f*i, 1);
                float fade = Mathf.Sin(Mathf.PI * phase);
                float x = (i * 73) % 207, y = (i * 37) % 46;
                if (room == Room.Water)
                {
                    // Gaps in the quay, clear of the painted boat and its sails.
                    x = (left ? 218+x : boss ? 748+x : 943+x*.5f) + phase*27;
                    Put(dust[i], x, 309+y, new Color(.72f, 1, .98f, .58f*fade));
                }
                else
                {
                    x += (left ? 139 : 831) + 13*Mathf.Sin(6.28f*phase+i);
                    bool leaves = room == Room.Hill || room == Room.Bell;
                    y += leaves ? 227 + 104*phase : 334 - 92*phase;
                    Put(dust[i], x, y, room == Room.Court ? new Color(.65f,.9f,1,.78f*fade) : new Color(1,.84f,.4f,.82f*fade));
                }
            }
        }

        void Lamp(int i, float x, float y, float intensity)
        {
            Put(lamps[i], x, y, new Color(1,.71f,.32f,intensity));
            Put(spills[i], x, 432, new Color(1,.75f,.43f,intensity*.47f));
        }

        static void Put(SpriteRenderer layer, float x, float y, Color tint)
        {
            layer.transform.position = CombatSliceView.Position(x, y);
            layer.color = tint;
        }

        public void Dispose()
        {
            foreach (var s in new[] { small, regular, heavy, giant, glow, pool, fleck, ripple }) Object.Destroy(s);
            Object.Destroy(atlas);
        }
    }
}
