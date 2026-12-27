using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;

static class Probe
{
    const string Sword="swordsman", Mage="summoner";
    static readonly JsonSerializerOptions Json = new JsonSerializerOptions { IncludeFields=true };
    static readonly RaidHudCanvas Sink = new RaidHudCanvas();
    static readonly RaidHudKeys Standard = new RaidHudKeys();
    static CombatConfig config;
    static RaidHudKeys mapped;
    static int frames, checkedLabels;
    static void Test(bool condition, string error) { if (!condition) throw new Exception(error); }

    static EraserRaid Make(params string[] jobs)
    {
        CombatBuild Load(string id) => new CombatBuild(SummonGrowth.Project(config,id).progression[0].unlocks
            .Where(s=>s.StartsWith("skill.")).Select(s=>s.Substring(6)).ToArray());
        return new EraserRaid(config,1,jobs,jobs.Select(Load).ToArray());
    }

    static string Paint(RaidFrame sample,int seat,string file=null, RaidHudKeys keys=null, ExpeditionLink link=null,
        int width=1194,int height=672)
    {
        RaidHud.Render(RaidHudAdapter.Project(sample,seat,keys??Standard,link),width,height,Sink);
        double scale = Math.Min(width/1194.0,height/672.0), top=(height-672*scale)/2;
        int n=0;
        foreach (var c in Sink.Commands)
        {
            if (c.Kind!=RaidHudKind.Text) continue;
            n++;
            Test(c.X>=0 && c.Y>=0 && c.X+c.Width<=width && c.Y+c.Height<=height,"offscreen: "+c.Value);
            if (sample.State == TrialState.Fighting)
                Test(c.Y+c.Height<=top+391*scale || c.Y>=top+615*scale,"covers lane: "+c.Value);
        }
        Test(n>10,"empty command stream"); checkedLabels+=n; frames++;
        if (file!=null) File.WriteAllText("hud-"+file+".json",JsonSerializer.Serialize(new {width,height,sample,seat,commands=Sink.Commands},Json));
        return string.Join("|",Sink.Commands.Where(c=>c.Kind==RaidHudKind.Text).Select(c=>c.Value));
    }

    static void Journey(params string[] jobs)
    {
        var room = Make(jobs);
        var f = room.Snapshot(); int seen=0;
        bool pair = jobs.Length==2, mixed = pair && jobs[0]==Sword && jobs[1]==Mage;
        for (int step=0; step<4500 && f.State==TrialState.Fighting; step++)
        {
            seen |= 1<<f.Step;
            if (step%6==0) for (int i=0;i<jobs.Length;i++)
            {
                string s=Paint(f,i,null,mapped,null,640,360);
                Test(s.Contains(f.Name) && s.Contains(jobs[i]==Sword?"破势":"截令"),"job mismatch");
                if (f.Step==3 || f.Step==4) Test(s.Contains(f.Seats[i].PadX==620?"西钟":"东钟"),"pad mismatch");
            }
            if (!pair && jobs[0]==Mage && f.Step==3 && f.Marks==1 && !File.Exists("hud-solo.json"))
                Paint(f,0,"solo",mapped,null,640,360);
            if (mixed)
            {
                if (f.LocalTick==22) Paint(f,0,"stage-"+f.Step);
                if (f.Step==2 && f.PulseIn==45)
                {
                    Test(Paint(f,0,"pulse").Contains("回风守"),"sword defense");
                    Test(Paint(f,1,"ward",mapped).Contains("护阵"),"mage defense");
                }
                if (f.Step==3 && f.Hold==60) Test(Paint(f,1,"hold",mapped).Contains("50%"),"half hold");
                if (f.Step==4 && f.LocalTick==35)
                {
                    Test(Paint(f,1,"exchange",mapped).Contains("换岗  /  西钟"),"guest exchange");
                    Test(Paint(f,0,"exchange-host").Contains("换岗  /  东钟"),"host exchange");
                    Paint(f,1,"portrait",mapped,null,480,854);
                    Paint(f,1,"narrow",mapped,null,640,480);
                    Paint(f,1,"ultrawide",mapped,null,1440,600);
                }
                if (f.Step==5 && f.Flank && !File.Exists("hud-flank.json")) Paint(f,1,"flank",mapped);
            }
            room.Step(RaidPilot.Next(f,0),pair?RaidPilot.Next(f,1):default);
            f=room.Snapshot();
        }
        Test(seen==63 && f.State==TrialState.Cleared,string.Join("/",jobs)+" did not clear: "+f.Failure);
        string result=Paint(f,jobs.Length-1,mixed?"contributions":null);
        Test(result.Contains("换位|救援|格挡|夹击|攻核") && !result.Contains("领取"),"contributions");
        Console.WriteLine("PASS "+string.Join("/",jobs)+" all six phases, "+f.Elapsed+" ticks");
    }

    static void Retry()
    {
        var room = Make(Mage);
        RaidFrame f=room.Snapshot();
        while (f.LocalTick < f.LastTick-1) { room.Step(default); f=room.Snapshot(); }
        Test(Paint(f,0,"last",mapped).Contains("0.01秒"),"last playable tick");
        room.Step(default);
        Test(Paint(room.Snapshot(),0,"failure",mapped).Contains("退格   从起拍重试"),"retry binding");
        Test(room.Retry() && !Paint(room.Snapshot(),0).Contains("重试"),"stale result");
    }

