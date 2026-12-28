using System.Collections.Generic;
using DnfPixel.Characters;
using DnfPixel.Combat;
using M4.SoloTrial;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        SpriteRenderer finalBody, finalFloor, finalHero, finalHeroShade, finalShade, finalMark, finalBand;
        Sprite finalDusk, finalDawn, finalShadow, finalRing, finalWhite, finalStandIn;
        readonly List<Texture2D> finalGenerated = new List<Texture2D>();
        readonly Sprite[] finalPoses = new Sprite[64];
        Texture2D finalAtlas;
        BattleHeroArt finalSwordsman;
        LayeredHeroSprites finalLayers;
        SummonArt finalCaster;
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

        // Own only generated textures. Resources and Unity's shared white texture are borrowed.
        Texture2D FinaleFallback(int w, int h, System.Func<int,int,Color> pixel)
        {
            var tex = new Texture2D(w,h,TextureFormat.RGBA32,false) { filterMode = FilterMode.Point };
            finalGenerated.Add(tex);
            for (int y = 0; y < h; ++y)
                for (int x = 0; x < w; ++x) tex.SetPixel(x,y,pixel(x,y));
            tex.Apply(false,true);
            return tex;
        }

        Sprite FinaleStandIn()
        {
            // The same boss has a separate closed-shell idle in the duel sheet.
            var duel = Resources.Load<Texture2D>("P4/duel/eraser");
            if (duel && duel.width == 1280 && duel.height == 576)
                return Sprite.Create(duel,new Rect(0,480,160,96),new Vector2(.5f,.05f),16,0,SpriteMeshType.FullRect);

            // Keep the horned mask and bright core distinct even without either atlas.
            string[] rows = {
                "  G   GGGGG", "  G  GVVVVV", "  GGGVWWWVW", "  VGGVWWWWW", "   VVGWWWWW",
                "   VVVCCVVV", "    VVVVCCC", "    VGWWVVV", " G  VVVGWWW", "GGG VVVVGWG",
                "VGVVGGVVVGV", "VCVVVGGVGCG", "VVV VVG GCC", " G  VVG GCC", "    VVGVGCG",
                "   VVVVGVGV", "    VVVVGVV", "   VV VVVGV", "      VVVVG", "         VV", "          V"
            };
            var mask = FinaleFallback(21,21,(x,y) => {
                switch (rows[20-y][Mathf.Min(x,20-x)])
                {
                    case 'G': return Gold;
                    case 'W': return Color.white;
                    case 'C': return Color.cyan;
                    case 'V': return new Color(.21f,.15f,.35f);
                    default: return Color.clear;
                }
            });
            return Sprite.Create(mask,new Rect(0,0,21,21),new Vector2(.5f,0),3,0,SpriteMeshType.FullRect);
        }

        void InitFinale()
        {
            finalSwordsman = new BattleHeroArt();
            var idle = hero.GetComponent<HeroIdle>();
            if (idle) idle.enabled = false;
            var animator = hero.GetComponent<Animator>();
            if (animator) animator.enabled = false;
            finalHero = hero.Find("CompositePreview_NotSeparated").GetComponent<SpriteRenderer>();
            finalHero.sortingOrder = 10;
            hero.localScale = Vector3.one;
            finalLayers = new LayeredHeroSprites(hero, finalHero);
            finalAtlas = FinaleTexture("silencer");
            finalDusk = FinaleImage(FinaleTexture("twilight"));
            finalDawn = FinaleImage(FinaleTexture("dawn"));
            finalShadow = FinaleImage(FinaleTexture("shade"));
            finalRing = FinaleImage(FinaleTexture("ring"));
            if (!finalAtlas || finalAtlas.width != 2048 || finalAtlas.height != 1920)
            {
                finalStandIn = FinaleStandIn();
            }
            if (finalStandIn || !finalDusk || !finalDawn || !finalShadow || !finalRing)
                Debug.LogWarning($"终局启用备用绘制：首领={finalStandIn != null} 暮色={!finalDusk} 破晓={!finalDawn} 影={!finalShadow} 环={!finalRing}");
            if (!finalShadow) finalShadow = FinaleImage(FinaleFallback(144,32,(x,y) =>
                new Vector2((x-71.5f)/72,(y-15.5f)/16).sqrMagnitude <= 1 ? new Color(0,0,0,.4f) : Color.clear));
            if (!finalRing) finalRing = FinaleImage(FinaleFallback(72,72,(x,y) => {
                float d = new Vector2(x-35.5f,y-35.5f).sqrMagnitude;
                return d >= 31*31 && d <= 36*36 ? Color.white : Color.clear;
            }));
            finalWhite = FinaleImage(Texture2D.whiteTexture);
            // The trial already has a tower backdrop underneath the optional sky.
            if (finalDusk || finalDawn) finalFloor = Layer(trial,finalDusk ? finalDusk : finalDawn,-95);
            finalBody = target.GetComponent<SpriteRenderer>();
            finalBody.sortingOrder = 5;
            finalShade = Layer(trial, finalShadow, 0);
            finalHeroShade = Layer(trial, finalShadow, 1);
            finalMark = Layer(trial, finalRing, 2);
            finalBand = Layer(trial, finalWhite, -5);
            finaleReady = true;
        }

        void DrawFinaleStage(WornAppearance worn)
        {
            if (!finaleReady) InitFinale();
            var t = game.Trial;
            float jump = Mathf.Sin(Mathf.PI*t.VisualJump/BattleSimulation.JumpDurationMs)*BattleSimulation.JumpPeakPixels;
            hero.localPosition = CombatSliceView.Position(t.X,t.Y-jump);
            float scale = t.Caster == null ? LayeredHeroSprites.SwordsmanScale : 1f;
            finalHeroShade.transform.localScale = new Vector3(.53f*scale,.62f*scale,1);
            finalHero.color = t.VisualHurt > 0 && (int)(t.VisualHurt/80)%2 == 0 ? new Color(1,.5f,.46f) : Color.white;
            if (t.Caster != null)
            {
                if (finalCaster == null) finalCaster = new SummonArt(trial.transform);
                finalCaster.Draw(t.Caster, hero, finalHero, finalHeroShade, finalLayers, worn);
            }
            else
            {
                finalCaster?.Hide();
                finalSwordsman.DrawTrial(t,finalLayers,worn);
            }
            if (!finalBody) return;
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
            if (!finalStandIn && !finalPoses[index])
                finalPoses[index] = Sprite.Create(finalAtlas, new Rect(256*phase.Frame,240*(7-phase.Row),256,240),
                    new Vector2(.5f,.05f),32,0,SpriteMeshType.FullRect);
            if (finalFloor && finalDusk && finalDawn) finalFloor.sprite = ending >= 5 ? finalDawn : finalDusk;
            finalBody.sprite = finalStandIn ? finalStandIn : finalPoses[index];
            finalBody.enabled = !finalStandIn || ending < 6;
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
        }

        void DisposeFinale()
        {
            finalLayers?.Dispose();
            finalCaster?.Dispose();
            finalSwordsman?.Dispose();
            foreach (var pose in finalPoses) if (pose) Destroy(pose);
            if (finalStandIn) Destroy(finalStandIn);
            if (finalDusk) Destroy(finalDusk);
            if (finalDawn) Destroy(finalDawn);
            if (finalRing) Destroy(finalRing);
            if (finalShadow) Destroy(finalShadow);
            if (finalWhite) Destroy(finalWhite);
            foreach (var tex in finalGenerated) if (tex) Destroy(tex);
        }
    }
}
