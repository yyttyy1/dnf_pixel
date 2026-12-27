using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.Input
{
    public static class UnityKeyboardAdapter
    {
        public static bool IsHeld(InputKey key) => false;
        public static bool IsDown(InputKey key) => false;
    }
    internal static class MenuKeys
    {
        internal static InputActionId Key;
        internal static InputActionId Read(InputRouter keys) => Key;
    }
}

namespace DnfPixel.Adventure
{
    // No Unity process: run the real Homecoming menu controller, replacing only the surrounding scene.
    public sealed partial class M4Game
    {
        enum AtlasPage { Closed, Roster, Residents }
        AtlasPage atlas;
        int storyIndex, rosterPage, wins, echo;
        bool rosterArchive, settingsOpen;
        string RosterId => CharacterRoster.Original;
        Campaign game;
        CampaignControls controls;
        InputRouter keys;
        CombatConfig config;
        void RosterPick(string id) => Require(id == RosterId, "roster cursor");
        void SetAtlas(AtlasPage page) => atlas = page;
        void Fence() => controls.Flush();
        void SyncPanel() { }
        void DrawStage() { }
        bool PreferencesFrame() => false;
        void ToggleSfx() { }
        void Shortcut(int id) { }
        partial void OpenEchoHunt() { Require(game.Walking && visitPage == VisitPage.Closed, "echo handoff"); echo++; }
        StoryBook ReadStory() => new StoryBook(game.P.claimedRewards,game.P.world.worldFlags,game.P.world.landmarkChoice,
            game.TownVisualState.LamplighterRescued,game.Ended);
        static void Require(bool value, string error) { if (!value) throw new Exception(error); }
        void Load(string path)
        {
            game = new Campaign(config,path);
            game.ShowSummit = OpenSummit;
            game.ShowHomecoming = OpenHomecoming;
            game.AudioCue = (id,ms) => { if (id == "TrialVictory") wins++; };
            keys = new InputRouter(new InputSettingsStore(path+".keys"));
            controls = new CampaignControls(game,keys);
            visitPage = VisitPage.Closed;
            atlas = AtlasPage.Closed;
        }
        void Seed(int missing = -1)
        {
            Require(game.Service.TryCommitAtomic(p => {
                p.world.worldFlags.AddRange(new[]{"choice:C2-A","choice:C3-B","choice:C4-A"});
                foreach (var r in CampaignTables.Ledger.Where(row=>row.Required == 1))
                {
                    if (missing != 0 || r.RewardId != "c4_q05_close") game.Service.AddExperience(p,r.XP);
                    if (!(missing == 2 && r.RewardId == "c4_c04_boss" || missing == 3 && r.RewardId == "c4_q05_close"))
                        p.claimedRewards.Add(r.RewardId);
                    if (r.Kind == "encounter" && !(missing == 1 && r.Trigger == "clear:C4-04")) p.world.worldFlags.Add(r.Trigger);
                }
                return null;
            },out string why),why);
            game.Refresh();
        }
        void PickVisit(string contains)
        {
            int pos = visitChoices.FindIndex(c => c.text.Contains(contains));
            Require(pos >= 0, "missing choice " + contains);
            MenuKeys.Key = InputActionId.MoveDown;
            for (int i = 0; i < visitChoices.Count && visitIndex != pos; ++i) Require(TickHomecoming(),"lost visit");
            MenuKeys.Key = InputActionId.Interact;
            Require(TickHomecoming(),"missing input");
        }
        void Play()
        {
            Require(game.InTrial && game.Running, "start trial");
            var scripted = new TrialInputs("plain");
            int seen = 0;
            for (int i=0;i<5000 && game.Running;i++)
            {
                seen |= 1 << game.Trial.Step;
                var c = scripted.Next(game.Trial);
                game.Tick(new CombatCommand(c.Horizontal,c.Depth,c.BasicAttack,c.Chase,c.Break,c.Guard,c.Jump,
                    "swordsman_parry","swordsman_skyfall","swordsman_whirlwind"));
            }
            Require(game.Cleared && seen == 63 && game.Trial.ExtraSkills == TrialDecision.PendingReview,"six steps / basic slots only");
        }
        void Tail(string title)
        {
            var book = ReadStory();
            Require(game.Ended && visitPage == VisitPage.SouthGate && storyIndex == book.Pages.Count - 1 &&
                book.Pages[storyIndex].title == "尾声 · " + title && game.Rumors.EndingTitle == title,"tail " + title);
        }
        public static void CheckRules(string folder)
        {
            var hud = new M4Game();
            hud.config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(Path.Combine(folder,"Assets/Data/Campaign.json")),
                new JsonSerializerOptions { IncludeFields = true });
            hud.Run(folder);
        }

