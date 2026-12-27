// Headless output recorder for J26 CampaignSounds. No Unity player or audio device.
using System;
using System.Collections.Generic;
using DnfPixel.LanternWalk;

namespace UnityEngine
{
    internal class Object { public static implicit operator bool(Object o) => o != null; }
    internal class GameObject
    {
        internal T AddComponent<T>() where T:new() => new T();
    }
    internal static class Time { internal static double realtimeSinceStartupAsDouble; }
    internal static class Debug { internal static void LogWarning(string text) => Resources.Warnings++; }
    internal static class AudioSettings
    {
        internal static int outputSampleRate = 48000;
        internal static Action<bool> OnAudioConfigurationChanged;
    }
    internal static class Resources
    {
        internal static string Missing;
        internal static int Warnings;
        internal static T Load<T>(string path) where T:class
        {
            const string prefix = "CampaignSounds/";
            if (!path.StartsWith(prefix)) throw new Exception(path);
            string key = path.Substring(prefix.Length);
            return key == Missing ? null : new AudioClip { key=key } as T;
        }
    }
    internal sealed class AudioClip : Object
    {
        internal int samples = 48000, frequency = 48000;
        internal string key;
    }
    internal sealed class AudioSource : Object
    {
        internal bool playOnAwake, loop;
        internal int timeSamples;
        internal float spatialBlend,volume;
        internal AudioClip clip;
        internal static readonly List<(string id,float gain)> Plays = new List<(string,float)>();
        internal static readonly HashSet<AudioSource> Active = new HashSet<AudioSource>();
        internal void Stop() => Active.Remove(this);
        internal void Play()
        {
            Plays.Add((clip.key,volume));
            Active.Add(this);
        }
    }
}

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal readonly CampaignSounds sounds = new CampaignSounds(new UnityEngine.GameObject());
        partial void LanternSound(LanternRoute route, LanternDuel duel, LanternBeat beat);
        internal void Attach(LanternRun run)
        {
            // Simulate a duplicate notification; it must not restart or double a cue.
            run.Cue = (r,d,b) => { LanternSound(r,d,b); LanternSound(r,d,b); };
        }
        internal void Leave(LanternRoute route) => LeaveLantern(route);
    }
}
