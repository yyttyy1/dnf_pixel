using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.MirrorHall;
using DnfPixel.MirrorTrace;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

sealed partial class MirrorCheck
{
    static int checks,maxWire;
    static readonly List<string> proof=new List<string>{"mode,host,run,seat,win,ticks,missing,hits,uiOpens,uiCloses"};
    static void RecordTrack(string mode,int host,int run,int seat,bool win,Reader reader)
    {
        var r=reader.r;
        int hits=r.Panel.Track.Events.Count(e=>e.Kind=="hit");
        int opens=reader.sounds.Count(s=>s=="UiMirrorOpen"), closes=reader.sounds.Count(s=>s=="UiMirrorClose");
        Need(opens==closes && opens>=2,"unbalanced panel");
        proof.Add($"{mode},{host},{run},{seat},{win},{r.LastTick},{r.Missing},{hits},{opens},{closes}");
    }
    static readonly JsonSerializerOptions json=new JsonSerializerOptions{IncludeFields=true,IgnoreReadOnlyProperties=true};
    static void Need(bool ok,string reason) { if (!ok) throw new Exception(reason); checks++; }
    static string FrameText(MirrorFrame f)=>JsonSerializer.Serialize(f,json);

    sealed class Reader : IDisposable
    {
        public readonly List<string> sounds=new List<string>();
        public readonly HallReview r;
        public readonly MirrorSounds audio;
        public string id;
        public Reader(string name=null)
        {
            id=name; audio=new MirrorSounds((clip,ms)=>sounds.Add(clip)); r=new HallReview(audio);
        }
        public void Dispose() { r.Dispose(); audio.Dispose(); }
        public bool Press(params InputActionId[] actions)=>r.Step(k=>actions.Contains(k),1.0/120);
        public void Review(bool paired,int seat)
        {
            int fixedCount=sounds.Count;
            Need(r.Ready && !r.Visible && !Press(Interact) && !Press(Retry),"not allowed to block non-review inputs");
            Need(Press(BasicAttack) && r.Visible && r.Panel.Track.Seat==seat,"open at local seat");
            var first=r.Panel;
            Need(Press(MoveRight) && first.Tick==2 && Press(MoveLeft) && first.Tick==1,"step");
            Need(Press(MoveDown) && first.Tick==Math.Min(121,first.Count) && Press(MoveUp) && first.Tick==1,"rewind");
            Need(Press(Break) && first.Tick>1 && Press(Chase) && first.Tick==1,"next/previous cue");
            Need(Press(Guard) && first.Slow && Press(Interact),"quarter speed");
            r.Step(_=>false,.5); Need(first.Tick==16 && first.Playing,"advance");
            int before=sounds.Count;
            Need(Press(Jump) && r.Panel.Track.Seat==(paired?1-seat:seat) && r.Panel.Tick==16 && r.Panel.Slow,"viewpoint");
            Need(sounds.Count==before && Press(Jump) && r.Panel==first && sounds.Count==before,"no switch noise");
            if (first.Playing) Press(Interact);
            Need(Press(Interact) && first.Playing,"resume");
            before=sounds.Count;
            r.Step(_=>false,1e6);
            Need(!first.Playing && first.Tick==first.Count && sounds.Count==before,"no re-emission while playing");
            Need(Press(Retry) && Press(Pause,Interact) && !r.Visible && !Press(Pause),"close consumes frame");
            Need(Press(BasicAttack) && r.Panel.Tick==1 && Press(Pause),"re-open");
            var ui=sounds.Skip(fixedCount).ToArray();
            Need(ui.All(s=>s.StartsWith("UiMirror")) && ui.Count(s=>s=="UiMirrorOpen")==2 &&
                ui.Count(s=>s=="UiMirrorClose")==2,"stale audio callback");
        }
    }

    static MirrorInput Manual(MirrorFrame f)
    {
        int t=f.RoundTick+1;
        if (t==481 || t<=25) return new MirrorInput(0,-1);
        if (t<=60) return default;
        if (t<=206) return new MirrorInput(-f.Screen);
        if (t==207) return new MirrorInput(interact:true);
        if (t<=236) return new MirrorInput(0,1);
        if (t>300 && t<=372) return new MirrorInput(f.Screen,-1);
        return new MirrorInput(attack:t==373 || t==409);
    }

