using DnfPixel.Combat;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    internal sealed partial class BattleHeroArt
    {
        readonly Sprite[] cutSprites = new Sprite[24];
        readonly Sprite[] windSprites = new Sprite[16];
        Texture2D cuts, windSheet;

        private Sprite MobilityFrame(BattleSimulation battle, SpriteRenderer aura, int order)
        {
            if (battle.WindTicks > 0 || battle.Windborne)
            {
                if (!windSheet) windSheet = Resources.Load<Texture2D>("P4/mobility/wind");
                if (windSheet && windSheet.width == 640 && windSheet.height == 400)
                {
                    int frame = (int)(battle.ElapsedMs / 50) % 8;
                    int id = battle.Windborne ? 8 + frame : frame;
                    if (!windSprites[id]) windSprites[id] = Sprite.Create(windSheet,
                        new Rect(frame*80, battle.Windborne ? 80 : 320, 80, 80),
                        new Vector2(.5f,.15f),16,0,SpriteMeshType.FullRect);
                    aura.enabled = true;
                    aura.sprite = windSprites[id];
                    aura.transform.position = CombatSliceView.Position(battle.X,battle.Y-battle.JumpHeight);
                    aura.transform.localScale = Vector3.one;
                    aura.flipX = battle.Facing < 0;
                    aura.sortingOrder = order-1;
                    aura.color = Color.white;
                }
            }
            if (!battle.Traversing) return null;
            if (!cuts) cuts = Resources.Load<Texture2D>("P4/mobility/cut-" + Looks[loaded]);
            if (!cuts || cuts.width != 2048 || cuts.height != 576) return null;
            int tick = battle.CrossingTick;
            int frameIndex = tick <= 5 ? (tick-1)*2/5 : tick <= 19 ? 2 + (tick-6)*4/14 :
                6 + (tick-20)*2/(battle.CrossingLength-19);
            int sprite = 8*(battle.Crossing-1) + frameIndex;
            if (!cutSprites[sprite]) cutSprites[sprite] = Sprite.Create(cuts,
                new Rect(256*frameIndex, 192*(3-battle.Crossing),256,192),
                new Vector2(.5f,12f/192),32,0,SpriteMeshType.FullRect);
            return cutSprites[sprite];
        }

        private void ReleaseCrossings()
        {
            for (int i = 0; i < cutSprites.Length; i++)
            {
                if (cutSprites[i]) Object.Destroy(cutSprites[i]);
                cutSprites[i] = null;
            }
            cuts = null;
        }
    }
}
