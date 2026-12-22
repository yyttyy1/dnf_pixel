using UnityEngine;

namespace DnfPixel.Characters
{
    public sealed class HeroIdle : MonoBehaviour
    {
        [SerializeField] private SpriteRenderer compositePreview;
        [SerializeField] private Sprite[] idleFrames;
        [SerializeField, Min(0.01f)] private float secondsPerFrame = 0.2f;
        [SerializeField] private float[] frameDurations;
        private float elapsed;
        public int CurrentFrame { get; private set; }
        public int FrameCount => idleFrames == null ? 0 : idleFrames.Length;

        private void OnEnable()
        {
            elapsed = 0;
            CurrentFrame = 0;
            ApplyFrame();
        }

        private void Update()
        {
            if (FrameCount == 0) return;
            elapsed += Time.deltaTime;
            if (frameDurations != null && frameDurations.Length == FrameCount)
            {
                float total = 0f;
                for (int i = 0; i < FrameCount; i++)
                    total += Mathf.Max(0.01f, frameDurations[i]);
                elapsed = Mathf.Repeat(elapsed, total);
                float remaining = elapsed;
                CurrentFrame = FrameCount - 1;
                for (int i = 0; i < FrameCount; i++)
                {
                    float duration = Mathf.Max(0.01f, frameDurations[i]);
                    if (remaining < duration) { CurrentFrame = i; break; }
                    remaining -= duration;
                }
            }
            else
            {
                float duration = Mathf.Max(0.01f, secondsPerFrame);
                elapsed = Mathf.Repeat(elapsed, duration * FrameCount);
                CurrentFrame = Mathf.Min((int)(elapsed / duration), FrameCount - 1);
            }
            ApplyFrame();
        }

        private void ApplyFrame()
        {
            if (compositePreview != null && FrameCount > 0)
                compositePreview.sprite = idleFrames[CurrentFrame];
        }

        public void Configure(SpriteRenderer renderer, Sprite[] frames, float[] durations)
        {
            Configure(renderer, frames, 0.2f);
            frameDurations = durations == null ? null : (float[])durations.Clone();
        }

        public void Configure(SpriteRenderer renderer, Sprite[] frames, float frameDuration)
        {
            compositePreview = renderer;
            idleFrames = frames;
            secondsPerFrame = Mathf.Max(0.01f, frameDuration);
            frameDurations = null;
            elapsed = 0;
            CurrentFrame = 0;
            ApplyFrame();
        }
    }
}
