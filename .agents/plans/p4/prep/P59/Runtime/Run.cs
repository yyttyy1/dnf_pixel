using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Collections.Generic;
using System.Globalization;
using DnfPixel.Combat;
using DnfPixel.Input;

namespace DnfPixel.Adventure
{
    internal static partial class ReplayProbe
    {
        static int First(Trace a,Trace b,Func<Row,object> field)
        {
            for(int i=0;i<a.Rows.Count;i++) if(!Equals(field(a.Rows[i]),field(b.Rows[i]))) return i+1;
            return 0;
        }

        static void Compare(Fixture f,Trace a,Trace b)
        {
            Require(a.Build==b.Build,"build drift");
            int input=First(a,b,r=>r.Command), locked=First(a,b,r=>r.Lock), zone=First(a,b,r=>(r.Zone,r.Contact)),
                damage=First(a,b,r=>r.Damage), state=First(a,b,r=>r.State), signals=First(a,b,r=>r.Signals),
                display=First(a,b,r=>(r.Ground,r.Label)), sound=First(a,b,r=>r.Cues),
                shown=First(a,b,r=>r.Render && r.Ground!="");
            Write(diff,f.Id,b.Mode,input,locked,zone,damage,state,signals,display,sound,shown,a.Accepted!=b.Accepted);
            bool stale=b.Mode=="stale", lost=f.Id=="tap" && (b.Mode=="combo" || b.Mode=="low");
            if(stale || lost)
            {
                Require(input==(lost?119:f.Held.Single().Value[0]) && b.Hurt>0 && b.Lost>0,"missing input control");
                return;
            }
            Require(input+locked+zone+damage+state+signals+display+sound==0,"replay mismatch");
        }

        static void Main(string[] args)
        {
            CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
            bool record=args.Single()=="record";
            if(!record) tapes=JsonSerializer.Deserialize<Dictionary<string,Sample[]>>(File.ReadAllBytes("../record/tapes.json"),Json);
            var config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllBytes("../Assets/Data/Campaign.json"),Json);
            var jobs=JsonSerializer.Deserialize<Fixture[]>(File.ReadAllBytes("../cases.json"),Json);
            using(ticks=new StreamWriter("ticks.csv"))
            using(events=new StreamWriter("events.csv"))
            using(cases=new StreamWriter("cases.csv"))
            using(diff=new StreamWriter("diff.csv"))
            {
                ticks.WriteLine("case,mode,tick,frame,command,lock,zone,contact,hpBeforeAfterDelta,signals,state,cues,mask,label,render");
                events.WriteLine("case,mode,tick,frame,event,source,target,detail,x,y,rawDamage,deadlineMs,mixerAccepted");
                cases.WriteLine("case,mode,seed,level,room,spawn,build,ticks,frames,warning,visible,shownFrames,attack,contacts,hurt,lost,block,perfect,interrupt,requests,accepted");
                diff.WriteLine("case,mode,input,lock,zone,hp,state,signals,projection,audioCue,sampledWarning,mixerChanged");
                foreach(var f in jobs)
                {
                    var a=Play(config,f,"normal",record);
                    CheckExpected(f,a);
                    foreach(string mode in new[]{"mute","master","remap","restore","split","half","low","combo"}) Compare(f,a,Play(config,f,mode,record));
                    if(f.Id=="interrupt" || f.Id=="perfect") Compare(f,a,Play(config,f,"stale",record));
                }
            }
            File.WriteAllBytes("tapes.json",JsonSerializer.SerializeToUtf8Bytes(tapes,Json));
            Console.WriteLine($"{args[0]}: {jobs.Length} cases, {tapes.Count} tapes");
        }

        static void CheckExpected(Fixture f,Trace a)
        {
            string outcome=a.Interrupt>0?"interrupt":a.Perfect>0?"perfect":a.Block>0?"block":a.Hurt>0?"hurt":"miss";
            Require(outcome==f.Expect,$"expected {f.Expect}, observed {outcome}");
            Require(a.Contacts==((outcome=="interrupt" || outcome=="miss")?0:1),"contact count");
            Require((a.Lost>0)==(outcome=="hurt"),"health diverged");
            Require(a.Rows.All(r=>!r.Contact || r.Covered),"contact outside warning");
            int end=a.Interrupt>0?a.Interrupt:a.Attack;
            Require(end>a.FirstWarning && a.Rows.All(r=>(r.Ground!="")== (r.Tick>=a.FirstWarning && r.Tick<end)),"stale or absent warning");
            Require(a.Interrupt==0 || a.Attack==0,"interrupted cast attacked");
            if(f.Depth>0) Require(a.Rows.First(r=>r.Zone!="").Zone.Contains($"dy={f.Depth}|"),"not one pixel apart");
        }

