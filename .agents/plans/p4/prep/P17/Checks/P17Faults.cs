using System;
using System.IO;
using DnfPixel.Expedition;
using static DnfPixel.Adventure.P17Probe;

namespace DnfPixel.Adventure
{
    internal static class P17Faults
    {
        internal static void Verify(bool swap)
        {
            string room = swap ? "R2" : "R1", host = swap ? "b":"a", guest = swap ? "a":"b";
            var valid=new[]{true,false};
            int locks=0; bool build=true;
            var party=new QuayParty(room,host,guest,i=>valid[i],run=>build && ++locks>0);
            QuayTicket A()=>party.Ticket(0);
            QuayTicket B()=>party.Ticket(1);
            Check(!party.Ready(B()),"guest missing eligibility");
            valid[1]=true;
            void Load()
            {
                Check(party.Ready(A()) && party.Ready(B()) && party.AtRing(A(),true) && party.AtRing(B(),true),"ready");
                Check(party.ConfirmRing(A()) && party.ConfirmRing(B()) && party.Phase==QuayPhase.Loading,"load");
            }
            Load(); var old=A();
            Check(party.Cancel(B()) && party.Phase==QuayPhase.Lobby && !party.Loaded(old,true),"cancel");
            Load(); Check(!party.Loaded(old,true),"previous transfer");
            party.Advance(14999);
            Check(party.Loaded(A(),true) && !party.Loaded(A(),true),"duplicate");
            party.Advance(1);
            Check(party.Phase==QuayPhase.Lobby,"15s");
            Load();
            var otherRoom=B(); otherRoom.RoomId="old";
            Check(!party.Loaded(otherRoom,true) && !party.Dispatch(0,B(),QuayCommand.Loaded),"room and seat binding");
            Check(party.Loaded(A(),true) && party.Disconnect(1) && party.Phase==QuayPhase.Lobby,"disconnect before commit");
            Check(!party.Reconnect(1,host) && party.Reconnect(1,guest) && party.Arrived(B()),"only same player reconnects");
            Load();
            Check(party.Loaded(A(),true) && party.Loaded(B(),true) && !party.Cancel(A()),"committed cannot revoke");
            old=B();
            long landing=party.Snapshot(0).Landing;
            Check(party.Arrived(A()) && party.Disconnect(1) && party.Phase==QuayPhase.Committed,"hold commit");
            Check(!party.AtGate(A(),true) && party.Reconnect(1,guest) && !party.Arrived(old),"no opening until ack");
            Check(B().Transfer==old.Transfer && party.Arrived(B()) && party.Snapshot(1).Landing==landing,"repair same transfer");
            void Gate()
            {
                Check(party.AtGate(A(),true) && party.AtGate(B(),true),"two seats by gate");
            }
            Gate(); old=A();
            Check(party.Open(A()) && party.AtGate(A(),false) && !party.Open(old) && party.Open(B()) && locks==0,"left circle");
            Check(party.AtGate(A(),true) && party.Cancel(A()) && !party.Open(B()),"cancel at gate");
            Gate(); valid[1]=false;
            Check(!party.Open(B()) && locks==0,"guest eligibility expired");
            valid[1]=true; build=false; Gate();
            Check(party.Open(A()) && !party.Open(B()) && party.Phase==QuayPhase.Quay,"lock rejected");
            build=true; Gate(); old=B();
            Check(party.Open(A()) && party.Disconnect(1) && party.Reconnect(1,guest) && party.Arrived(B()),"disconnect before opening");
            Gate();
            Check(!party.Open(old),"stale gate input");
            var one=swap?A():B(); var two=swap?B():A();
            Check(party.Open(one) && party.Open(one) && locks==0 && party.Open(two) && !party.Open(one) && !party.Open(two) && locks==1,"both gate orders");
            string run=party.RunId;
            Check(party.Disconnect(1) && !party.Leave(A()) && party.Reconnect(1,guest) && party.Arrived(B()) && party.RunId==run && locks==1,"rejoin battle");
            Check(!party.Finish("old-run",true) && party.Finish(run,false) && !party.Finish(run,true),"one verdict");
            old=A();
            Check(party.Vote(A(),QuayExit.Retry) && party.Disconnect(1) && party.Reconnect(1,guest) && party.Arrived(B()),"retry reset");
            Check(party.Vote(B(),QuayExit.Retry) && !party.Vote(old,QuayExit.Retry) && locks==1 && party.Vote(A(),QuayExit.Retry),"unanimous retry");
            Check(locks==2 && party.RunId!=run && !party.Finish(run,true) && party.Finish(party.RunId,true),"new attempt");
            Check(!party.Leave(A()) && !party.Vote(A(),QuayExit.Home) && !party.Vote(B(),QuayExit.Retry),"settlement barrier");
            Check(party.Settled(A(),true) && !party.Settled(A(),false),"first win retained");
            if(swap)
            {
                Check(party.Disconnect(0) && party.Settled(B(),false) && party.Phase==QuayPhase.Results,"wait for peer");
                Check(party.Reconnect(0,host) && party.Arrived(A()),"peer present again");
            }
            else Check(party.Disconnect(1) && party.Reconnect(1,guest) && party.Arrived(B()) && party.Settled(B(),false),"rejoin settlement");
            Check(party.TargetMap==QuayParty.Town,"first clear goes home");
            Check(party.Loaded(B(),false) && !party.Vote(A(),QuayExit.Retry) && party.Phase==QuayPhase.Results,"return failed after settlement");
            Check(party.Vote(A(),QuayExit.Home) && party.Vote(B(),QuayExit.Home) && party.Loaded(B(),true) && party.Loaded(A(),true),"retry home");
            Check(party.Arrived(B()) && party.Arrived(A()) && party.Snapshot(0).Y==728 && party.Snapshot(1).Y==602 && party.RunId==null,"per player handoff");
            Load(); Check(party.Loaded(A(),true) && party.Loaded(B(),true) && party.Arrived(B()) && party.Arrived(A()),"next visit");
            Gate(); Check(party.Open(A()) && party.Open(B()) && party.Finish(party.RunId,false),"another battle");
            Check(party.Vote(A(),QuayExit.Retry) && party.Vote(B(),QuayExit.Home) && party.Phase==QuayPhase.Closed && locks==3,"mismatched exits dissolve");
            Check(!party.Reconnect(1,guest) && !party.Ready(A()),"closed room stays closed");
            party=new QuayParty(room+"-new",host,guest,i=>valid[i],run=>true);
            Check(!party.Ready(old),"old ticket in replacement room");
            Load(); Check(party.Loaded(A(),true) && party.Loaded(B(),true) && party.Arrived(B()) && party.Arrived(A()),"host exit trip");
            Gate(); Check(party.Open(A()) && party.Open(B()) && party.Close() && !party.Finish(party.RunId,true),"shutdown never resolves battle");
            Console.WriteLine($"PASS {room} host={host}: expiry, cancel, stale tickets, pre/post commit reconnect, gate race, lock, retry, receipt barrier, first handoff, split exit");
        }
    }
}
