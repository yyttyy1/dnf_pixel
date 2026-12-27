// Offline synthetic controls for the sample-only workshop.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Collections.Generic;
using DnfPixel.Input;
using DnfPixel.Combat;
using DnfPixel.P102;
using DnfPixel.P103;
using DnfPixel.P104;
using DnfPixel.P106;
using DnfPixel.SideAdventures;
using static DnfPixel.Adventure.Probe;

namespace DnfPixel.Adventure
{
    // Uses the candidate's PauseHud, PreferencesFrame, WorkshopHud, MenuKeys,
    // InputRouter and workshop. Only input edges and IMGUI painting are recorded.
    internal sealed partial class RecordedPause
    {
        readonly Campaign game;
        readonly InputRouter keys;
        readonly CharacterRoster roster;
        string RosterId => roster.Selected;
        string Key(InputActionId action) => keys.KeyLabel(action);
        internal sealed class Host
        {
            public bool AtQuay, TravelOpen, Open, Testing, IsOpen, Paused=true, CanRescue=true, SfxMuted;
            public object Party;
            public string Message="";
            public void Refresh() { }
            public void Check(double t,bool b) { }
            public void Navigate() { }
            public Host Mix=>this;
        }
        internal readonly Host world=new();
        readonly Host prefs=new(), controls=new(), localScreen=new(), bindings=new();
        bool danger, release, openKeys, keep, focused=true, settingsOpen;
        int selected, pauseRow, section;
        const int Rows=1;
        const string title="title", small="small";
        const double Now=0;
        string click;
        void Fence() { release=true; keys.ClearUnconsumed(); }
        void PausePick(int i) => throw new Exception("escaped workshop: "+i);
        void Pick(int i) => throw new Exception("settings");
        void ToggleSfx() => throw new Exception("sfx");
        void Adjust(int i,int n) => throw new Exception("adjust");
        void FinishSettings(bool b) => throw new Exception("save");
        void ConfirmScreen(bool b) => throw new Exception("screen");
        void SyncSound() => throw new Exception("sound");
        void Panel(int x,int y,int w,int h) { }
        void Label(int x,int y,int w,string text,string style,int h=42) { }
        bool Button(int x,int y,int w,string text,bool on=false)
        {
            if (click!=text && "› "+click!=text) return false;
            click=null; return true;
        }
        internal RecordedPause(Campaign c,CharacterRoster r,InputRouter input)
        { game=c; roster=r; keys=input; }
        internal StoneWorkshop Page=>stoneWorkshop;
        internal void Edge(InputKey key)
        {
            Down=key; Need(PreferencesFrame(),"keyboard capture");
            Down=InputKey.None; Need(PreferencesFrame() && PreferencesFrame(),"idle");
        }
        internal void Mouse(string text)
        {
            click=text; PauseHud(); Need(click==null,"button missing: "+text); Edge(InputKey.None);
        }
        internal void Enter()
        {
            danger=true; Need(!StoneButton,"danger"); danger=false;
            world.Party=new object(); Need(!StoneButton,"party"); world.Party=null;
            world.TravelOpen=true; Need(!StoneButton,"travel"); world.TravelOpen=false;
            Edge(InputKey.UpArrow); Need(pauseRow==PauseCount,"focus lost while idle");
            Edge(InputKey.Z); Need(Page==null,"factory key escaped rebind");
            Edge(InputKey.J); Need(Page!=null && Page.Store==game.Stones.Store,"open via remap");
        }
        internal void Capture(string name)
        {
            var cells=Page.Draw(NavHelp);
            File.WriteAllLines(name+".tsv",cells.Select(c=>$"{c.X}\t{c.Y}\t{c.W}\t{(c.Id==null?0:c.Focus?3:c.Selected?2:1)}\t{c.Text}"));
        }
    }

