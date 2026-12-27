using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using static DnfPixel.Adventure.SummonArt;

// Call the compiled GroundFrame sampler and capture the original Ground method's drawing requests.
// No rendering or BattleSimulation ticks: changes of facing, time and Walking are synthetic.
internal sealed class GroundProbe
{
    sealed class BattleSimulation
    {
        public int Facing,Age;
        public bool Walking;
        public BattleSimulation Summon=>this;
        public float X=>110;
        public float Y=>90;
    }
    sealed class Sprite
    {
        public string path;
        public int slot;
        public static implicit operator bool(Sprite s)=>s!=null;
    }
    sealed class SpriteRenderer { public bool flipX; }
    readonly List<Sprite> layers=new List<Sprite>();
    readonly Dictionary<string,bool> found=new Dictionary<string,bool>();
    readonly BattleSimulation sim=new BattleSimulation();
    readonly SpriteRenderer renderer=new SpriteRenderer();
    int facing, turnStart, turnLength, turnBase;
    bool walking;
    static void Need(bool ok,string why)
    {
        if (!ok) throw new InvalidDataException("J38 battle: "+why);
    }
    Sprite Frame(string name,int slot,int w=64,int h=64,float ground=56,float ppu=16)
    {
        if (!found.ContainsKey(name)) found[name]=File.Exists("Project/Assets/Resources/P4/"+name+".png");
        Need(found[name] && w==256 && h==192 && ground==179.5f && ppu==32,"frame "+name);
        return new Sprite {path=name,slot=slot};
    }
    void Place(int layer, Sprite sprite,float x,float y,int z,bool left)
    {
        Need(layer==3+layers.Count && !left && x==sim.X && y==sim.Y && z==(layer==3 ? 99 : 101),"placement");
        layers.Add(sprite);
    }

    // INSERT_GROUND

    void Segment(int face,bool moving,int start,int length,int duration,StreamWriter log)
    {
        sim.Facing=face;
        sim.Walking=moving;
        var changes = new List<(string page,int slot)>();
        for (int i=0;i<duration;i++)
        {
            sim.Age++;
            renderer.flipX=face<0;
            layers.Clear();
            var body=Ground(sim,renderer,100);
            var (page,slot)=GroundFrame(i,start,length,face<0,moving);
            string prefix="J38/"+(page=="motion"?"":page+"-");
            Need(!renderer.flipX && body.path=="J38/"+page && body.slot==slot && layers.Count==2 &&
                layers[0].path==prefix+"spirit" && layers[1].path==prefix+"fx" && layers.All(t=>t.slot==slot),
                $"{start} layer path/index at tick {i}");
            Need(slot>=0 && slot<(page=="motion"?32:page=="bridge"?64:60),"slot range");
            if (changes.Count==0 || changes.Last()!=(page,slot))
            {
                log.WriteLine($"{start},{i},{page},{slot}");
                changes.Add((page,slot));
            }
        }
        Verify(changes,start,length,face<0,moving);
    }
    static void Verify(List<(string page,int slot)> rows,int start,int length,bool left,bool moving)
    {
        for (int i=0;i<length-1;i++) Need(rows[i]==("bridge",start+i),"start/turn/stop sequence "+start);
        if (!moving)
        {
            Need(rows.Last().page=="idle" && rows[length-1]==("idle",0),"stop -> idle "+start);
            return;
        }
        int accel=left ? 36 : 18;
        int walk=left ? 8 : 0, run=walk+16;
        int landing=start switch { 0=>1, 28=>0, 46=>0, 55=>4, _=>throw new InvalidDataException() };
        int walkSupport=left?0:4, runSupport=left?4:0;
        int ramp=rows.FindIndex(r=>r==("bridge",accel+1));
        Need(ramp>length && rows[ramp+1]==("bridge",accel+2) && rows[ramp+2]==("bridge",accel+3),"acceleration "+start);
        var lead=rows.Take(ramp).Skip(length-1).Select(r=>r.page=="motion"?r.slot-walk:-1).ToArray();
        var tail=rows.Skip(ramp+3).Select(r=>r.page=="motion"?r.slot-run:-1).ToArray();
        void Cycle(int[] slots,int first)
        {
            Need(slots.Length>=2 && slots[0]==first,$"initial phase {start} {string.Join(',',slots)}");
            for(int i=1;i<slots.Length;i++)
                Need(slots[i]==(slots[i-1]+1)%8,$"phase jump {start} {string.Join(',',slots)}");
        }
        Cycle(lead,landing);
        Need(lead.Last()==walkSupport,"walk support "+start);
        Cycle(tail,runSupport);
        Need(tail.Length>=16,"two running cycles");
    }
    public static void Run()
    {
        using var log=new StreamWriter("ground.csv");
        log.WriteLine("start,tick,page,slot");
        foreach(int direction in new[]{1,-1})
        {
            var p=new GroundProbe {facing=direction};
            p.Segment(direction,true,direction>0?0:28,direction>0?9:4,420,log);
            p.Segment(-direction,true,direction>0?46:55,9,420,log);
            p.Segment(-direction,false,direction>0?32:9,direction>0?4:9,100,log);
        }
        Console.WriteLine("J38 Ground PASS: 1880 sampled ticks, bilateral starts/turns/stops, walk support -> accelerate -> run R0/L4, 2 cycles, 3 actual layer keys and no mirroring");
    }
}