    static void Solo(MirrorMode mode,bool win)
    {
        var baseline=new MirrorRun(1,mode);
        var live=new MirrorRun(1,mode);
        using var v=new Reader();
        var inputs=new List<int>();
        v.audio.Push(live.Frame);
        for(int k=0;k<1500 && !live.Frame.Ended;k++)
        {
            var i=win?Manual(live.Frame):default;
            if (mode==MirrorMode.Break && win) i=new MirrorInput(attack:k==0 || k==36);
            if (mode==MirrorMode.Reflect && win) i=live.Frame.Tick<146 ? new MirrorInput(1) :
                live.Frame.Tick==146 ? new MirrorInput(interact:true) : new MirrorInput(0,1);
            if (mode==MirrorMode.Mark && win) i=new MirrorInput(0,k<25?-1:k>=60?1:0);
            inputs.Add(MirrorPair.Encode(i));
            var a=baseline.Step(i); var b=live.Step(i);
            v.r.Solo(b,i); v.r.Solo(b,i);
            v.audio.Push(b); v.audio.Push(b);
            Need(FrameText(a)==FrameText(b),"live changed");
            if (!b.Ended) Need(!v.Press(BasicAttack),"premature review");
        }
        Need(live.Frame.Ended && live.Frame.Won==win && v.r.LastTick==inputs.Count &&
            v.r.Panel.Count==inputs.Count && v.r.Missing==0,"solo terminal "+mode);
        v.Review(false,0);
        v.r.Open();
        for (int i=0;i<inputs.Count;i++)
        {
            v.r.Panel.Seek(i+1);
            Need(v.r.Current.Left==inputs[i] && v.r.Current.Frame.Tick==i+1,"wrong solo input");
        }
        v.r.Close();
        int hits=v.r.Panel.Track.Events.Count(e=>e.Kind=="hit");
        Need(hits==live.Frame.BossMaxHp-live.Frame.BossHp,"invented hit");
        RecordTrack("solo-"+mode,0,1,0,win,v);
        var old=live.Frame; var previous=v.r.Panel;
        v.r.Reset(); v.audio.Clear(); live.Retry(); v.audio.Push(live.Frame);
        v.r.Solo(live.Step(default),default); v.r.Solo(old,default);
        int n=v.sounds.Count;
        v.audio.Push(old); previous.Open(); previous.Seek(10); previous.Close();
        Need(v.sounds.Count==n && !v.r.Ready && v.r.LastTick==1,"retry leaked");
    }

    readonly Reader[] read=new Reader[2];
    void Observe()
    {
        foreach (var side in pair)
        {
            var view=side.View;
            if (view?.Frame==null) continue;
            int seat=side.LocalSeat;
            if (read[seat]?.id!=view.Quay.RunId)
            {
                read[seat]?.Dispose(); read[seat]=new Reader(view.Quay.RunId);
            }
            var reader=read[seat];
            reader.r.Pair(view); int count=reader.sounds.Count; reader.r.Pair(view);
            Need(reader.sounds.Count==count,"duplicate view heard twice");
            if (side.Link.Snapshot!=null) maxWire=Math.Max(maxWire,Encoding.UTF8.GetByteCount(side.Link.Snapshot));
        }
    }

