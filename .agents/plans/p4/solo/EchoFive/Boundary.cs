using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure {
public sealed partial class M4Game {
internal sealed partial class Tour {
    readonly string mode=Environment.GetEnvironmentVariable("PROBE_MODE");
    readonly string variant=Environment.GetEnvironmentVariable("PROBE_VARIANT");
    readonly int wins=int.Parse(Environment.GetEnvironmentVariable("PROBE_WINS"));
    bool expectedRefusal=>variant=="original" && wins>=3;
    static string Digest(string text)=>Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text)));
    const string Material="iron_ore";
    const string InvalidMarket="市场轮次、货架或订单数量异常";
    int Ore=>P.materials.Single(m=>m.itemId==Material).quantity;
    string Market {
        get { using var d=JsonDocument.Parse(ProfileCodec.Encode(P));
              return d.RootElement.GetProperty("market").GetRawText(); }
    }
    string wireStatus="";
    string verdict="";
    void Record(string step){
        Save(step);
        var b=P.market;
        b.Validate(P);
        var header="mode,version,wins,step,level,main,claims,echo,pieces,ready,map,active,ended,round,revision,gold,ore,bought,orders,mails,unclaimed,marketSha,wireSha,saveSha,backupSha,wire,verdict,frames\n";
        if(!File.Exists("state.csv")) File.WriteAllText("state.csv",header);
        using var log=new StreamWriter("state.csv",true);
        Row(log,mode,variant,wins,step,P.level,P.encounterCounter,P.claimedRewards.Count,P.echo.Wins,P.echo.Pieces,
            game.ReadSummit().Ready,w.MapId,game.Service.ActiveAdventures,game.Ended,b.Round,b.Revision,P.gold,Ore,
            MarketLedger.Bought(P,Material),b.Orders.Count,b.Mails.Count,MarketMailBox.Pending(P),Digest(Market),
            Digest(RaidBuildLock.Pack(P)),Hash(path),Hash(path+".bak"),wireStatus,verdict,frame);
    }
    void Trade(){
        var before=P.gold; int ore=Ore;
        var buy=MarketLedger.Buy(game.Service,Material,2);
        Check(MarketLedger.Commit(game.Service,buy,out string msg),"buy "+msg);
        Check(P.gold==before-48 && Ore==ore+2 && MarketLedger.Bought(P,Material)==2,"shop result");
        Check(AuctionBook.Open(game.Service,null,out msg),"open auction "+msg);
        var auction=new AuctionBook(game.Service);
        var row=auction.Materials.Single(r=>r.ItemId==Material);
        var order=auction.Post(row,1,row.Bid);
        Check(order.WillSell && AuctionBook.Confirm(game.Service,order,out msg),"posting "+msg);
        Check(P.market.Orders.Single().Proceeds==9 && Ore==ore+1,"consignment");
        Record("purchase-and-consign");
    }
    void Ready(bool ended){
        Check(P.encounterCounter==16 && P.claimedRewards.Count==36 && P.level==50 && XP==76433 &&
              P.echo.Wins==wins && P.echo.Pieces==wins && P.echo.Pending==null && game.ReadSummit().Ready &&
              !game.Pending && game.Walking && game.Service.ActiveAdventures==0 && game.Ended==ended &&
              P.world.worldFlags.Count(flag=>flag==TrialGate.CompletionFlag)==(ended?1:0),"story state");
        Check(P.market.Round==(16+wins)/3 && P.market.Orders.Single().Proceeds==9 &&
              MarketLedger.Bought(P,Material)==2 && MarketMailBox.Pending(P)==(wins>0?1:0),"live market");
    }
    void Seed(){
        if(wins==0){ Chapters(); Grow(); Trade(); }
        else {
            Check(P.echo.Wins==(wins==2?0:wins-1),"wrong seed");
            Cross();
            for(int i=(int)P.echo.Wins;i<wins;i++){
                node="echo-"+i;Enter(i);
                Check(game.Echo?.Index==i && !game.InTrial,"echo door");
                var pilot=new EchoPilot();
                while(game.Running && tick<30000){
                    var (x,y,k)=pilot.Keys(game,tick,false);pilot.Held(k);Frame(x,y,k);
                }
                Check(w.DoorResult && game.Cleared && !game.Pending && P.echo.Wins==i+1 &&
                      P.echo.Pieces==i+1 && P.echo.Pending==null && w.Option==1,"echo settlement");
                Row(rooms,attempts,node,P.level,tick,B.Hp,phase2,interrupts,"win");
                Record("echo-"+(i+1));
                if(i+1==wins)Tap(RightArrow);
                Tap(Z);Check(game.Walking && w.AtQuay==(i+1<wins),"exit");
            }
            if(wins==2){
                Check(P.market.Orders.Count==0 && P.market.Mails.Single().Gold==9 && MarketLedger.Bought(P,Material)==0,"new market round");
                Trade();
            }
        }
        Ready(false);Record("seed");
    }
    void Run(){
        Check(Directory.Exists(user)!=(mode=="seed" && wins==0),"fixture path");
        Directory.CreateDirectory(data); Open();
        if(mode=="seed") Seed();
        else if(mode=="gate") GateCase();
        else Restart();
    }
    internal static void Start(){
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        using var net=new NetWatch();
        var t=new Tour();
        string prefix=t.mode+"-";
        using(journey=new StreamWriter(prefix+"journey.csv"))using(rooms=new StreamWriter(prefix+"rooms.csv"))
        using(ticks=new StreamWriter(prefix+"ticks.csv"))using(events=new StreamWriter(prefix+"events.csv")){
            journey.WriteLine("index,frame,node,action,level,xp,encounter,claims,lastClaim,gold,materials,inventory,equipped,skills,echoWins,pieces,patterns,reversed,summit,ended,pending,active,map,sha256");
            rooms.WriteLine("attempt,node,level,ticks,hp,phase2,interrupts,result");
            ticks.WriteLine("first,count,node,x,y,key");events.WriteLine("frame,node,tick,event,detail");
            try { t.Run();t.Check(net.Count==0,"network");
                Console.WriteLine($"PASS {t.variant} {t.mode} wins={t.wins} frames={t.frame} checks={t.saved} status={t.verdict} System.Net={net.Count}");
            } catch(Exception e){Console.Error.WriteLine(e);Environment.ExitCode=1;}
            finally{t.Flush();}
        }
    }
    void GateCase(){
        node="summit";Ready(false);
        var before=ProfileCodec.Encode(P);var prior=Hash(path);var backup=Hash(path+".bak");
        var market=Market;var wire=RaidBuildLock.Pack(P);
        Record("town");
        try {
            var view=RaidBuildWire.Read(wire);
            Check(view.encounterCounter==0 && view.echo.Wins==wins && view.market.Round==wins/3 &&
                  view.market.Stock.Count+view.market.Orders.Count+view.market.Mails.Count==0 &&
                  RaidBuildLock.Pack(view)==wire,"wire projection");
            wireStatus="OK";
        } catch(ArgumentException e) when(e.Message==InvalidMarket){wireStatus=e.Message;}
        Check((wireStatus==InvalidMarket)==expectedRefusal && before==ProfileCodec.Encode(P),"read projection");
        Gate(game.Options.FindIndex(o=>o.name.Contains("抹平者")));
        Check(host.visitPage==VisitPage.Summit,"summit menu");Tap(Z);
        Check(w.Destination==QuayMap.Summit,"mark");Cross();Enter(QuayMap.Summit);
        Check(Hash(path)==prior && Hash(path+".bak")==backup && before==ProfileCodec.Encode(P),"changed at admission");
        if(expectedRefusal){
            verdict=game.Message;
            Check(!game.InTrial && w.AtQuay && verdict=="山门未开放，请核对主线交付。","gate diagnostic");
            Ready(false);Record("refused");return;
        }
        verdict="admitted";
        var trial=game.Trial;
        Check(game.InTrial && trial.Sample.Seats.Length==1 && trial.Sample.Seats[0].Job==P.classId,"solo sword");
        Record("admitted");int mask=0;
        while(game.Running && tick<10000){
            var f=trial.Sample;
            if((mask&(1<<f.Step))==0){Milestone("phase:"+f.Step);mask|=1<<f.Step;}
            var c=RaidPilot.Next(f,0).Combat;
            InputKey k=c.Guard?D:c.Break?S:c.BasicAttack?X:None;
            Frame(c.Horizontal,c.Depth,UnityKeyboardAdapter.IsHeld(k)?None:k);
        }
        Check(mask==63 && game.Cleared && !game.Pending && !game.Ended && Hash(path)==prior &&
              Hash(path+".bak")==backup && before==ProfileCodec.Encode(P),"pre-confirm settlement");
        Row(rooms,attempts,node,P.level,tick,trial.Hp,mask,"","win");Record("victory");Tap(Z);
        Check(!w.AtQuay && host.visitPage==VisitPage.SouthGate && host.storyIndex==host.ReadStory().Pages.Count-1,
              "town ending");
        Ready(true);var clone=P.Clone();clone.world.worldFlags.Remove(TrialGate.CompletionFlag);
        Check(before==ProfileCodec.Encode(clone) && market==Market && Hash(path+".bak")==prior && Hash(path)!=prior,
              "only completion flag should change");
        Record("ending");
    }
    void Restart(){
        node="restart";Ready(!expectedRefusal);Record("reopen");
        var before=P.gold;
        if(wins>0){
            var letter=P.market.Mails.Single();
            var claim=MarketMailBox.Claim(game.Service,letter.Id);
            Check(MarketLedger.Commit(game.Service,claim,out string msg),"claim "+msg);
            Check(P.gold==before+9 && MarketMailBox.Pending(P)==0 && !MarketMailBox.Claim(game.Service,letter.Id).Ok,"mail once");
            Record("mail-claimed");
        }
        var auction=new AuctionBook(game.Service);
        var cancel=auction.Cancel(auction.Orders.Single());int ore=Ore;
        Check(AuctionBook.Confirm(game.Service,cancel,out string note),"cancel "+note);
        Check(Ore==ore+1 && P.market.Orders.Count==0,"return escrow");
        var buy=MarketLedger.Buy(game.Service,Material,1);
        Check(MarketLedger.Commit(game.Service,buy,out note),"buy "+note);
        var saved=Hash(path);
        Check(!MarketLedger.Commit(game.Service,buy,out note) && !MarketLedger.Buy(game.Service,Material,1).Ok &&
              Hash(path)==saved && Ore==ore+2 && MarketLedger.Bought(P,Material)==3 && P.gold==before+(wins>0?9:0)-24,
              "replayed quote / stock");
        Record("cancel-and-buy");Open();Check(saved==Hash(path),"post-trade reopen");Record("trade-reopen");
    }
}
}}
