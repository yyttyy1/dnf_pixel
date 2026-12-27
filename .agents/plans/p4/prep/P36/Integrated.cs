// Additional methods for the P30 Probe. Only the display is synthetic; stores and file locks are real.
static partial class Probe
{
    sealed class Display : ISettingsScreen
    {
        public ScreenMode Current { get; private set; } = new ScreenMode(960, 540);
        public ScreenMode Safe => new ScreenMode(1280, 720);
        public bool Fits(ScreenMode mode) => mode.W >= 640 && mode.H >= 360 && mode.W <= 1920 && mode.H <= 1080;
        public void Apply(ScreenMode mode) => Current = mode;
    }

    static void Integrated()
    {
        var fresh = new Example("首启即退");
        string newRoot = fresh.Open();
        var started = fresh.Create(newRoot);
        var initial = new InputRouter(new InputSettingsStore(Combine(newRoot, "input.json")));
        Check(fresh.Open() == newRoot && File.Exists(initial.FilePath), "quit before first activity");
        var s = new Example("迁入与本机设置联测");
        var first = s.Create(s.legacy);
        Check(first.Service.SaveNow(out _), "save original");
        var roster = new CharacterRoster(s.legacy);
        roster.CreateCampaign("雪晴", CharacterClassCatalog.Summoner, config);
        string mage = roster.Selected;
        string inactive = roster.SavePath(CharacterRoster.Original);
        string selected = roster.SavePath(mage);
        File.WriteAllText(selected + ".pending", "未结算旁档原样搬运");
        // An otherwise readable, selected mage must not hide a missing sword slot.
        File.Move(inactive, inactive + ".held");
        if (File.Exists(inactive + ".bak")) File.Move(inactive + ".bak", inactive + ".held2");
        string missing = Tree(s.legacy);
        Blocked(() => s.Open(), "缺少存档和备份");
        Check(Tree(s.legacy) == missing && !Directory.Exists(s.live) && !s.Backups.Any(), "missing inactive slot was published");
        // A single readable backup is recoverable, so it must survive a retry.
        File.Move(inactive + ".held", inactive + ".bak");
        var prefs = Preferences.Default(new ScreenMode(1366, 768));
        prefs.Sound.Master = 29;
        Check(new PreferenceStore(s.legacy).Save(prefs, out _), "seed settings");
        var bound = InputProfile.CreateDefault();
        Check(bound.Assign(InputActionId.BasicAttack, InputKey.C, BindingConflictResolution.Swap).Changed, "seed key");
        Check(new InputSettingsStore(Combine(s.legacy, "input.json")).Save(bound), "seed keyboard");
        string original = Tree(s.legacy);
        Deny(s.install, FileSystemRights.Write | FileSystemRights.Delete | FileSystemRights.DeleteSubdirectoriesAndFiles, () =>
        {
            string live = s.Open();
            Check(Tree(live) == original && Tree(s.Backups.Single()) == original, "migration replay");
            var active = new CharacterRoster(live);
            Check(active.Selected == mage && active.Preview(CharacterRoster.Original, config) != null, "inactive backup lost");
            string main = active.SavePath(mage);
            string role = File.ReadAllText(main);
            string keysFile = Combine(live, "input.json"), audioFile = Combine(live, "preferences.json");
            var display = new Display();
            var settings = new SettingsSession(new PreferenceStore(live), display);
            var keys = new InputRouter(new InputSettingsStore(keysFile));
            Check(keys.Profile.GetKey(InputActionId.BasicAttack) == InputKey.C && settings.Saved.Equals(prefs) &&
                display.Current.Same(prefs.Screen), "startup preferences");
            string saved = File.ReadAllText(audioFile), input = File.ReadAllText(keysFile);
            settings.Begin();
            settings.Draft.Sound.Master = 91;
            settings.Draft.Screen = new ScreenMode(1600, 900, true);
            Check(!settings.Save(2) && settings.Testing, "save bypassed display confirmation");
            settings.Check(2.1, true);
            settings.Keep();
            using (File.Open(audioFile, FileMode.Open, FileAccess.Read, FileShare.None))
                Check(!settings.Save(3), "locked display saved");
            Check(settings.Draft.Equals(prefs) && display.Current.Same(prefs.Screen) && File.ReadAllText(audioFile) == saved,
                "write lock did not roll back");
            using (File.Open(keysFile, FileMode.Open, FileAccess.Read, FileShare.None))
                Check(keys.Assign(InputActionId.BasicAttack, InputKey.F1).Changed && keys.Unsaved, "locked input saved");
            Check(File.ReadAllText(keysFile) == input && keys.RetrySave(), "retry after release");
            settings.Cancel();
            settings.Begin();
            settings.Draft.Sound.Muted = true;
            Check(settings.Save(5) && File.ReadAllText(audioFile + ".bak") == saved &&
                File.ReadAllText(keysFile + ".bak") == input, "previous preferences not retained");
            string again = s.Open();
            var reopened = new SettingsSession(new PreferenceStore(again), new Display());
            Check(reopened.Mix.Muted && reopened.Mix.Master == 29 && reopened.Saved.Screen.Same(prefs.Screen) &&
                new InputRouter(new InputSettingsStore(Combine(again, "input.json"))).Profile.GetKey(InputActionId.BasicAttack)
                == InputKey.F1, "reboot ignored saved changes");
            Check(File.ReadAllText(main) == role && File.ReadAllText(main + ".pending") == "未结算旁档原样搬运" &&
                !Directory.GetFiles(live, "*.tmp.*").Any(), "settings changed role or left temp files");
            Check(Tree(s.legacy) == original && Tree(s.Backups.Single()) == original, "legacy refreshed or backup changed");
        });
        Console.WriteLine("PASS P36 inactive slot, backup-only retry, ACL, settings locks, rollback, retry and reboot");
    }
}
