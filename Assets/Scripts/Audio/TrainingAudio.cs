using System;
using UnityEngine;

namespace DnfPixel.Audio
{
    [DisallowMultipleComponent]
    public sealed class TrainingAudio : MonoBehaviour
    {
        private const int SampleRate = 24000;
        private const double Tau = 2 * Math.PI;
        private AudioSource source;
        private AudioClip swing, hit, clear;
        private bool muted;

        public bool Muted
        {
            get => muted;
            set
            {
                muted = value;
                if (muted) StopAll();
            }
        }

        private void Awake()
        {
            source = gameObject.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.spatialBlend = 0f;
            swing = MakeClip("Blade wind", 155, 0.17f, BladeWind);
            hit = MakeClip("Wood impact", 240, 0.42f, WoodImpact);
            clear = MakeClip("Courtyard bells", 1050, 0.21f,
                t => Bell(t, 880) + 0.76 * Bell(t - 0.115, 1318.51));
        }

        public void Swing() => Play(swing);
        public void Hit() => Play(hit);
        public void ClearRoom() => Play(clear);

        private void Play(AudioClip clip)
        {
            if (!muted && isActiveAndEnabled && source) source.PlayOneShot(clip);
        }

        public void StopAll()
        {
            if (source) source.Stop();
        }

        private void OnDisable() => StopAll();

        private void OnDestroy()
        {
            if (source) Destroy(source);
            if (swing) Destroy(swing);
            if (hit) Destroy(hit);
            if (clear) Destroy(clear);
        }

        // 只在场景初始化时合成。尾端淡出，按峰值留出三种声音同时播放的余量。
        private static AudioClip MakeClip(string name, int lengthMs, float peak, Func<double, double> wave)
        {
            var samples = new float[SampleRate * lengthMs / 1000];
            float max = 0f;
            for (int i = 0; i < samples.Length; i++)
            {
                float fade = Math.Min(1f, (samples.Length - 1 - i) / (SampleRate * 0.012f));
                samples[i] = fade * (float)wave(i / (double)SampleRate);
                max = Math.Max(max, Math.Abs(samples[i]));
            }
            float gain = peak / max;
            for (int i = 0; i < samples.Length; i++) samples[i] *= gain;
            var clip = AudioClip.Create(name, samples.Length, 1, SampleRate, false);
            clip.SetData(samples, 0);
            return clip;
        }

        private readonly System.Random noise = new System.Random(73);
        private double fast, slow;

        // 两个低通之差保留刀风，收刀时压暗高频。
        private double BladeWind(double t)
        {
            double sample = 2 * noise.NextDouble() - 1;
            fast += (sample - fast) * (0.82 - 4 * t);
            slow += (sample - slow) * 0.13;
            double envelope = Math.Sin(Math.PI * Math.Sqrt(t / 0.155));
            return envelope * envelope * (fast - slow + 0.13 * Math.Sin(Tau * t * (820 - 2100 * t)));
        }

        private double WoodImpact(double t)
        {
            double crack = (2 * noise.NextDouble() - 1) * Math.Exp(-150 * t);
            double knock = Math.Sin(Tau * 537 * t) + 0.45 * Math.Sin(Tau * 1240 * t);
            double body = Math.Sin(Tau * 166 * t + 1.9 * (1 - Math.Exp(-95 * t)));
            return Math.Min(1, t / 0.0015) * (0.72 * crack + 0.62 * knock * Math.Exp(-53 * t)
                + body * Math.Exp(-22 * t));
        }

        private static double Bell(double t, double hz)
        {
            if (t <= 0) return 0;
            double phase = Tau * hz * t;
            return Math.Min(1, t / 0.004) * (Math.Sin(phase) * Math.Exp(-5 * t)
                + 0.32 * Math.Sin(2.71 * phase) * Math.Exp(-12 * t)
                + 0.12 * Math.Sin(4.09 * phase) * Math.Exp(-32 * t));
        }
    }
}
