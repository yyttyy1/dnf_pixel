using DnfPixel.Characters;
using DnfPixel.Combat;
using M4.SoloTrial;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        SpriteRenderer finalBody, finalFloor, finalHero, finalHeroShade, finalShade, finalMark, finalBand;
        Sprite finalDusk, finalDawn, finalShadow, finalRing, finalWhite;
        readonly Sprite[] finalPoses = new Sprite[64];
        Texture2D finalAtlas;
        BattleHeroArt finalSwordsman;
        float finaleTime = -1;
        bool finaleReady;

        static Texture2D FinaleTexture(string name)
        {
            var tex = Resources.Load<Texture2D>("P4/finale/" + name);
            if (tex) { tex.filterMode = FilterMode.Point; tex.wrapMode = TextureWrapMode.Clamp; }
            return tex;
        }

        static Sprite FinaleImage(Texture2D tex) => tex ? Sprite.Create(tex,
            new Rect(0,0,tex.width,tex.height), new Vector2(.5f,.5f),32,0,SpriteMeshType.FullRect) : null;

        void InitFinale()
        {
            finaleReady = true;
            finalAtlas = FinaleTexture("silencer");
            finalDusk = FinaleImage(FinaleTexture("twilight"));
            finalDawn = FinaleImage(FinaleTexture("dawn"));
            finalShadow = FinaleImage(FinaleTexture("shade"));
            finalRing = FinaleImage(FinaleTexture("ring"));
            if (!finalAtlas || finalAtlas.width != 2048 || finalAtlas.height != 1920 ||
                !finalDusk || !finalDawn || !finalShadow || !finalRing)
            {
                Debug.LogWarning("终局图集不完整，保留试炼原始坐标指示。");
                return;
            }
            finalWhite = FinaleImage(Texture2D.whiteTexture);
            finalFloor = Layer(trial,finalDusk,-95);
            finalBody = target.GetComponent<SpriteRenderer>();
            finalBody.sortingOrder = 5;
            finalShade = Layer(trial, finalShadow, 0);
            finalHeroShade = Layer(trial, finalShadow, 1);
            finalHeroShade.transform.localScale = new Vector3(.53f,.62f,1);
            finalMark = Layer(trial, finalRing, 2);
            finalBand = Layer(trial, finalWhite, -5);
            finalSwordsman = new BattleHeroArt();
            if (finalSwordsman.Available)
            {
                var idle = hero.GetComponent<HeroIdle>();
                if (idle) idle.enabled = false;
                var animator = hero.GetComponent<Animator>();
                if (animator) animator.enabled = false;
                finalHero = hero.Find("CompositePreview_NotSeparated").GetComponent<SpriteRenderer>();
                finalHero.sortingOrder = 10;
                hero.localScale = Vector3.one;
            }
        }

        void DrawFinaleStage()
        {
            if (!finaleReady) InitFinale();
            if (!finalBody) return;
            var t = game.Trial;
            var cue = CampaignTables.Cues[t.Step];
            bool won = t.State == TrialState.Cleared;
            if (!won) finaleTime = -1;
            else if (finaleTime < 0) finaleTime = Time.unscaledTime;
            int ending = won ? Mathf.Min(7, (int)((Time.unscaledTime - finaleTime) * 7)) : -1;
            // The central result card appears immediately. Let the last shell drift into the
            // right belfry, so the actual disintegration and remaining bell stay in view.
            if (won) target.localPosition = CombatSliceView.Position(1010 + ending * 3, 514 - ending * 3);
            var phase = new FinalePhase(cue, t.LocalTick, t.Marks, t.NextPulseIn, t.TicksLeft, ending);
            int index = phase.Row * 8 + phase.Frame;
            if (!finalPoses[index])
                finalPoses[index] = Sprite.Create(finalAtlas, new Rect(256*phase.Frame,240*(7-phase.Row),256,240),
                    new Vector2(.5f,.05f),32,0,SpriteMeshType.FullRect);
            finalFloor.sprite = ending >= 5 ? finalDawn : finalDusk;
            finalBody.sprite = finalPoses[index];
            finalBody.color = !won && t.OpensIn > 0 ? new Color(.82f,.81f,.95f) : Color.white;
            finalShade.transform.localPosition = target.localPosition;
            finalShade.enabled = ending < 6;
            finalHeroShade.transform.localPosition = CombatSliceView.Position(t.X,t.Y);
            finalMark.enabled = !won;
            finalMark.transform.localPosition = target.localPosition;
            float radius = t.OpensIn > 0 ? 2f - phase.Charge : 1f;
            finalMark.transform.localScale = new Vector3(1.5f*radius, .5f*radius, 1);
            finalMark.color = t.OpensIn > 0 ? Gold : Jade;
            bool warn = phase.Incoming && t.NextPulseIn <= 60;
            finalBand.enabled = phase.Impact || warn;
            if (finalBand.enabled)
            {
                finalBand.transform.localPosition = CombatSliceView.Position(BattleSimulation.Width/2f,t.TargetY);
                finalBand.transform.localScale = new Vector3(BattleSimulation.Width/finalWhite.rect.width,64/finalWhite.rect.height,1);
                finalBand.color = phase.Impact ? new Color(1,.61f,.25f,.5f) : new Color(1,.23f,.18f,.16f+phase.Charge*.17f);
            }
            if (finalHero && finalSwordsman.Available)
            {
                float jump = Mathf.Sin(Mathf.PI*t.VisualJump/BattleSimulation.JumpDurationMs)*BattleSimulation.JumpPeakPixels;
                hero.localPosition = CombatSliceView.Position(t.X,t.Y-jump);
                finalHero.sprite = finalSwordsman.TrialSprite(t);
                finalHero.flipX = t.Facing < 0;
                finalHero.color = t.VisualHurt > 0 && (int)(t.VisualHurt/80)%2 == 0 ? new Color(1,.5f,.46f) : Color.white;
            }
        }

        void DisposeFinale()
        {
            finalSwordsman?.Dispose();
            foreach (var pose in finalPoses) if (pose) Destroy(pose);
            if (finalDusk) Destroy(finalDusk);
            if (finalDawn) Destroy(finalDawn);
            if (finalRing) Destroy(finalRing);
            if (finalShadow) Destroy(finalShadow);
            if (finalWhite) Destroy(finalWhite);
        }
    }
}
