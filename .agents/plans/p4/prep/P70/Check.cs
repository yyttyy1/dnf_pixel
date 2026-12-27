using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.SummonTactics;

// Console harness only. Injected alongside the unmodified P39/P41 inputs and assertions.
internal sealed class Watch
{
    readonly List<string> heard = new List<string>();
    readonly List<string> shown = new List<string>();
    readonly CampaignMixer mixer = new CampaignMixer();
    readonly TacticFeedback hud;
    readonly string name;
    readonly bool quiet;
    int tick, blocks, hits, alerts;
    float damage;
    static readonly Dictionary<string,string> previous = new Dictionary<string,string>();
    static readonly HashSet<string> all = new HashSet<string>();
    static int totalHits, totalBlocks, totalAlerts;
    static void Need(bool ok, string why) => Accounts.Need(ok, why);

    internal static void Cover(BattleSimulation battle)
    {
        var extra = new TacticFeedback();
        extra.Reset(battle,null,(id,ms)=>all.Add(id));
        extra.BeginTick();
    }

    internal static void Cover(Campaign campaign) => campaign.AudioCue = (id,ms)=>all.Add(id);

    internal static void CheckExit(Campaign campaign)
    {
        var heard = new List<string>();
        campaign.AudioCue = (id,ms)=>heard.Add(id);
        campaign.Battle.SuspendSummons();
        Need(!heard.Contains("V12Cancel"),"focus loss queued a stale cancellation");
        Cover(campaign);
    }

    internal Watch(BattleSimulation b, bool replay, bool second)
    {
        name = second ? "order" : "no-return";
        quiet = replay;
        hud = new TacticFeedback();
        hud.Reset(b,null,Hear);
    }

    internal Watch(Campaign campaign, string label, bool replay)
    {
        name = label; quiet = replay; hud = campaign.Feedback;
        Need(hud.Recent.Count == 0, "stale HUD on retry");
        campaign.AudioCue = Hear;
        campaign.Range.Arena.OrderSignal += e=>{ if (e.Phase == "block") blocks++; };
        campaign.Range.Signal += e=>{ if (e.Kind == "warning") alerts++; };
    }

    internal void Begin(bool order=false)
    {
        if (order) hud.BeginTick();
        tick++;
        var prefs = AudioPrefs.Default;
        prefs.SfxMuted = quiet;
        mixer.Update(tick/120.0,Score.Field,prefs,false,true,true);
    }

    void Hear(string id,int ms)
    {
        if (id == "Reset") { mixer.Clear(); return; }
        if (id == "UiError" || id == "Loadout") return;
        Need(id != "Hit" && id != "PlayerBlock" && id != "Perfect" && id != "Hurt" && id != "Defeat", "generic duplicate: "+id);
        bool played = mixer.Emit(id,ms);
        if (!id.StartsWith("V12")) return;
        if (quiet) Need(!played && mixer.Voices.All(v=>v==null),"muted but playing");
        if (id == "V12Volley") Need(ms==900 && played!=quiet,"late or dropped warning");
        heard.Add($"{tick},{id}"); all.Add(id);
    }

    internal void End(BattleSimulation order=null)
    {
        if (order != null)
        {
            while (order.TryDrainEvent(out var ev))
                if (ev.Type == CombatEventType.Hit || ev.Type == CombatEventType.Blocked ||
                    ev.Detail == "summon.command.return_arc" || ev.Detail == "summon.command.step_wall")
                    Need(hud.Replaces(ev), "missed generic duplicate: "+ev.Detail);
            Need(!hud.Replaces(new CombatEvent(CombatEventType.Hit,"player",detail:"summon.hit.basic")),"unrelated strike swallowed");
        }
        foreach (var mark in hud.Recent.Where(m=>m.Until==tick+84))
        {
            Need(!string.IsNullOrWhiteSpace(mark.Text),"silent caption missing");
            shown.Add($"{tick},{mark.Id},{mark.Target},{mark.Damage},{mark.Text}");
            if(mark.Damage > 0) { damage+=mark.Damage; hits++; }
        }
    }

