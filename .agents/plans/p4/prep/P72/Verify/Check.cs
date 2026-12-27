using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using Capture;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using static DnfPixel.SideAdventures.SideActivity;
using static DnfPixel.SideAdventures.SideResult;

static class Check
{
    static CombatConfig config;
    static int checks;
    static string scenario;
    static void Need(bool value,string label)
    {
        if (!value) throw new Exception(scenario+": "+label);
        File.AppendAllText("checks.tsv",$"{++checks}\t{scenario}\tPASS\t{label}\n");
    }
    static Campaign Start(string id,string role,int version)
    {
        var owner=new ExpeditionOwner("local",id);
        var seed=ExpeditionFixture.Open(config,scenario,owner,role);
        var game=new Campaign(config,seed.StorageDescription,role);
        game.Sides=new SideStore(game.Service,id,version);
        return game;
    }
    static string Run()=>Guid.NewGuid().ToString("N");
    static SideResult Win(Campaign game,SideActivity activity)=>game.Sides.FinishSolo(activity,Run(),true,false);
    static string Snapshot(Campaign game)
    {
        var files=Directory.EnumerateFiles(scenario,"*",SearchOption.AllDirectories).Where(f=>!f.EndsWith(".writer")).OrderBy(f=>f);
        return ProfileCodec.Encode(game.P)+string.Join(";",files.Select(f=>f+":"+File.GetLastWriteTimeUtc(f).Ticks+":"+File.ReadAllText(f)));
    }
    static bool Frame(int x,int y,int w,int h,float left,float top,float scale)
    {
        if (GUI.atlas.Count!=1) return false;
        var (d,uv)=GUI.atlas[0];
        return d.x==left && d.y==top && d.width==scale*w && d.height==scale*h &&
            Math.Round(320*uv.x)==x && Math.Round(160*(1-uv.yMax))==y &&
            Math.Round(320*uv.width)==w && Math.Round(160*uv.height)==h;
    }
    static void Read(Campaign game,string id,bool sail,bool badge)
    {
        var capture=new RecordedHud(game,id);
        string before=Snapshot(game);
        capture.Page();
        Need(capture.labels.Contains("插页 · 雾帆")==sail && capture.labels.Contains("暮铃镇志")==!sail,"insert affordance");
        int n=capture.Length, lamps=capture.Lights;
        if (sail)
        {
            capture.Page("翻至卷末");
            Need(capture.Position==n-1,"ordinary last page");
            capture.Page("插页 · 雾帆");
            Need(capture.labels.Contains("雾帆") && Frame(0,0,320,88,236,20,2),"insert text and UV");
            capture.Page("合起插页"); capture.Page();
            Need(capture.Position==n-1 && n==capture.Length && lamps==capture.Lights && !capture.labels.Contains("雾帆"),"return to exact page; lights unchanged");
            capture.Page("插页 · 雾帆"); capture.Page("序 · 南门");
            Need(capture.Position==0 && !capture.labels.Contains("雾帆"),"chapter directly closes insert");
            capture.Page("插页 · 雾帆"); capture.Page("返回正文");
            Need(capture.Position==0 && GUI.atlas.Count==0,"return from bookmark");
        }
        capture.Name(id);
        Need(capture.labels.Contains("双影")==badge && (badge?Frame(56,92,72,24,724,10,2):GUI.atlas.Count==0),"nameplate text and UV");
        capture.Name("same-name-other-id");
        Need(!capture.labels.Contains("双影") && GUI.atlas.Count==0,"never on an inactive roster target");
        foreach (var (left,top,scale) in new[]{(0,-808,2f),(160,90,.625f),(626,128,.375f)})
        {
            capture.canvas.Map(game.Rumors,left,top,scale);
            Need((sail?Frame(0,92,48,64,left+144*scale,top+584*scale,scale):GUI.atlas.Count==0) &&
                  capture.canvas.landmarks.Contains(RecordedCanvas.LandmarkLayer(game.Rumors,3)),"pier, overview, festival transform "+scale);
        }
        capture.canvas.Map(game.Rumors,-1000,-808,2);
        Need(GUI.atlas.Count==0 && capture.canvas.loads==(sail||badge?1:0),"camera culling; lazy single load");
        if(sail) capture.Page("插页 · 雾帆");
        capture.RosterId="swapped"; capture.Page();
        Need(!capture.labels.Contains("雾帆") && !capture.labels.Contains("插页 · 雾帆"),"stale game on seat switch closes bookmark");
        capture.Name("swapped");
        Need(!capture.labels.Contains("双影"),"no stale badge");
        capture.canvas.Map(game.Rumors,160,90,.625f);
        Need(GUI.atlas.Count==0 && capture.canvas.Disposed(),"no stale lamp; release texture");
        Need(before==Snapshot(game),"no profile, main, backup or pending file changed by display");
    }

