using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using DnfPixel.Input;
using DnfPixel.Expedition;
using DnfPixel.MirrorHall;
using DnfPixel.Combat;
using DnfPixel.SideAdventures;
using DnfPixel.Progression;
using Stage;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class ViewGame
    {
        const string Town="Assets/Resources/TownV02/";
        static readonly JsonSerializerOptions json = new JsonSerializerOptions { IncludeFields=true };
        static readonly CombatConfig config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),json);
        static readonly List<string> evidence=new(){"case\tresult\tcheck"};
        readonly string tag,path,job;
        readonly CampaignMixer mixer=new();
        readonly List<string> emitted=new(), cues=new();
        AudioPrefs prefs=AudioPrefs.Default;
        int tick;
        static byte[] Floor(string stem)=>File.ReadAllBytes(Town+stem+".bytes");
        ViewGame(string seat,string job,bool eligible)
        {
            tag=seat; this.job=job;
            string root=Path.GetFullPath(Path.Combine("saves",Guid.NewGuid().ToString("N"),seat));
            Directory.CreateDirectory(root);
            path=Path.Combine(root,"save.json");
            if (eligible) ExpeditionFixture.Open(config,root,new ExpeditionOwner("local",RosterId),job);
            game=new Campaign(config,path,job);
            game.Sides=new SideStore(game.Service,RosterId,15);
            keys=new InputRouter(new InputSettingsStore(Path.Combine(root,"input.json")));
            controls=new CampaignControls(game,keys);
            world=controls.OpenWorld(Floor("broken"),Floor("repaired"));
            world.LoadQuay=()=>new QuayWalk(JsonSerializer.Deserialize<QuayMap>(Floor("Quay/bell_quay_objects"),json),Floor("Quay/bell_quay_walkmask"));
            world.LoadTown=spawn=>{var n=new TownWalkV02(Floor("broken"),Floor("repaired")); if (!spawn) n.LandWest(); return n;};
            var look=new WardrobeLook(0,0);
            var worn=new AppearanceSession().Read(RosterId,game.Service,look,look.SkinId,false);
            canvas.Appearance=()=>worn;
            canvas.ReadKeepsakes=CurrentKeepsakes;
            AttachFerries();
            controls.ToggleSound=()=>prefs.Muted=!prefs.Muted;
            game.AudioCue=(id,ms)=>{
                cues.Add(id);
                if (id=="StopMirror") MirrorSounds.Stop(mixer);
                else if (mixer.SfxGain>0 && mixer.Emit(id,ms)) emitted.Add(id);
            };
            Need(game.P.classId==job && world.SouthRingOpen==eligible,"gate and role");
        }
        void Need(bool ok,string test)
        {
            if (!ok) throw new Exception($"{tag} {tick}: {test}. {game.Message}. {string.Join("/",labels)}");
            evidence.Add(tag+"\tPASS\t"+test);
        }
        void Frame(InputActionId? press=null,params InputActionId[] held)
        {
            Keyboard.Down=press.HasValue ? keys.Profile.GetKey(press.Value) : InputKey.None;
            Keyboard.Held.Clear();
            foreach (var action in held) Keyboard.Held.Add(keys.Profile.GetKey(action));
            mixer.Update(++tick/120d,Score.Town,prefs,false,true,true);
            world.Frame(CombatFrameClock.TickMs,false);
        }
        void Tap(InputActionId action) { Frame(action,action); Frame(); }
        void Step(int n,params InputActionId[] held) { for (int i=0;i<n;i++) Frame(null,held); }
        void Draw(string text=null)
        {
            labels.Clear(); GUI.Draws.Clear(); world.DrawFerry();
            Need(GUI.Draws.Any(d=>d.name=="P4/mirror/MirrorHall") && GUI.Draws.Any(d=>d.name=="P4/mirror/MirrorLayers") &&
                GUI.Draws.Any(d=>d.name=="P4/mirror/Artisan") && (text==null || labels.Any(l=>l.Contains(text))),"scene: "+text);
        }
        MirrorVisit Visit => (MirrorVisit)world.Ferries.Visit;
        void Reach()
        {
            world.Nav.Move(0,602-world.Nav.Y,false,false);
            world.Nav.Move(846-world.Nav.X,0,false,false);
            Need(world.Near=="south_ring","real southern ring");
            Tap(Interact); Tap(Interact);
            Need(world.AtQuay && world.FerrySign && world.Quay.Map.sites.Length==6,"quay, five doors plus return");
        }
        void Board(int option,bool missing=false)
        {
            var q=world.Quay;
            q.Move(0,164-q.Y); q.Move(408-q.X,0);
            Need(world.Near==FerryBoard.Site && q.Nearby()==-1,"isolated sign");
            Tap(Interact);
            Need(world.FerryMenu,"open by input");
            while (world.FerryRow<world.Ferries.Count-1) Tap(MoveDown);
            labels.Clear(); DrawFerryMenu();
            Need(labels.Any(l=>l.Contains("双影馆")) && labels.Count(l=>l.Contains("练一段"))==3,"menu 1 + 3");
            for (int i=0;i<option;i++) Tap(MoveRight);
            Resources.Missing=missing?"P4/mirror/MirrorLayers":null;
            Frame(Interact,Interact); Step(8,Interact); Frame(); Resources.Missing=null;
            if (missing) { Need(world.AtQuay && !world.TravelOpen,"missing layer leaves quay playable"); return; }
            Need(world.FerryAway && world.MapId==FerryBoard.Mirror && !game.InRoom && world.Party==null,"solo only");
            Draw("开始");
            Need(GUI.Draws.Any(d=>d.name==job+":idle"),"selected equipment pose class");
        }
        void Drill(int part)
        {
            Frame(Interact);
            switch (part)
            {
                case 1: Step(25,MoveUp); Step(35); Step(240,MoveDown); break;
                case 2: Step(146,MoveRight); Frame(Interact); Step(93,MoveDown); break;
                case 3: Step(37,BasicAttack); break;
            }
            Draw("不结算");
            Need(Visit.Review.Ready && !game.Pending && !CurrentKeepsakes().MirrorBadge,"drill "+part+" complete, no claim");
        }
        void CheckExit(bool town)
        {
            var old=Visit.Review;
            var action=town?Interact:Pause;
            Frame(action,action); Step(6,action); Frame();
            Need(!old.Ready && !old.Visible && world.Ferries.Visit==null && !world.TravelOpen && !controls.Paused &&
                 mixer.Voices.All(v=>v==null || !v.Id.Contains("Mirror")),"released view, playback and voices");
            Need(town?world.MapId==FerryBoard.Town && world.Nav.X==782 && world.Nav.Y==602 :
                world.AtQuay && world.Quay.X==320 && world.Quay.Y==224,"return point");
        }
        void Full()
        {
            Frame(Interact);
            for(int round=0;round<2;round++)
            {
                Step(25,MoveUp); Step(35); Step(146,round==0 ? MoveRight:MoveLeft);
                Draw("拨镜"); Frame(Interact); Step(29,MoveDown); Step(64); Draw("反击");
                Step(72,round==0 ? MoveLeft:MoveRight,MoveUp); Frame(BasicAttack);
                Draw(); Need(GUI.Draws.Any(d=>d.name==job+(job=="swordsman" ? ":X":":action")),"real strike clip");
                Step(35); Frame(BasicAttack); if (round==0) Step(71);
            }
            Need(Visit.Review.Ready && Visit.Review.LastTick==889 && Visit.Review.Missing==0,"889 live ticks without gaps");
        }
        void Playback()
        {
            var old=Visit.Review;
            int prior=cues.Count;
            string before=Snapshot();
            Tap(BasicAttack); Draw("演武回看");
            Tap(MoveRight); Tap(MoveDown); Need(old.Panel.Tick==122,"step + fast forward");
            Tap(MoveUp); Tap(MoveLeft); Need(old.Panel.Tick==1,"rewind");
            Tap(Break); Need(old.Panel.Tick==60,"jump to lock event");
            Tap(Retry); Tap(Guard); Tap(Interact); Step(12);
            Need(old.Visible && old.Panel.Slow && old.Panel.Playing && old.Panel.Tick==63,"retry blocked in 1/4 playback");
            Tap(Pause); Need(!old.Visible && world.FerryAway,"close only review");
            Need(cues.Skip(prior).All(id=>id.StartsWith("UiMirror")) && cues.Skip(prior).Contains("UiMirrorOpen") &&
                cues.Skip(prior).Contains("UiMirrorClose") && Snapshot()==before,"no replay attacks, audio or settlement");
        }
        string Snapshot()=>ProfileCodec.Encode(game.P)+string.Join("|",Directory.GetFiles(Path.GetDirectoryName(path),"save.json*")
            .OrderBy(p=>p).Select(p=>File.GetLastWriteTimeUtc(p).Ticks+":"+File.ReadAllText(p)));
        void Badge(bool earned)
        {
            labels.Clear(); GUI.Draws.Clear(); DrawKeepsakeName();
            Need(labels.Contains("双影")==earned && GUI.Draws.Any(d=>d.name=="TownV02/side_keepsakes" && d.rect.x==724 && d.uv.x==56f/320)==earned,"badge text and UV: "+earned);
            rosterTarget="other"; labels.Clear(); DrawKeepsakeName();
            Need(!labels.Contains("双影"),"badge hidden on another seat"); rosterTarget=RosterId;
        }
    }
}
