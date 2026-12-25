// Compile with the project's rule sources. Paths are in screen space, positive Y down.
using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using DnfPixel.Combat;
using DnfPixel.World;

public static class H4Trace
{
    public static void Run(CombatConfig config, MatchCollection rects, string output)
    {
        var culture = CultureInfo.InvariantCulture;
        var clip = config.Animation("walk");
        if (clip.frameMs != 110 || clip.frames.Length != 4 || !clip.loop) throw new Exception("walk config changed");
        var obstacles = rects.Cast<Match>().Select(m => new TownObstacle {
            minX = float.Parse(m.Groups[1].Value, culture), maxX = float.Parse(m.Groups[2].Value, culture),
            minY = float.Parse(m.Groups[3].Value, culture), maxY = float.Parse(m.Groups[4].Value, culture)
        }).ToArray();
        using (var writer = new StreamWriter(output)) {
            writer.WriteLine("scene,route,t_ms,dt_ms,input_x,input_depth,blocked,walking,facing,x,y_game,y_screen,scale");
            foreach (bool town in new[]{false,true}) {
                void Route(string name, params (int count,int x,int down,bool blocked,float dt)[] legs) {
                    var battle = new BattleSimulation(config, false);
                    var walk = new TownWalkController(config.worldAreas.Single(a => a.id == "dusk_town"));
                    walk.SetObstacles(obstacles);
                    int tick = 0;
                    double time = 0;
                    void Row(int x,int depth,bool blocked,double dt,bool moving) {
                        float gameY = town ? walk.Y : battle.Y;
                        writer.WriteLine(string.Join(",", new object[]{town ? "town":"battle",name,
                            time.ToString("F6",culture),dt.ToString("F6",culture),x,depth,blocked?1:0,moving?1:0,
                            town ? walk.Facing : battle.Facing,(town ? walk.X : battle.X).ToString("R",culture),
                            gameY.ToString("R",culture),(town ? 360d - gameY : gameY).ToString("F8",culture),town?"0.44":"1"}));
                    }
                    Row(0,0,false,0,false);
                    foreach (var leg in legs) for (int i=0;i<leg.count;i++) {
                        int y = town ? -leg.down : leg.down;
                        float x0 = walk.X, y0 = walk.Y;
                        if (town) walk.Tick(leg.x,y,leg.dt,leg.blocked);
                        else battle.Tick(new CombatCommand(leg.x,y));
                        time = town ? time + leg.dt : (++tick)*1000d/120;
                        Row(leg.x,y,leg.blocked,town ? leg.dt : 1000d/120,town ? walk.X!=x0 || walk.Y!=y0 : battle.Walking);
                    }
                }
                // Same 120 Hz probe in both scenes, plus real variable render intervals in town.
                const float dt = CombatFrameClock.TickMs;
                foreach (var v in new[]{("right",1,0),("left",-1,0),("up",0,-1),("down",0,1),
                    ("se",1,1),("ne",1,-1),("sw",-1,1),("nw",-1,-1)}) {
                    Route(v.Item1,(12,0,0,false,dt),(town?90:53,v.Item2,v.Item3,false,dt),(36,0,0,false,dt));
                }
                Route("turn",(12,0,0,false,dt),(49,0,-1,false,dt),(44,1,1,false,dt),(35,-1,1,false,dt),
                    (31,0,0,false,dt),(41,-1,-1,false,dt),(33,1,0,false,dt),(36,0,0,false,dt));
                Route("blocked",(109,0,-1,false,dt),(103,1,-1,false,dt),(36,0,0,false,dt));
                Route("tap",(5,1,1,false,dt),(10,0,0,false,dt),(6,0,-1,false,dt),(36,0,0,false,dt));
                if(town) Route("variable",(10,1,-1,false,16),(2,1,-1,false,88),(4,1,1,true,35),
                    (6,1,1,false,33),(7,0,1,false,9),(17,0,0,false,20));
            }
        }
    }
}