    void ReviewBattle(bool won)
    {
        var files=pair.Select((s,i)=>ProfileCodec.Encode(local[i].Profile)).ToArray();
        var tickets=pair.Select(s=>s.View.Ticket).ToArray();
        var accepted=room.Accepted;
        int end=F.Tick;
        foreach (int seat in new[]{0,1})
        {
            var v=read[seat];
            Need(v.r.Missing==0 && v.r.LastTick==end && v.r.Panel.Count==end,name+" missing "+v.r.Missing);
            v.Review(true,seat);
            int count=v.sounds.Count;
            v.r.Pair(pair[seat].View);
            Need(v.sounds.Count==count && v.sounds.Count(s=>s=="MirrorRebound")== (won?2:0),name+" repeat");
            RecordTrack(name,host,attempts,seat,won,v);
            Need(tickets[seat]==pair[seat].View.Ticket && files[seat]==ProfileCodec.Encode(local[seat].Profile) &&
                room.Accepted==accepted && F.Tick==end,"review affected settlement");
            v.r.Open();
        }
        var replay=new MirrorRun(2);
        for (int t=1;t<=end;t++)
        {
            foreach (var v in read) v.r.Panel.Seek(t);
            var a=read[host].r.Current; var b=read[peer].r.Current;
            Need(a.Left==b.Left && a.Right==b.Right && a.Left>=0 && a.Right>=0 && FrameText(a.Frame)==FrameText(b.Frame),
                $"{name} disagreement {t}");
            var expected=replay.Step(MirrorPair.Decode(a.Left),MirrorPair.Decode(a.Right));
            Need(FrameText(expected)==FrameText(a.Frame),$"{name} sampled inputs did not reproduce tick {t}");
        }
        foreach(var v in read) v.r.Close();
    }

    void ReviewSoloSurvivor()
    {
        var r=read[host].r;
        Need(r.Ready && r.Panel.Track.Seat==host && r.Missing==0,"survivor");
        r.Open(); r.Panel.Seek(r.Panel.Count); r.Switch();
        Need(r.Panel.Track.Seat==peer && r.Panel.Frame.Hp==0 && !r.Panel.CanMove,"departed seat");
        r.Close();
    }

    static void Gaps()
    {
        using var guest=new Reader();
        var history=new MirrorHistory();
        var run=new MirrorRun(2);
        MirrorView View(string id,MirrorMoment[] window) => new MirrorView(
            new QuaySnapshot{RunId=id,Ticket=new QuayTicket("hall","test",1,1,1)},run.Frame,null,
            Array.Empty<MirrorEvent>()) { History=window };
        guest.r.Pair(View("this",null));
        while (!run.Frame.Ended)
        {
            var f=run.Step(default,default);
            history.Push(f,0,0);
            if (f.Tick==10 || f.Tick>140 && f.Tick%6==0 || f.Ended)
            {
                var text=MirrorHistory.Pack(history.Read());
                Need(MirrorHistory.Unpack(text[..^4],f)==null && MirrorHistory.Unpack("%%%",f)==null &&
                    MirrorHistory.Unpack(new string('x',6600),f)==null,"bad window accepted");
                var old=guest.r.LastTick;
                guest.r.Pair(View("other",history.Read()));
                Need(guest.r.LastTick==old,"old room overwrite");
                var rows=MirrorHistory.Unpack(text,f);
                Need(rows!=null && rows[^1].Frame.Tick==f.Tick,"valid history");
                guest.r.Pair(View("this",rows));
            }
        }
        Need(guest.r.Ready && guest.r.Missing==70 && guest.r.Panel.Count==run.Frame.Tick-70,"unlabelled gap");
        guest.r.Open(); guest.r.Panel.Seek(11);
        Need(guest.r.Current.Frame.Tick==81 && guest.r.Panel.Frame.Tick==81,"invented intermediate tick");
        var panel=guest.r.Panel; guest.Dispose(); int count=guest.sounds.Count;
        panel.Open(); panel.Seek(15); panel.Close(); guest.r.Pair(View("this",history.Read()));
        Need(!guest.r.Ready && guest.sounds.Count==count,"released observer");
        using var older=new Reader();
        older.r.Pair(View("this",null)); older.r.Open();
        Need(older.r.Current.Left<0 && older.r.Current.Right<0 && older.r.Missing==run.Frame.Tick-1,
            "legacy guest manufactured bits");
    }

    static void Main()
    {
        global::Check.Verify50();
        Gaps();
        foreach (MirrorMode m in Enum.GetValues(typeof(MirrorMode))) { Solo(m,true); Solo(m,false); }
        Verify49(Array.Empty<string>());
        Need(maxWire>3000 && maxWire<ExpeditionLink.MaxSnapshotBytes,"window size");
        File.WriteAllText("review.csv",string.Join("\n",proof)+"\n");
        Console.WriteLine($"P87 PASS: {checks} assertions, {proof.Count-1} tracks; max snapshot {maxWire} bytes");
    }
}
