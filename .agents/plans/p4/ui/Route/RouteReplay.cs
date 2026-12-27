using System;
using System.IO;
using System.Linq;
using System.Text.Json;

namespace DnfPixel.Adventure
{
    internal sealed partial class RecordedJournal
    {
        static byte[] Floor(string name) => File.ReadAllBytes("Assets/Resources/TownV02/"+name+".bytes");
        const int Ink=0,Gold=1,Ivory=2;
        bool paint = true, guideBridge;
        string guideDestination;
        double guideX, guideY, j01NextPath;
        byte[] guideMask;
        GuidePath guidePath;
        int strokes;
        void TrialLine(int x,int y,int w,int h,int color)
        {
            Panel(x,y,w,h);
            strokes++;
        }
        bool MapSiteVisible(string id) => id=="south_ring" ? world.SouthRingOpen : game.LandmarkVisible(id);
        static void Walk(Action<bool,string> need,TownWalkV02 nav,bool bridge,GuidePath path)
        {
            foreach (int p in path.Points.Skip(1))
            {
                int dx=p%1536-(int)nav.X,dy=p/1536-(int)nav.Y;
                need((dx==0 || dy==0) && nav.Move(dx,dy,bridge,false) && (int)nav.X==p%1536 && (int)nav.Y==p/1536,"blocked segment");
            }
        }
        internal static void TestMasks(Action<bool,string> need)
        {
            var broken=Floor("broken"); var repaired=Floor("repaired");
            var path=new GuidePath();
            foreach (bool bridge in new[] {false,true})
            {
                var nav = new TownWalkV02(broken,repaired);
                foreach (var site in mapSites)
                {
                    nav.Move(.25,-.125,bridge,false);
                    need(path.Find(bridge ? repaired : broken,nav.X,nav.Y,site.x,site.y),"no path: "+site.id);
                    Walk(need,nav,bridge,path);
                    need(site.id=="south_ring" ? Math.Pow(nav.X-site.x,2)+Math.Pow(nav.Y-site.y,2)<1600 : nav.Nearby(false)==site.id,"wrong site "+site.id);
                }
            }
            need(!path.Find(new byte[broken.Length],720,728,720,764) && path.Points.Count==0,"blocked start retained route");
            need(!StreetRoute.ClearOfHero(640,217,640,360) && !StreetRoute.ClearOfHero(530,360,640,360) && StreetRoute.ClearOfHero(500,360,640,360),"sprite exclusion");
            Console.WriteLine("PASS all 13 destinations through TownWalkV02.Move on both masks, fractional starts, hero bounds");
        }
        internal void Spawn(Action<bool,string> need)
        {
            var target=new StreetRoute(game,world);
            need(target.Site=="gate" && RouteDirections(target,false).StartsWith("已到达南门"),"new game arrival");
            world.Shortcut(5);
            need(world.Near==null && RouteDirections(new StreetRoute(game,world),true).StartsWith("已到达南门"),"frozen street map lost arrival");
            world.Close();
            world.Touch("gate"); game.PickSiteRow(0);
            var trail=game.Trail;
            need(trail.Active && new StreetRoute(game,world).Site==null,"stale marker on trail");
            trail.Move(87,0); trail.Move(0,-65);
            need(trail.Near==TrailStop.Lamp,"lamp detour");
            RouteWhiteStone(trail);
            need(strokes>0 && trail.Move(0,WhiteStoneTrail.StoneY-trail.Y) && trail.Move(149,0) && trail.Near==TrailStop.Stone,"trail route");
            trail.Move(-274,0); trail.Move(0,25); world.TouchTrail();
            need(game.Walking && new StreetRoute(game,world).Site=="gate","trail return");
        }
        internal void Travel(Action<bool,string> need)
        {
            var t = new StreetRoute(game,world);
            need(t.Id==game.JournalLead.Id && t.Site==game.JournalLead.Site,"wrong lead");
            double x=world.Nav.X,y=world.Nav.Y;
            JournalStreet(621);
            world.Shortcut(5);
            string hint = RouteDirections(new StreetRoute(game,world),true);
            need(world.Nav.X==x && world.Nav.Y==y,"route auto-walked");
            world.Close();
            if (t.Site!="gate") need(strokes>0 && hint.Contains("沿金"),"absent route");
            Walk(need,world.Nav,world.Visual.BridgeOpen,guidePath);
            need(world.Near==t.Site && RouteDirections(t,false).StartsWith("已到达"),"trigger mismatch: "+t.Site);
            if (t.Site=="notice_board")
            {
                guideMask=new byte[guideMask.Length]; guideX=-1;
                need(RouteDirections(t,true).Contains("不可达") && guidePath.Points.Count==0,"no-path fallback");
            }
        }
        internal void Endgame(Action<bool,string> need)
        {
            need(new StreetRoute(game,world).Arrival.Contains("山门"),"final gate lost");
            var map=JsonSerializer.Deserialize<QuayMap>(Floor("Quay/bell_quay_objects"),new JsonSerializerOptions{IncludeFields=true});
            var floor=Floor("Quay/bell_quay_walkmask");
            world.LoadTown = spawn => { var nav = new TownWalkV02(Floor("broken"),Floor("repaired")); if (!spawn) nav.LandWest(); return nav; };
            for (int gate=0;gate<=QuayMap.Summit;++gate)
            {
                need(world.MarkDoor(gate),"mark door");
                var t=new StreetRoute(game,world);
                need(t.Site=="south_ring" && t.Id==QuayMap.Ids[gate],"not a ring route");
                JournalStreet(621);
                Walk(need,world.Nav,world.Visual.BridgeOpen,guidePath);
                need(world.Near=="south_ring" && RouteDirections(t,false).StartsWith("已到达"),"ring arrival");
                world.Touch(world.Near); world.Decide(false);
                need(!world.AtQuay && world.Destination==gate,"cancel transfer");
                world.LoadQuay = () => throw new IOException();
                world.Touch(world.Near); world.Decide(true);
                need(!world.AtQuay && world.Destination==gate,"failed transfer changed destination");
                world.LoadQuay = () => new QuayWalk(map,floor);
                world.Touch(world.Near); world.Decide(true);
                need(world.AtQuay && world.Quay.Guide==gate && new StreetRoute(game,world).Site==null,"quay route not switched");
                void Follow(int door)
                {
                    var q = world.Quay;
                    foreach(int pos in q.Route().Skip(1).ToArray())
                    {
                        int dx=pos%640-(int)q.X,dy=pos/640-(int)q.Y;
                        need(Math.Abs(dx)+Math.Abs(dy)==1 && q.Move(dx,dy),"quay collision");
                    }
                    need(q.Nearby()==door,"quay interaction");
                }
                Follow(gate);
                if (gate==QuayMap.Summit)
                {
                    world.Touch(world.Near); world.Decide(true);
                    need(game.InTrial && world.Destination<0,"trial entrance");
                    game.Leave(); world.Sync();
                }
                world.Quay.PointTo(QuayMap.Home); Follow(QuayMap.Home);
                world.Touch(world.Near); world.Decide(true);
                need(!world.AtQuay && world.Destination<0 && new StreetRoute(game,world).Site=="gate","town route reset");
            }
            Console.WriteLine("PASS four echo doors, summit enter/leave, cancel, load failure, transfer, return");
        }
    }
}
