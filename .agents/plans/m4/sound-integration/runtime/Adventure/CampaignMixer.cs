using System;

namespace DnfPixel.Adventure
{
    internal enum Score { None, Town, Field, Boss }

    // Logical presentation clock only. Loops use AudioSource.loop; no gameplay callback advances this clock.
    internal sealed class CampaignMixer
    {
        internal sealed class Voice
        {
            internal string Id;
            internal int Rank, Serial;
            internal double Until, Impact;
        }
        internal readonly Voice[] Voices=new Voice[6];
        internal Score Current { get; private set; }
        internal Score Target { get; private set; }
        internal double Position => cursors[(int)Current];
        internal float MusicGain => mix.MusicGain*fade*pause*duck*restore;
        internal float SfxGain => live ? mix.SfxGain : 0;
        readonly double[] cursors=new double[4];
        static readonly int[] lengths={1,96,80,72};
        double now,duckUntil,wait;
        int serial;
        AudioPrefs mix;
        bool live,paused,hadDevice,initialized;
        float fade,pause=1,duck=1,restore,restoreTime,fadeTime;
        enum State { Playing, Waiting, Out, In }
        State state;
        static float Approach(float v,float goal,float step) => v<goal ? Math.Min(goal,v+step) : Math.Max(goal,v-step);
        static bool Menu(string id) => id.StartsWith("Ui",StringComparison.Ordinal) || id=="Saved";
        internal void Clear(bool keepMenu=false)
        {
            for (int i=0;i<6;i++) if (!keepMenu || Voices[i]==null || !Menu(Voices[i].Id)) Voices[i]=null;
            duck=1; duckUntil=0;
        }
        internal void Stop(string id)
        {
            for (int i=0;i<6;i++) if (Voices[i]?.Id==id) Voices[i]=null;
            if (Voices[0]==null && Voices[1]==null) duckUntil=0;
        }
        void Start(Score value,bool first)
        {
            Current=Target=value; fade=0; state=State.In;
            fadeTime=first || value==Score.Town ? .50f : value==Score.Field ? .32f : .24f;
        }
        void Scene(Score value)
        {
            if (value==Target) return;
            Clear();
            Target=value;
            if (Current==Score.None) { Start(value,true); return; }
            if (value==Current) { state=State.In; fadeTime=.12f; return; }
            if (state==State.Out) return;
            if (value==Score.Town) { state=State.Waiting; wait=now+.25; }
            else { state=State.Out; fadeTime=.18f; }
        }
        internal void Update(double at, Score value, AudioPrefs prefs, bool isPaused, bool focused, bool device)
        {
            float dt=initialized ? (float)Math.Max(0,at-now) : 0; now=at; initialized=true;
            if (Current!=Score.None)
                cursors[(int)Current]=(Position+dt)%lengths[(int)Current];
            Scene(value);
            if (state==State.Waiting && now>=wait) { state=State.Out; fadeTime=.22f; }
            if (state==State.Out)
            {
                fade=Approach(fade,0,dt/fadeTime);
                if (fade==0) Start(Target,false);
            }
            else if (state==State.In)
            {
                fade=Approach(fade,1,dt/fadeTime);
                if (fade==1) state=State.Playing;
            }
            if (!device || !focused || prefs.MusicGain==0) restore=0;
            else
            {
                if (!live || mix.MusicGain==0) restoreTime=!hadDevice ? .25f : !live ? .12f : .08f;
                restore=Approach(restore,1,dt/restoreTime);
            }
            mix=prefs; live=focused && device; paused=isPaused; hadDevice=device;
            pause=Approach(pause,paused ? .35f : 1,dt*.65f/(paused ? .12f : .18f));
            if (SfxGain==0) Clear();
            else if (paused) Clear(true);
            if (mix.MusicGain==0) { duckUntil=0; duck=1; }
            duck=Approach(duck,now<duckUntil ? .60f : 1,dt*.4f/(now<duckUntil ? .03f : .18f));
            for (int i=0;i<6;i++) if (Voices[i]!=null && Voices[i].Until<=now) Voices[i]=null;
        }

        // Same 2+4 reservation and victim ordering as sfx-routing-fix, adapted to C# 9 and actual clip IDs.
        internal bool Emit(string id,int deadlineMs=0)
        {
            if (SfxGain==0 || (paused && !Menu(id))) return false;
            var (rank,ms)=SoundBank.Info(id);
            if (ms==0) return false;
            if (id=="RoomClear" || id=="Defeat" || id=="TrialFailure" || id=="TrialVictory") Clear();
            bool warning=rank==0;
            int best=warning?0:2;
            for (int i=best;i<(warning?2:6);i++)
            {
                Voice v=Voices[i], other=Voices[best];
                if (v==null) { best=i; break; }
                if (warning ? v.Impact>other.Impact : v.Rank>other.Rank || (v.Rank==other.Rank && v.Serial<other.Serial)) best=i;
            }
            double impact=now+deadlineMs*.001;
            if (Voices[best]!=null && (warning ? impact>=Voices[best].Impact : rank>Voices[best].Rank)) return false;
            Voices[best]=new Voice { Id=id,Rank=rank,Serial=++serial,Until=now+ms*.001,Impact=impact };
            if (warning && mix.MusicGain>0) duckUntil=now+.3;
            return true;
        }
    }
}
