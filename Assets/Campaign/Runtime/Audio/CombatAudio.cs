using System;
using UnityEngine;

namespace DnfPixel.Audio
{
    [DisallowMultipleComponent]
    public sealed class CombatAudio : MonoBehaviour
    {
        private const int SampleRate = 24000;
        private const double Tau = 2 * Math.PI;
        private AudioSource source;
        private AudioClip swing, hit, warning, perfect, interrupt, hurt, clear, fail;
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
            swing = MakeClip("Sword wind", 150, .34f, t =>
                Noise(t, 820) * Math.Sin(Math.PI * Math.Min(1, t / .15)) * .6);
            hit = MakeClip("Impact", 240, .46f, t =>
                (Math.Sin(Tau * 172 * t) + .35 * Math.Sin(Tau * 910 * t)) * Math.Exp(-20 * t));
            warning = MakeClip("Enemy warning", 220, .25f, t =>
                Math.Sin(Tau * (390 + 130 * t / .22) * t) * Math.Sin(Math.PI * t / .22));
            perfect = MakeClip("Perfect guard", 360, .38f, t =>
                Bell(t, 880) + .65 * Bell(t - .07, 1318.5));
            interrupt = MakeClip("Break", 420, .42f, t =>
                Math.Sin(Tau * 124 * t) * Math.Exp(-12 * t) +
                .65 * Noise(t, 1900) * Math.Exp(-30 * t));
            hurt = MakeClip("Hurt", 260, .42f, t =>
                (Math.Sin(Tau * 92 * t) + .22 * Noise(t, 520)) * Math.Exp(-11 * t));
            clear = MakeClip("Room clear", 720, .34f, t =>
                Bell(t, 659.25) + .75 * Bell(t - .16, 880));
            fail = MakeClip("Defeat", 720, .34f, t =>
                Math.Sin(Tau * (220 - 75 * t) * t) * Math.Exp(-2.8 * t));
        }

        public void Swing() => Play(swing);
        public void Hit() => Play(hit);
        public void WarningCue() => Play(warning);
        public void PerfectCheer() => Play(perfect);
        public void Interrupt() => Play(interrupt);
        public void Hurt() => Play(hurt);
        public void ClearRoom() => Play(clear);
        public void Defeat() => Play(fail);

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
            foreach (var clip in new[] { swing, hit, warning, perfect, interrupt, hurt, clear, fail })
                if (clip) Destroy(clip);
        }

        private static AudioClip MakeClip(string name, int lengthMs, float peak, Func<double, double> wave)
        {
            var samples = new float[SampleRate * lengthMs / 1000];
            float max = 0f;
            for (int i = 0; i < samples.Length; i++)
            {
                double t = i / (double)SampleRate;
                double fade = Math.Min(1, t / .0015) * Math.Min(1, (samples.Length - 1 - i) / (SampleRate * .012));
                samples[i] = (float)(fade * wave(t));
                max = Math.Max(max, Math.Abs(samples[i]));
            }
            float gain = max > 0 ? peak / max : 0;
            for (int i = 0; i < samples.Length; i++) samples[i] *= gain;
            var clip = AudioClip.Create(name, samples.Length, 1, SampleRate, false);
            clip.SetData(samples, 0);
            return clip;
        }

        private double noiseState;
        private double Noise(double t, double cutoff)
        {
            double sample = Math.Sin(Tau * (517 + cutoff) * t) * Math.Sin(Tau * 113 * t + 2);
            noiseState += (sample - noiseState) * .34;
            return noiseState;
        }

        private static double Bell(double t, double hz)
        {
            if (t <= 0) return 0;
            double phase = Tau * hz * t;
            return Math.Min(1, t / .004) * (Math.Sin(phase) * Math.Exp(-5 * t)
                + .28 * Math.Sin(2.71 * phase) * Math.Exp(-12 * t));
        }
    }
}
