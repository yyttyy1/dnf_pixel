using UnityEngine;

namespace DnfPixel.Characters
{
    public sealed class HeroIdle : MonoBehaviour
    {
        [SerializeField] private SpriteRenderer compositePreview;
        [SerializeField] private Sprite[] idleFrames;
        [SerializeField, Min(0.01f)] private float secondsPerFrame = 0.2f;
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
            CurrentFrame = (int)(elapsed / secondsPerFrame) % FrameCount;
            ApplyFrame();
        }

        private void ApplyFrame()
        {
            if (compositePreview != null && FrameCount > 0)
                compositePreview.sprite = idleFrames[CurrentFrame];
        }

        public void Configure(SpriteRenderer renderer, Sprite[] frames, float frameDuration)
        {
            compositePreview = renderer;
            idleFrames = frames;
            secondsPerFrame = Mathf.Max(0.01f, frameDuration);
            elapsed = 0;
            CurrentFrame = 0;
            ApplyFrame();
        }
    }
}
