using System;
using System.Collections.Generic;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed class CampaignSounds : IDisposable
    {
        readonly CampaignMixer mixer=new CampaignMixer();
        readonly AudioSource[] players=new AudioSource[6];
        readonly int[] serial=new int[6];
        readonly Dictionary<string,AudioClip> clips=new Dictionary<string,AudioClip>();
        readonly List<(string id,int ms)> pending=new List<(string,int)>();
        AudioSource music;
        Score playing;
        bool ready,reset,logged;
        internal bool OutputAvailable { get; private set; }
        static AudioSource Source(GameObject owner)
        {
            var p=owner.AddComponent<AudioSource>();
            p.playOnAwake=false; p.spatialBlend=0; p.volume=0; p.loop=false;
            return p;
        }
        internal CampaignSounds(GameObject owner)
        {
            try
            {
                music=Source(owner); music.loop=true;
                for (int i=0;i<6;i++) players[i]=Source(owner);
                AudioSettings.OnAudioConfigurationChanged+=Changed;
                ready=true;
            }
            catch (Exception) { Unavailable(); }
        }
        void Changed(bool changed) => reset=true;
        internal void Queue(string id,int ms)
        {
            if (id=="Reset") pending.Clear();
            pending.Add((id,ms));
        }
        AudioClip Clip(string id)
        {
            if (!clips.TryGetValue(id,out var clip))
            {
                clip=Resources.Load<AudioClip>("CampaignSounds/"+id);
                clips[id]=clip;
                if (!clip) Debug.LogWarning("声音资源未加载："+id);
            }
            return clip;
        }
        void Unavailable()
        {
            if (!logged) { Debug.LogWarning("当前音频输出不可用，可继续游戏。"); logged=true; }
            ready=OutputAvailable=false;
            try { if (music) music.Stop(); foreach (var p in players) if (p) p.Stop(); }
            catch (Exception) { }
        }
        internal void Sync(Score scene,AudioPrefs levels,bool paused,bool focused)
        {
            try
            {
                if (reset)
                {
                    reset=false; ready=music!=null && players[5]!=null;
                    mixer.Update(Time.realtimeSinceStartupAsDouble,scene,levels,paused,focused,false);
                    pending.Clear(); playing=Score.None;
                    if (ready) { music.Stop(); foreach (var p in players) p.Stop(); }
                }
                bool device=OutputAvailable=ready && AudioSettings.outputSampleRate>0;
                mixer.Update(Time.realtimeSinceStartupAsDouble,scene,levels,paused,focused,device);
                foreach (var item in pending)
                {
                    if (item.id=="Reset") mixer.Clear();
                    else if (item.id=="StopPreview") mixer.Stop("UiPreview");
                    else if (item.id=="StopPulse") mixer.Stop("TrialPulseWarning");
                    else if (mixer.SfxGain>0 && Clip(item.id)) mixer.Emit(item.id,item.ms);
                }
                if (!ready) return;
                if (!device || playing!=mixer.Current)
                {
                    music.Stop(); playing=device ? mixer.Current : Score.None;
                    if (playing!=Score.None)
                    {
                        music.clip=Clip(playing==Score.Town?"town":playing==Score.Field?"field":"boss");
                        if (music.clip && music.clip.samples>0)
                        {
                            music.volume=0;
                            music.timeSamples=(int)(mixer.Position*music.clip.frequency)%music.clip.samples;
                            music.Play();
                        }
                    }
                }
                music.volume=mixer.MusicGain;
                for (int i=0;i<6;i++)
                {
                    var v=mixer.Voices[i]; var p=players[i];
                    p.volume=mixer.SfxGain;
                    if (v==null) { if (serial[i]!=0) p.Stop(); serial[i]=0; continue; }
                    if (v.Serial==serial[i]) continue;
                    p.Stop(); serial[i]=v.Serial; p.clip=Clip(v.Id); p.Play();
                }
            }
            catch (Exception) { Unavailable(); }
            finally { pending.Clear(); }
        }
        public void Dispose()
        {
            AudioSettings.OnAudioConfigurationChanged-=Changed;
            if (music) music.Stop(); foreach (var p in players) if (p) p.Stop();
            pending.Clear(); clips.Clear();
        }
    }
}