    static void Edge()
    {
        var room=Make(Sword,Mage);
        var f=room.Snapshot();
        while (f.Step<2 && f.State==TrialState.Fighting)
        {
            room.Step(RaidPilot.Next(f,0),RaidPilot.Next(f,1)); f=room.Snapshot();
        }
        while (f.State==TrialState.Fighting && f.LockedSeat!=1)
        {
            room.Step(default,new RaidPress(new CombatCommand(depth:1))); f=room.Snapshot();
        }
        Test(f.LaneY==582,"front lane "+f.LaneY);
        Paint(f,1,"front",mapped,null,640,360);
        var band=Sink.Commands.Single(c=>c.Kind==RaidHudKind.Block && c.Width==640 && c.Color==0xfb405653);
        var strip=Sink.Commands.Where(c=>c.Kind==RaidHudKind.Block && c.Y>320 && c.Width>500 && c.Width<640).Min(c=>c.Y);
        Test(band.Y+band.Height<=strip,"hotbar covers locked red edge");
        Console.WriteLine("PASS full-depth edge Y=582+32, 640x360");
    }

    static void Rescue()
    {
        var room=Make(Sword,Mage);
        RaidFrame f=room.Snapshot();
        while (f.Step<2 && f.State==TrialState.Fighting)
        {
            room.Step(RaidPilot.Next(f,0),RaidPilot.Next(f,1)); f=room.Snapshot();
        }
        // The sword absorbs all three pulses; the mage jumps, then approaches for the pickup.
        while (f.State==TrialState.Fighting && f.Seats[0].Hp>0)
        {
            room.Step(default,new RaidPress(new CombatCommand(jump:f.PulseIn==18))); f=room.Snapshot();
        }
        Test(f.State==TrialState.Fighting && f.Seats[1].Hp>0,"rescue setup");
        while (f.State==TrialState.Fighting && f.Seats[0].Hp==0)
        {
            room.Step(default,new RaidPress(default,true)); f=room.Snapshot();
            if (f.Seats[0].Rescue==60)
            {
                Test(Paint(f,1,"rescue",mapped).Contains("按住 左Shift 救援"),"rescuer label");
                Test(Paint(f,0,"fallen").Contains("倒地待援"),"down label");
            }
        }
        Test(f.Seats[1].Saves==1 && !Paint(f,1).Contains("倒地待援"),"revive clears rescue");
        Console.WriteLine("PASS host damage, 60/120 rescue, both local views, revive");
    }

    static void Network()
    {
        var room=Make(Sword,Mage);
        var host=new ExpeditionLink(true,"0.9","hud","seat0","sword",3,2);
        var guest=new ExpeditionLink(false,"0.9","hud","seat1","mage",3,2);
        host.ValidateBuild=(seat,id,build)=>null;
        host.Step=(a,b)=>room.Step(default,default);
        host.Capture=()=>JsonSerializer.Serialize(room.Snapshot(),Json);
        using var loop=new ExpeditionLoop(host,guest);
        Test(loop.Open("hud"),"loopback open");
        RaidFrame Read()=>JsonSerializer.Deserialize<RaidFrame>(guest.Snapshot,Json);
        Test(Paint(Read(),1,null,mapped,guest).Contains("客机"),"guest online");
        loop.Drop();
        var last=Read();
        Test(Paint(last,1,"reconnect",mapped,guest).Contains("与房主失联"),"guest drop");
        string ongoing=Paint(room.Snapshot(),0,"reconnect-host",Standard,host);
        Test(ongoing.Contains("队友断线") && ongoing.Contains("普攻"),"host still playing");
        Test(guest.Reconnect(),"rejoin");
        for (int i=0;i<200 && !guest.Joined;i++) loop.Tick(0,1);
        Test(Paint(Read(),1,"release",mapped,guest).Contains("松开所有按键"),"release required");
        loop.Tick();
        Test(!Paint(Read(),1,null,mapped,guest).Contains("松开"),"released");
        loop.Drop(); guest.Advance(16);
        Test(Paint(last,1,"closed",mapped,guest).Contains("返回大厅或本镇"),"closure");
        Console.WriteLine("PASS P14 loopback: JSON sample, drop, host keeps playing, release, neutral, timeout");
    }

    static void Main()
    {
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),Json);
        var router=new InputRouter(new InputSettingsStore(Path.GetFullPath("synth.json")));
        router.Assign(InputActionId.BasicAttack,InputKey.RightControl);
        router.Assign(InputActionId.Interact,InputKey.LeftShift);
        router.Assign(InputActionId.Guard,InputKey.RightShift);
        router.Assign(InputActionId.Break,InputKey.PageDown);
        router.Assign(InputActionId.MoveDown,InputKey.LeftControl);
        router.Assign(InputActionId.Jump,InputKey.Enter);
        router.Assign(InputActionId.Retry,InputKey.Backspace);
        mapped=RaidHudUnity.ReadKeys(router);
        Test(mapped.Interact=="左Shift" && mapped.Attack=="右Ctrl" && mapped.Break=="PgDn","bindings");
        Journey(Sword); Journey(Mage); Journey(Sword,Sword); Journey(Sword,Mage); Journey(Mage,Sword); Journey(Mage,Mage);
        Retry(); Edge(); Rescue(); Network();
        Console.WriteLine($"PASS {frames} silent renders / {checkedLabels} label boxes, rebind, last tick, failure and retry");
    }
}
