// Compiled only into the QA copy of DnfPixel.Campaign.dll. No saves or state edits.
using System;
using System.IO;
using System.Linq;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // Do not initialize any store with an unverified player/profile root.
        static string TestUserRoot()
        {
            string user = Path.GetFullPath(Path.Combine(Application.dataPath, "../../User"));
            if (!QaMode || Application.isEditor ||
                Path.Combine(user, "CampaignProfile") != Environment.GetEnvironmentVariable("P4_SOLO_DIR"))
                throw new InvalidOperationException("private profile required");
            return user;
        }

        static bool QaMode => Application.isBatchMode || Environment.GetEnvironmentVariable("P4_QA_GRAPHICS") == "child";

        internal static string TestLocalRoot()
        {
            string local = Path.GetFullPath(Path.Combine(Application.dataPath, "../../Local"));
            if (local != Environment.GetEnvironmentVariable("LOCALAPPDATA"))
                throw new InvalidOperationException("private local root required");
            return local;
        }

        void CheckTextures()
        {
            int hits=0, count=0;
            foreach (var row in File.ReadAllLines(Path.Combine(TestUserRoot(), "../textures.tsv")))
            {
                var fields = row.Split('\t');
                ++count;
                var t = Resources.Load<Texture2D>(fields[0]);
                if (!t) { Trace("Missing Texture2D " + fields[0]); continue; }
                Trace($"Texture2D {fields[0]} {t.width}x{t.height} {t.filterMode}/{t.wrapMode} mips={t.mipmapCount}");
                if (t.width == int.Parse(fields[1]) && t.height == int.Parse(fields[2]) &&
                    t.filterMode == FilterMode.Point && t.wrapMode == TextureWrapMode.Clamp && t.mipmapCount == 1) ++hits;
                else Trace("Mismatch " + row);
            }
            Require(count > 0 && hits == count, $"loaded {hits}/{count} P4 textures with expected import settings");
            var look = Appearance;
            var book = new WornBook();
            int clips=0, frames=0;
            foreach (var folder in new[]{"j56/swordsman", "j50/swordsman", "j51/town", "j51/battle"})
            {
                var sheet = WardrobeMirror.Atlas.Load("P4/"+folder+"/", "swordsman");
                foreach (var clip in sheet.clips)
                {
                    ++clips;
                    for (int i=0; i<clip.frames.Length; ++i)
                    {
                        // TownMotion: 38..43 are angled J56 idle slots, 44..63 unused.
                        if (clip.id == "town" && i >= 38 && i < 64)
                        {
                            if (i < 44) Require(book.Prepare(look,"idle",i-38,1) && book.Status == WornBook.Result.Exact,
                                                 "town idle missing " + i);
                            continue;
                        }
                        var pose = clip.frames[i];
                        Require(book.Compose(sheet, pose, look.Look.Tone, look.Hand.Sleeve == "sleeve" ? 1 : 0,
                            look.Hand.Visual, look.Hand.State == "empty") && book.Status == WornBook.Result.Exact,
                            "cannot compose " + folder + "/" + clip.id + " weapon=" + look.Hand.Visual);
                        ++frames;
                    }
                }
                Trace($"composed {folder} clips={sheet.clips.Length} pages={sheet.pages.Length}");
            }
            Trace($"PASS textures={hits}/{count} clips={clips} frames={frames} weapon={look.Hand.Visual} class={game.P.classId}");
            stopped=true; Application.Quit();
        }

        void CheckSceneSprites(bool trialScene)
        {
            var visible = Resources.FindObjectsOfTypeAll<SpriteRenderer>()
                .Where(x => x.gameObject.scene == gameObject.scene && x.gameObject.activeInHierarchy &&
                            x.enabled && x.sprite && x.sprite.texture).ToArray();
            var layers = visible.Where(x => x.transform.parent && x.transform.parent.name == "Hero layers").ToArray();
            string issue = trialScene ? finalLayers?.Issue : view.AppearanceIssue;
            string names = string.Join(",", layers.Select(x => x.name + ":" + x.sprite.texture.name));
            Trace("layers=" + names + " equipped=" + Appearance.Hand.Visual + " issue=" + issue);
            Require(issue == null && layers.Any(x => x.name == "Body") && layers.Any(x => x.name == "Weapon"),
                    "missing equipped hero sprites");
            if (trialScene)
            {
                Require(finalBody && finalBody.sprite && finalAtlas && finalBody.sprite.texture == finalAtlas &&
                        finalAtlas == Resources.Load<Texture2D>("P4/finale/silencer") &&
                        finalDawn && finalDusk && finalRing && finalShadow, "trial fallback");
                Trace($"bossTexture={finalAtlas.name} {finalAtlas.width}x{finalAtlas.height} frame={finalBody.sprite.rect}");
                return;
            }
            var foes = visible.Where(x => x.name == "Enemy").ToArray();
            Trace("enemyTextures=" + string.Join(",",foes.Select(x => x.sprite.texture.name)));
            Require(foes.Length > 0 && foes.All(x => x.sprite != enemySprite && x.sprite.texture != enemySprite.texture),
                    "enemy atlas fallback");
        }
    }
}