    internal void Finish(RangeDrill drill = null)
    {
        var ids=heard.Select(h=>h.Split(',')[1]).ToArray();
        if (drill == null)
        {
            string last=name=="order" ? "65,V12FoxBackAir" : "140,V12Expire";
            Need(heard.SequenceEqual(new[]{"2,V12FoxCast","6,V12StoneCast","20,V12FoxOut","30,V12StoneStep","35,V12StoneBlock",last}),"P39 duplicate or missing sound");
            Need(hits==4 && damage==68 && shown.Count==8,"missing per-target damage");
        }
        else
        {
            Need(drill.Hits==hits && Math.Abs(damage-drill.Damage)<.01f, "caption loss: "+name+" "+hits+"/"+drill.Hits);
            Need(ids.Count(x=>x=="V12Volley")==alerts && ids.Count(x=>x=="V12StoneBlock")==blocks &&
                ids.Count(x=>x=="V12Guard")==drill.Blocked-blocks,"arrows duplicated");
            Need(ids.First()=="V12Open" && ids.Last()=="V12Clear", "wrong start/end");
            if(!quiet) {totalHits+=hits; totalBlocks+=blocks; totalAlerts+=alerts;}
        }
        var text=string.Join("\n",heard)+"\n"+string.Join("\n",shown);
        if (quiet) Need(previous[name]==text,"silent retry diverged: "+name);
        else
        {
            previous.Add(name,text);
            File.AppendAllText("feedback.csv",string.Join("",shown.Select(s=>name+","+s+"\n")));
        }
    }

    internal static void Setup()
    {
        File.WriteAllText("feedback.csv","case,tick,id,target,damage,text\n");
        var m = new CampaignMixer();
        AudioPrefs a = AudioPrefs.Default;
        a.Master = 45; a.Sfx = 30; a.MusicMuted = true;
        m.Update(0,Score.Field,a,false,true,true);
        Need(m.SfxGain==.135f && m.MusicGain==0,"wrong volume bus");
        foreach (var key in new[]{"V12StoneStep","V12FoxOut","V12FoxBack","V12Near","V12StoneBlock","V12Volley"})
            Need(m.Emit(key,900),"failed saturation test: "+key);
        Need(m.Voices[0]?.Id=="V12Volley" && m.Voices.Skip(2).Any(v=>v.Id=="V12StoneBlock"),"priority reservation");
        for (int i=1;i<=7;i++)
        {
            a=AudioPrefs.Default; a.Muted=i==1; a.SfxMuted=i==2;
            if(i==3)a.Master=0; if(i==4)a.Sfx=0;
            m.Update(i*.005,Score.Field,a,i==5,i!=6,i!=7);
            Need(!m.Emit("V12Volley") && m.Voices.All(v=>v==null),"mute/pause/focus/device "+i);
        }
        m.Update(.05,Score.Field,AudioPrefs.Default,false,true,true);
        Need(m.Voices.All(v=>v==null) && m.Emit("V12FoxBack"),"stale replay on restore");
        Console.WriteLine("PASS mixer priority, gains, 7 output gates and restore");
    }

    internal static void Coverage()
    {
        Need(previous.Count==38,"missing replays");
        Console.WriteLine($"PASS 36 live + 36 muted retries: {totalHits} target captions, {totalBlocks} wall blocks, {totalAlerts} warnings");
        var keys=File.ReadAllLines("bank.csv").Skip(1).Select(s=>s.Split(',')[0]).ToArray();
        Need(keys.All(k=>all.Contains(k)),"unseen: "+string.Join(",",keys.Where(k=>!all.Contains(k))));
        Console.WriteLine($"PASS all {keys.Length} distinct V12 keys observed");
    }
}