    static void Missing(Campaign game,string id)
    {
        string before=Snapshot(game);
        var ui=new RecordedHud(game,id);
        ui.canvas.unavailable=true;
        ui.Page("插页 · 雾帆");
        Need(ui.labels.Contains("雾帆") && ui.labels.Contains("西河渡口   /   首航夜记"),"missing image: readable insert");
        ui.Name(id);
        Need(ui.labels.Contains("双影") && GUI.atlas.Count==0,"missing image: text badge");
        ui.canvas.Map(game.Rumors,160,90,.625f);
        Need(ui.canvas.loads==1 && GUI.atlas.Count==0 && ui.canvas.landmarks.Contains("ferry_rope") && before==Snapshot(game),"missing image: keep existing pier, no repeated load");
    }

    static void Main()
    {
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true});
        const string a="default", b="99112233445566778899112233445566";
        scenario="首航";
        var g=Start(a,"swordsman",13);
        Need(g.Rumors.RiverOpen && !g.Rumors.Chapter(3).Done && !g.Sides.State.MistSail,"legacy open river is not new sail");
        Need(g.Sides.FinishSolo(MistCrossing,Run(),false,false)==Rejected && Win(g,MirrorHall)==Rejected,"no defeat or future award in V13");
        Read(g,a,false,false);
        using(new FileStream(g.Service.StorageDescription+".writer",FileMode.CreateNew,FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose))
        {
            Need(Win(g,MistCrossing)==Retry && g.Sides.Pending,"locked commit remains pending");
            Read(g,a,false,false);
        }
        g=Start(a,"swordsman",13);
        Need(g.Sides.Retry()==Applied && Win(g,MistCrossing)==AlreadyApplied && !g.Rumors.Chapter(3).Done,"recover first voyage without old ferry completion");
        Read(g,a,true,false);
        scenario="双职";
        g=Start(b,"summoner",15);
        Need(g.Sides.FinishSolo(MirrorHall,Run(),true,true)==Rejected,"practice no award");
        Need(Win(g,MirrorHall)==Applied && Win(g,MirrorHall)==AlreadyApplied,"mirror may precede voyage");
        Read(g,b,false,true);
        Need(Win(g,LanternWalk)==Applied && g.Sides.Choose(LanternScene.CopperLeaf,true)==Applied,"festival choice");
        Read(g,b,false,true);
        Need(Win(g,MistCrossing)==Applied,"independent first voyage");
        g=Start(b,"summoner",15);
        Read(g,b,true,true);
        Missing(g,b);
        Read(Start(a,"swordsman",15),a,false,false);
        scenario="补遗在先";
        g=Start(a,"swordsman",14);
        Need(g.OpenSite("ferry_pier"),"open existing pier");
        g.PickSiteRow(1); g.PickSiteRow(1);
        Need(g.Rumors.Chapter(3).Done && !g.Sides.State.MistSail,"old ferry lamp does not grant sail");
        Read(g,a,false,false);
        var prior=new RecordedHud(g,a);
        int lamps=prior.Lights, pages=prior.Length;
        Need(Win(g,MistCrossing)==Applied && g.Rumors.Chapter(3).Done && prior.Lights==lamps && prior.Length==pages,
            "voyage preserves old ferry light, pages and ending count");
        Read(g,a,true,false);
        Console.WriteLine($"PASS {checks} offline display checks");
    }
}
