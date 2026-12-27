using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Security.Cryptography;
using DnfPixel.Input;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using M4.SoloTrial;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure {
public sealed partial class M4Game {
internal sealed partial class Tour {
    static readonly int wins = int.Parse(Environment.GetEnvironmentVariable("ECHO_WINS"));
    static readonly string variant = Environment.GetEnvironmentVariable("ECHO_VARIANT");
    static readonly bool cold = Environment.GetEnvironmentVariable("ECHO_COLD")=="1";
    static readonly string prefix = cold ? "cold-" : "";
    static readonly bool blocked = variant=="original" && wins>=3;
    const string badRound = "市场轮次、货架或订单数量异常";
    string projected, wireHash;

    void Projection() {
        var before=Hash(path);
        string profile=ProfileCodec.Encode(P);
        var wire=RaidBuildLock.Pack(P);
        wireHash=Convert.ToHexString(SHA256.HashData(Encoding.ASCII.GetBytes(wire)));
        projected="OK";
        try {
            var view=RaidBuildWire.Read(wire);
            Check(view.encounterCounter==0 && view.echo.Wins==P.echo.Wins && view.market.Round==P.echo.Wins/3 &&
                  view.market.Stock.Count+view.market.Mails.Count+view.market.Orders.Count==0 &&
                  RaidBuildLock.Pack(view)==wire,"admission projection");
        } catch (ArgumentException ex) when(ex.Message==badRound) { projected=ex.Message; }
        Check((projected==badRound)==(variant=="original" && P.echo.Wins>=3),"wire result");
        Check(P.market.Round==(P.echo.Wins+P.encounterCounter)/3 && P.encounterCounter==16 &&
              Hash(path)==before && ProfileCodec.Encode(P)==profile,"projection changed profile");
        File.AppendAllText("wire.csv",$"{variant},{wins},{prefix}read,{P.echo.Wins},{P.market.Round},{P.echo.Wins/3},{wireHash},{projected}\n");
    }

    void Echoes() {
        if(wins==0) return;
        node="echo-board";
        Gate(game.Options.FindIndex(o=>o.name.StartsWith("回响追件")));
        Check(host.atlas==AtlasPage.EchoHunt,"echo board");
        Tap(Z); Check(w.Destination==0,"mark echo"); Cross();
        for(int i=0;i<wins;i++) {
            node="echo-"+i;
            Enter(i);
            Check(game.Echo?.Index==i,"echo entry");
            var pilot=new EchoPilot();
            while(game.Running && tick<20000) {
                var cmd=pilot.Keys(game,tick,false);
                Frame(cmd.x,cmd.y,cmd.key);
                pilot.Held(cmd.key);
            }
            Check(game.Cleared && !game.Ended && w.DoorResult && P.echo.Wins==i+1 &&
                  P.echo.Pieces==i+1 && P.claimedRewards.Count==36 && !game.Pending,"echo victory");
            Row(rooms,attempts,node,P.level,tick,B.Hp,phase2,interrupts,"win"); Save("echo-win");
            string won=Hash(path);
            if(i+1==wins) Tap(RightArrow);
            Tap(Z);
            Check(w.AtQuay==(i+1!=wins) && game.Walking && Hash(path)==won && game.Service.ActiveAdventures==0,"echo return");
            Save("echo-return"); Projection();
        }
        WalkTo(720,602); WalkTo(720,728);
    }

    // Called only after both in-world Z presses at the actual north door.
    void DoorAudit() {
        string result=game.InTrial?"admitted":game.Message;
        Check(game.ReadSummit().Ready && !game.Pending && w.AtQuay,"pass or map");
        if(blocked) {
            Check(!game.InTrial && game.Walking && game.Service.ActiveAdventures==0 &&
                  result=="山门未开放，请核对主线交付。","failed to reproduce");
            using var admission=new RaidBuildLock(new ProgressionCatalog(cfg),ExpeditionHall.Version,"solo");
            Check(!admission.TryEnter(0,"solo",ExpeditionHall.Version,P,out _,out var why) && why==badRound,"wrong refusal reason");
            Save("admission-refused");
        } else Check(game.InTrial && game.Running && game.Service.ActiveAdventures==1,"blocked trial");
        File.WriteAllText(prefix+"door.csv",$"{variant},{wins},{(cold?"cold":"first")},{frame},{P.market.Round},{wireHash},{projected},{game.ReadSummit().Ready},{result},{game.Service.ActiveAdventures},{game.Ended}\n");
    }

    void Run(){
        if(!cold) {
            Check(!Directory.Exists(user),"expected fresh case");
            Directory.CreateDirectory(data);
            Open(); Chapters(); Projection(); Echoes();
        } else {
            Check(File.Exists("receipt.sha256") && Directory.Exists(dir),"missing first run");
            node="cold"; restarts=1;
            Open();
            Check(Hash(path)==File.ReadAllText("receipt.sha256") && game.Ended==!blocked,"cold reopen changed save");
            Projection();
        }
        Check(P.echo.Wins==wins && P.echo.Pieces==wins && P.level==50 && XP==76433 &&
              P.claimedRewards.Count==36 && game.ReadSummit().Ready && w.Near=="gate","before summit");
        var before=Hash(path);
        Finale(cold && !blocked);
        Check((Hash(path)==before)==(cold || blocked) && P.world.worldFlags.Count(s=>s==TrialGate.CompletionFlag)==(blocked?0:1) &&
              final==(blocked?0:1) && P.echo.Wins==wins && !game.Pending && game.Service.ActiveAdventures==0,"settlement");
        if(!cold) File.WriteAllText("receipt.sha256",Hash(path));
    }
}
}}