    internal static class Probe
    {
        static readonly List<string> Logs=new();
        static int count;
        static string job;
        static CombatConfig cfg;
        static CharacterRoster roster;
        static InputRouter keys;
        static string data;
        internal static InputKey Down;
        internal static void Need(bool ok,string detail)
        { if (!ok) throw new Exception(job+": "+detail); ++count; }
        static void Log(string note) { Logs.Add(job+"\t"+note); Console.WriteLine(Logs.Last()); }
        static Campaign Open(string id)
        {
            if (roster.Selected!=id) roster.Select(id);
            roster=new CharacterRoster(data);
            job=roster.Get(roster.Selected).ClassId;
            var game=new Campaign(cfg,roster.SavePath(id),job);
            game.Sides=new SideStore(game.Service,id,15);
            WorkshopSession.Attach(game,roster,data);
            Need(roster.Selected==id && game.Stones!=null && game.P.level==50,"V15 attach "+game.Message);
            Need(game.Stones.Open("other")==null,"stale seat");
            return game;
        }
        static string Press(StoneWorkshop ui,string id,string expected="ok")
        {
            ui.Draw("keys");
            string code=ui.Press(id);
            Need(code==expected,$"{id} got {code}, expected {expected}");
            return code;
        }
        static void Town(Campaign c)
        {
            var store=c.Stones.Store;
            var initial=store.Read();
            Need(!initial.Locked && initial.Inventory.Length==0 && initial.Progress==0 && initial.Sand==0 &&
                initial.Receipts.Count==0 && initial.Referenced.Length==6 && initial.Referenced.All(id=>id==null),"legacy zero");
            var hud=new RecordedPause(c,roster,keys);
            hud.Enter(); Press(hud.Page,"redeem:"+initial.Pool[0],"no_sand");
            hud.Mouse("返回");
            Need(hud.Page==null && !File.Exists(store.SavePath),"legacy projection wrote data");
            Log("legacy\tLv50 v6; 2 x 3 empty; zero history, sand, receipts and inventory; remap J");
            Need(store.SeedSamples(0)=="ok","seed test inventory");
            hud.Mouse("护石工坊 · 样品");
            var ui=hud.Page;
            var a=store.Read();
            string Id(int i)=>a.Inventory[i].InstanceId;
            void Pick(int i)=>Press(ui,"pick:"+Id(i));
            foreach (var fake in new[]{"job","room","step","resume","wait","cast","inspect"}) Press(ui,fake,"hidden");
            Pick(0); Press(ui,"slot:0:0"); Press(ui,"slot:0:1","duplicate"); Press(ui,"grind","equipped");
            Pick(1); Press(ui,"slot:0:1","same_skill"); Press(ui,"slot:1:0"); Press(ui,"grind","referenced");
            Pick(2); Press(ui,"slot:0:1"); Press(ui,"slot:1:1");
            Pick(3); Press(ui,"grind","incompatible"); Press(ui,"slot:0:2"); Press(ui,"slot:1:2");
            Press(ui,"remove"); Press(ui,"slot:0:2"); Pick(3); Press(ui,"slot:0:2");
            Press(ui,"switch:1"); Press(ui,"switch:0");
            Need(store.Read().Referenced.SequenceEqual(new[]{Id(0),Id(2),Id(3),Id(1),Id(2),Id(3)}),"shared inventory");
            Pick(4); hud.Capture(c.Summoner?"summon":"sword");
            hud.Mouse("换砂预览"); Need(ui.Panel.Pending.InstanceId==Id(4),"wrong instance");
            if (!c.Summoner) hud.Capture("sale");
            hud.Edge(InputKey.Escape); Need(hud.Page!=null && ui.Panel.Pending==null && store.Read().Sand==0,"cancel first");
            Press(ui,"grind"); var quote=ui.Panel.Pending;
            using (var locked=File.Open(store.LockPath,FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
                Press(ui,"confirm","write_failed");
            Need(ui.Panel.Pending==quote && store.Read().Inventory.Length==5 && store.Read().Sand==0,"original quote");
            hud.Mouse("确认换砂");
            var tx=new StoneExchange(store,true);
            Need(tx.Confirm(quote)=="replay" && store.Read().Sand==1,"double salvage");
            Press(ui,"confirm","hidden");
            Need(tx.PreviewRedeem(c.Summoner?"mock_A":"mock_C").Code=="incompatible","wrong pool");
            Press(ui,"redeem:"+a.Pool[1]); quote=ui.Panel.Pending;
            Need(store.TrySwitch(1)=="ok","second writer");
            Press(ui,"confirm","stale");
            Need(store.Read().Sand==1 && store.Read().Inventory.Length==4,"stale quote charged");
            Press(ui,"switch:0"); Press(ui,"redeem:"+a.Pool[1]); quote=ui.Panel.Pending;
            hud.Edge(InputKey.RightArrow); hud.Edge(InputKey.J);
            Need(tx.Confirm(quote)=="replay" && store.Read().Sand==0 && store.Read().Inventory.Length==5,"double redeem");
            hud.Edge(InputKey.Escape); Need(hud.Page==null,"close");
            Log("town\tfull/shared, duplicate, same_skill, equipped, referenced, incompatible, cancel, write_failed, stale, replay x2");
        }

        static void Room(Campaign game)
        {
            var w=game.Stones;
            var store=w.Store;
            var a=store.Read();
            var tx=new StoneExchange(store,true);
            var quote=tx.PreviewSalvage(a.Inventory.Last().InstanceId);
            Need(quote.Ready && game.EnterEcho(0),"echo entry "+game.Message);
            var frozen=store.Read();
            Need(frozen.Locked && tx.Confirm(quote)=="locked" && w.Room!=null,"admission");
            using var other=new StoneStore(a.Player,a.Character,a.Job,true,Path.GetDirectoryName(store.SavePath));
            for (int i=0;i<2;i++) for (int j=0;j<3;j++)
                Need(other.TrySet(i,j,a.Presets[i][j],null)=="locked", "both rows locked");
            Need(other.TrySwitch(1)=="locked" && other.SetRoom(true)=="locked", "other handle");
            var hud=new RecordedPause(game,roster,keys);
            game.Tick(game.Summoner ? new CombatCommand(basicAttack:true) : new CombatCommand(@break:true));
            hud.Mouse("切换护石 · 样品");
            var page=hud.Page;
            Press(page,"slot:0:0","hidden"); Press(page,"grind","hidden"); Press(page,"redeem:"+a.Pool[0],"hidden");
            Press(page,"switch:1","busy");
            hud.Mouse("返回");
            int free=1;
            while (free<121 && (game.Battle.Action!=CombatAction.None || game.Battle.Summon?.Hand>0 || game.Battle.Summon?.Cast>0))
            { game.Tick(default); ++free; }
            var battle=game.Battle;
            var before=(battle.Mp,battle.Hp,battle.BreakCooldownMs,battle.BasicCooldownMs,battle.Summon?.RunId,battle.Summon?.Bond);
            Need(game.Summoner || before.BreakCooldownMs>0,"no live skill cooldown");
            hud.Enter(); hud.Mouse("乙 · 切换");
            Need(w.Room.Active(0)==1 && w.Room.Remaining(0)==3600 && store.Read().Active==0,"switch");
            Need(before==(battle.Mp,battle.Hp,battle.BreakCooldownMs,battle.BasicCooldownMs,battle.Summon?.RunId,battle.Summon?.Bond),"resource reset");
            if (!game.Summoner) hud.Capture("switch");
            Press(hud.Page,"switch:0","cooling"); hud.Mouse("返回"); hud.Mouse("切换护石 · 样品");
            Need(w.Room.Remaining(0)==3600,"menu reset timer"); hud.Mouse("返回");
            for (int i=0;i<3599 && game.Running;i++)
            {
                int side=(i/185)%2==0?1:-1;
                game.Tick(new CombatCommand(horizontal:side,depth:side));
            }
            Need(game.Running && w.Room.Remaining(0)==1,$"3599: {game.Running}, left {w.Room.Remaining(0)}, hp {battle.Hp}");
            hud.Mouse("切换护石 · 样品"); Press(hud.Page,"switch:0","cooling"); hud.Mouse("返回");
            game.Tick(default);
            hud.Mouse("切换护石 · 样品"); Press(hud.Page,"switch:0"); hud.Mouse("返回");
            Need(w.Room.Remaining(0)==3600 && w.Room.Active(0)==0,"boundary");
            Need(store.Read().Revision==frozen.Revision,"room wrote inventory");
            Log($"echo\tbusy until tick {free}; 6 locked; MP, HP, CD and summons intact; pause 3600, 3599 denied, 3600 accepted");
            var old=w.Room;
            int ticks=0;
            while(game.Running && ++ticks<16000) game.Tick(default);
            Need(game.Defeated && w.Open(roster.Selected)==null,"defeat");
            game.Retry();
            Need(game.Running && w.Room!=old && w.Room.Remaining(0)==0 && w.Room.Active(0)==0 &&
                other.Read().Locked && store.Read().Revision==frozen.Revision,"retry lease");
            Press(w.Open(roster.Selected),"switch:1"); game.Leave();
            Need(w.Room==null && !other.Read().Locked && store.Read().Active==0 && tx.Confirm(quote)=="stale", "exit");
            Need(game.StartSoloTrial(),"summit entry");
            Need(w.Room!=null && store.Read().Locked && game.InTrial,"summit lock");
            Press(w.Open(roster.Selected),"switch:1"); game.Tick(default);
            Need(w.Room.Remaining(0)==3599,"trial tick"); game.Leave();
            Need(!other.Read().Locked && w.Room==null && !game.InRoom && store.Read().Active==0,"summit leave");
            Need(other.TrySwitch(1)=="ok" && other.TrySwitch(0)=="ok","town editable");
            Log("retry\tdefeat, lease retained across retry, stale quote after exit, trial tick and exit, editable in town");
        }

        static void Main(string[] args)
        {
            bool reload=args[0]=="reload";
            var root=Path.GetFullPath("../Synthetic");
            bool rejected=false;
            try { WorkshopSession.OpenSandbox(Path.GetDirectoryName(root),out _); }
            catch (InvalidOperationException) { rejected=true; }
            Need(rejected && !BattleLock.Authorized,"sandbox or formal gate");
            cfg=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true});
            data=WorkshopSession.OpenSandbox(root,out _);
            roster=new CharacterRoster(data);
            Need(CampaignDataFolder.UpgradeAdventures(data,cfg,15)==null && roster.Count==2,"V15 reader");
            keys=new InputRouter(new InputSettingsStore(Path.GetFullPath("keys.json")));
            if (!reload) Need(keys.Assign(InputActionId.Interact,InputKey.J).Changed,"rebind");
            string[] ids=roster.Slots.Select(x=>x.Id).ToArray();
            if (reload) Array.Reverse(ids);
            foreach (var id in ids)
            {
                var game=Open(id);
                using var session=game.Stones;
                if (!reload) { Town(game); Room(game); }
                var s=session.Store.Read();
                Need(s.Character==id && s.Job==job && !s.Locked && s.Active==0 && s.Referenced.All(x=>x!=null) &&
                    s.Referenced.Distinct().Count()==4 && s.Inventory.Length==5 && s.Receipts.Count==2 && s.Sand==0 && s.Progress==0,"reopen");
                if (reload)
                {
                    var hud=new RecordedPause(game,roster,keys);
                    hud.Enter(); hud.Mouse("返回");
                    Need(game.EnterEcho(0),"scene unload");
                    session.Dispose();
                    using var again=new StoneStore(s.Player,id,s.Job,true,Path.GetDirectoryName(session.Store.SavePath));
                    Need(game.Stones==null && !again.Read().Locked,"scene cleanup");
                    Log("cold\treverse roster, two receipts, 6 slots / 4 ids, 0 sand or progress, scene unload released");
                }
            }
            if (!reload) File.WriteAllText("trace.tsv","job\tcase\tobserved\n");
            File.AppendAllText("trace.tsv",string.Join("\n",Logs)+"\n");
            Console.WriteLine($"PASS {args[0]}: {count} assertions");
        }
    }
}