        sealed class Screen : ISettingsScreen
        {
            public ScreenMode Current => Safe;
            public ScreenMode Safe => new ScreenMode(1280,720);
            public bool Fits(ScreenMode mode) => mode.Same(Safe);
            public void Apply(ScreenMode mode) => throw new InvalidOperationException("unexpected resize");
        }

        static Trace Play(CombatConfig cfg,Fixture f,string mode,bool record)
        {
            trace=new Trace { Id=f.Id, Mode=mode };
            string key=f.Id+"-"+mode;
            var game=new Campaign(cfg,Path.GetFullPath(key+".json"),"swordsman");
            game.Confirm();
            var b=game.Battle;
            Require(game.Running && b?.EncounterId=="C1-01" && game.P.seed==20261224,"unexpected entry");
            Prepare(b,cfg,f);
            var build=b.Build;
            trace.Build=JsonSerializer.Serialize(build,Json)+"|"+string.Join(";",cfg.skills.Where(s=>build.HasUnlockedSkill(s.id)).Select(s=>s.id));
            var keys=Bind(key,mode);
            var controls=new CampaignControls(game,keys);
            var store=new PreferenceStore(Path.GetFullPath(key));
            var settings=new SettingsSession(store,new Screen());
            if(mode=="master")
            {
                settings.Begin();
                settings.Draft.Sound.Muted=true;
                Require(settings.Save(0),"master mute failed");
            }
            var mixer=new CampaignMixer();
            controls.ToggleSound=()=>Require(settings.Toggle(),"sfx toggle failed");
            game.Signal=Signal;
            game.AudioCue=Audio;
            UnityKeyboardAdapter.Sample(Array.Empty<InputKey>());
            if(record) tapes.Add(key,Record(f,mode,keys));
            double time=0;
            foreach(var sample in tapes[key])
            {
                trace.Frame++;
                time+=sample.FrameMs*.001;
                UnityKeyboardAdapter.Sample(sample.Keys);
                int before=trace.Rows.Count;
                controls.Frame(sample.FrameMs);
                if(trace.Rows.Count>before) trace.Last.Render=true;
                mixer.Update(time,game.SceneScore,settings.Mix,controls.Paused,true,true);
                foreach(var cue in trace.Pending)
                {
                    bool accepted=mixer.Emit(cue.id,cue.ms);
                    if(cue.id.StartsWith("Warning",StringComparison.Ordinal))
                    {
                        trace.Requests++;
                        if(accepted) trace.Accepted++;
                    }
                    Write(events,f.Id,mode,cue.tick,trace.Frame,"Audio",null,null,cue.id,null,null,null,cue.ms,accepted);
                }
                trace.Pending.Clear();
                if(settings.Mix.SfxGain==0) Require(mixer.SfxGain==0 && mixer.Voices.All(v=>v==null),"muted voice");
            }
            Require(trace.Rows.Count==f.Ticks && game.Running,"wrong number of ticks");
            Require(trace.Requests==1 && trace.FirstWarning>0 && trace.FirstVisible>0,"missing warning");
            var reloaded=new SettingsSession(store,new Screen()).Mix;
            Require(reloaded.SfxMuted==(mode=="mute" || mode=="combo") && reloaded.Muted==(mode=="master") &&
                trace.Accepted==(reloaded.SfxGain==0?0:1),"audio mismatch");
            foreach(var r in trace.Rows)
                Write(ticks,f.Id,mode,r.Tick,r.Frame,r.Command,r.Lock,r.Zone,r.Contact,r.Damage,r.Signals,r.State,r.Cues,r.Ground,r.Label,r.Render);
            Write(cases,f.Id,mode,game.P.seed,game.P.level,b.EncounterId,f.X==0?"original":"synthetic",trace.Build,
                trace.Rows.Count,trace.Frame,trace.FirstWarning,trace.FirstVisible,trace.VisibleCount,trace.Attack,
                trace.Contacts,trace.Hurt,trace.Lost,trace.Block,trace.Perfect,trace.Interrupt,trace.Requests,trace.Accepted);
            return trace;
        }
    }
}
