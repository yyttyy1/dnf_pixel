using DnfPixel.Combat;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed partial class BattleHeroArt
    {
        readonly Sprite[] windSprites = new Sprite[16];
        Texture2D windSheet;

        private int MobilityFrame(BattleSimulation battle, SpriteRenderer aura, int order)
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
                    const float scale = LayeredHeroSprites.SwordsmanScale;
                    aura.transform.localScale = new Vector3(scale, scale, 1);
                    aura.flipX = battle.Facing < 0;
                    aura.sortingOrder = order-1;
                    aura.color = Color.white;
                }
            }
            if (!battle.Traversing)
            {
                // At the link boundary the simulation releases the action before it
                // consumes another E. Stay side-on for the live link, not an idle frame.
                bool linking = battle.RoomActive && battle.Action == CombatAction.None &&
                    battle.LinkRemaining > 0 && (battle.Crossing == 1 || battle.Crossing == 2) &&
                    !battle.Walking && !battle.IsJumping && battle.HurtMs <= 0 && battle.Hp > 0;
                return linking ? battle.Crossing * 8 - 1 : -1;
            }
            int tick = battle.CrossingTick;
            int frameIndex = tick <= 5 ? (tick-1)*2/5 : tick <= 19 ? 2 + (tick-6)*4/14 :
                6 + (tick-20)*2/(battle.CrossingLength-19);
            return 8*(battle.Crossing-1) + frameIndex;
        }
    }
}
