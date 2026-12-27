using System;
using UnityEngine;

namespace DnfPixel.Training
{
    internal sealed class TrainingSprites : IDisposable
    {
        public Sprite Shadow { get; } = Draw("Foot shadow", 64, 14, (x, y) =>
        {
            float r = RadiusSquared(x / 32, y / 7);
            if (r > 1) return default;
            return new Color32(38, 15, 23, r > .65f ? (byte)80 : (byte)142);
        });

        // Use the same ellipse as the foot-position check, even if its dimensions change.
        public Sprite Warning { get; } = Draw("Pulse area", (int)(TrainingTarget.Radius * 2),
            (int)(TrainingTarget.DepthRadius * 2), (x, y) =>
            {
                float r = RadiusSquared(x / TrainingTarget.Radius, y / TrainingTarget.DepthRadius);
                if (r > 1) return default;
                if (r > .95f) return new Color32(255, 174, 65, 255);
                if (r > .87f) return new Color32(255, 50, 23, 245);
                return new Color32(255, 19, 40, 96);
            });

        // Tilt the crescent and taper both ends, leaving the upper left clear for the face.
        public Sprite Sweep { get; } = Draw("Sword trail", 156, 94, (x, y) =>
        {
            float u = (x + 18) / 86, v = (y - x * .125f) / 30;
            float taper = .17f + u - .56f * v;
            if (taper <= 0) return default;
            float depth = (1 - Mathf.Sqrt(RadiusSquared(u, v))) / taper;
            if (depth < -.06f || depth > .33f) return default;
            if (depth < 0) return new Color32(31, 132, 255, 140);
            if (depth < .065f) return new Color32(243, 255, 255, 255);
            if (depth < .13f) return new Color32(88, 228, 255, 235);
            if (depth < .21f) return new Color32(23, 125, 255, 160);
            if (depth > .28f && depth < .305f) return new Color32(140, 236, 255, 222);
            return new Color32(46, 95, 245, 65);
        });

        private static float RadiusSquared(float x, float y) => x * x + y * y;

        private static Sprite Draw(string name, int width, int height, Func<float, float, Color32> pixel)
        {
            var data = new Color32[width * height];
            for (int y = 0; y < height; y++)
                for (int x = 0; x < width; x++)
                    data[y * width + x] = pixel(x + .5f - width * .5f, y + .5f - height * .5f);

            var texture = new Texture2D(width, height, TextureFormat.RGBA32, false)
            {
                name = name, filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            texture.SetPixels32(data);
            texture.Apply(false, true);
            var sprite = Sprite.Create(texture, new Rect(0, 0, width, height),
                new Vector2(.5f, .5f), 32, 0, SpriteMeshType.FullRect);
            sprite.name = name;
            return sprite;
        }

        public void Dispose()
        {
            Release(Shadow);
            Release(Warning);
            Release(Sweep);
        }

        private static void Release(Sprite sprite)
        {
            if (!sprite) return;
            UnityEngine.Object.Destroy(sprite.texture);
            UnityEngine.Object.Destroy(sprite);
        }
    }
}