        void Run(string folder)
        {
            for (int i=0;i<4;i++)
            {
                Load(Path.Combine(folder,"missing"+i+".json"));
                Seed(i);
                OpenSummit();
                Require(!visitPass.Ready && visitPass.Rows.Count(r=>!r.done)==1 && !visitPass.Rows[i].done &&
                    visitPass.Rows[i].direction.Length > 8 && !game.StartSoloTrial(),"independent gate "+i);
            }
            Console.WriteLine("PASS 4 independent unavailable conditions + directions, denied by TrialGate");
            var names = new CharacterRoster(folder);
            string path = names.SavePath(names.Selected);
            Load(path);
            Seed();
            Require(game.OpenSite("gate"),"south gate");
            game.PickSiteRow(0);
            Require(visitPage == VisitPage.Summit && visitPass.Ready && !game.InRoom,"summit offer");
            PickVisit("回响");
            Require(echo==1,"echo hook");
            OpenSummit();
            PickVisit("挑战");
            var original = ProfileCodec.Encode(game.P);
            var disk = File.ReadAllText(path);
            for (int i=0;i<500 && game.Running;i++) game.Tick(default);
            Require(game.Defeated && !game.Ended && game.Trial.PendingEndingId == null,"failure gave victory");
            game.Retry();
            Play();
            var token = game.Trial.PendingEndingId;
            game.Leave();
            Require(token != null && !game.Ended && game.Cleared && wins == 0 && visitPage == VisitPage.Closed,"leave bypassed confirmation");
            using (new FileStream(path+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
            {
                for (int i=0;i<2;i++) game.Confirm();
                Require(game.Pending && game.InTrial && game.Cleared && !game.Ended && game.Trial.PendingEndingId == token &&
                    ProfileCodec.Encode(game.P)==original && File.ReadAllText(path)==disk && wins==0 && visitPage==VisitPage.Closed,"lock");
            }
            game.Confirm();
            Require(!game.Pending && game.Walking && wins==1 && !game.Trial.TryRecordEnding(token,out _),"committed once");
            var after = game.P.Clone();
            Require(after.world.worldFlags.Remove(TrialGate.CompletionFlag) && ProfileCodec.Encode(after)==original,"unexpected reward");
            Tail("留门");
            Console.WriteLine("PASS 6 phases, failed attempt + retry, confirmation only, 2 writer conflicts, same request, only ending flag committed");
            PickVisit("再战");
            PickVisit("再战");
            disk = File.ReadAllText(path);
            string backup = File.ReadAllText(path+".bak");
            Play();
            Require(game.Trial.PendingEndingId == null,"rematch minted request");
            using (new FileStream(path+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)) game.Confirm();
            Require(wins==2 && File.ReadAllText(path)==disk && File.ReadAllText(path+".bak")==backup,"rematch saved");
            Tail("留门");
            PickVisit("补遗");
            PickVisit("点灯人");
            Require(game.TrackedChapter == 1 && game.Walking && visitPage==VisitPage.Closed,"tracking");
            Require(game.Service.TryCommitAtomic(p=>{p.claimedRewards.Add("c1_h01_lamplighter");return null;},out string why),why);
            Load(path);
            OpenHomecoming(false);
            Tail("灯下交班");
            foreach (int chapter in new[]{2,3,4})
            {
                PickVisit("补遗");
                var rumor = game.Rumors.Chapter(chapter);
                PickVisit(rumor.Name);
                Require(game.TrackedChapter==chapter && game.OpenSite(rumor.Site),"landmark "+chapter);
                game.PickSiteRow(1);
                string answer = chapter == 2 ? "补上第七格" : chapter == 3 ? "牵回苇七" : "点右下的星";
                game.PickSiteRow(Enumerable.Range(0,game.SiteCount).Single(i=>game.SiteRow(i).title==answer));
                Require(game.Rumors.Chapter(chapter).Done,"postgame rumor "+chapter);
                Load(path);
                OpenHomecoming(false);
                Tail(chapter == 4 ? "满座" : "灯下交班");
            }
            string saved = ProfileCodec.Encode(game.P);
            PickVisit("换角色");
            Require(atlas==AtlasPage.Roster && visitPage==VisitPage.Closed,"roster handoff");
            names.Create("新剑士",file => { var fresh = new Campaign(config,file); Require(!fresh.Ended,"inherited"); });
            Load(names.SavePath(names.Selected));
            OpenHomecoming(false);
            Require(!game.Ended && game.Rumors.Count==0 && visitPage==VisitPage.Closed,"new seat inherited ending");
            names.Select(CharacterRoster.Original);
            Load(names.SavePath(names.Selected));
            OpenHomecoming(false);
            Tail("满座");
            Require(ProfileCodec.Encode(game.P)==saved,"wrong seat");
            Console.WriteLine("PASS rematch no save under writer lock, 3 endings across reloads, J09 4 directions + 3 landmark resolutions, roster isolation");
        }
    }
}
