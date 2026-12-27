using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;

// Read a fresh copy of the migrated synthetic tree created by the P36 lock/retry scenario.
static class Migrated
{
    static void Main()
    {
        string data = Path.GetFullPath("迁档/只读 安装/暮铃之旅_Data"), user = Path.GetFullPath("迁档/用户 甲/暮铃镇");
        Directory.CreateDirectory(data);
        string live = CampaignDataFolder.Open(data, user, false, out string notice);
        var roster = new CharacterRoster(live);
        var cfg = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions{ IncludeFields=true });
        Campaign Load() => new Campaign(cfg,roster.SavePath(roster.Selected),roster.Get(roster.Selected).ClassId);
        var game = Load();
        var keys = new InputRouter(new InputSettingsStore(Path.Combine(live,"input.json")));
        var prefs = new PreferenceStore(live).Load(default,out _);
        if (!game.Summoner || !notice.Contains("未合并") || !prefs.Sound.Muted || prefs.Sound.Master != 29 ||
            keys.Profile.GetKey(InputActionId.BasicAttack) != InputKey.F1 || !prefs.Screen.Same(new ScreenMode(1366,768)))
            throw new Exception("migrated seat or settings drift");
        var row = game.ReadJournal().Tasks.Single(t => t.Id == "medal:watcher_guard");
        if (!game.TrackJournal(row.Id) || game.JournalLead.Id != row.Id || !game.HasJournalPin)
            throw new Exception("migrated task not trackable");
        var second = Load();
        if (second.HasJournalPin || second.JournalLead.Id != "C1-01") throw new Exception("pin persisted");
        Console.WriteLine("PASS migrated summoner: preferences 1366x768 muted 29, F1, temporary pin and reload");
    }
}
