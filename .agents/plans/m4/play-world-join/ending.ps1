#requires -Version 7.4
# Reuse only the save created by the passing campaign probe. No profile in a Player is ever opened.
$ErrorActionPreference = 'Stop'
$work = Get-Item -LiteralPath "$PSScriptRoot/../../../tmp/m4-play-world-join"
$log = Get-Content -LiteralPath "$work/campaign.log" -Encoding utf8
if ($work.LinkType -or $log[-1] -notlike '*ending persisted*' -or $log[0] -notmatch '(probe-campaign-[0-9a-f]{32})$') { throw 'Run campaign first' }
$run = Get-Item -LiteralPath "$work/$($Matches[1])"
$save = Get-Item -LiteralPath "$run/save.json"
if ($run.LinkType -or $save.LinkType) { throw 'Expected a private test profile' }
$probe = New-Item -ItemType Directory -Path (Join-Path $work.FullName ('probe-journal-' + [guid]::NewGuid().ToString('N')))
$env:TEMP = $env:TMP = $probe.FullName
$assets = "$work/Project/Assets"
$m4 = Split-Path $PSScriptRoot -Parent
python -B "$PSScriptRoot/probe.py" journal $probe.FullName
if ($LASTEXITCODE -ne 0) { throw 'HUD extraction failed' }
$adapter = Get-Content -LiteralPath "$m4/unity-join/Probe.cs" -Encoding utf8 -Raw
$source = $adapter.Substring(0,$adapter.IndexOf('public static class CampaignProbe')) + @'
public static class EndingProbe {
    public static void Run(string file, string input, string json) {
        var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(json), new JsonSerializerOptions { IncludeFields = true });
        var stamp = File.GetLastWriteTimeUtc(file);
        string raw = File.ReadAllText(file);
        var g = new Campaign(config, file);
        var ui = new M4Game(g, new InputRouter(new InputSettingsStore(input)), config);
        if (!g.Ended || !ui.Draw().Contains("旅程已完成")) throw new Exception("Ending missing");
        ui.Draw("冒险手记");
        string journal = ui.Draw("第四章");
        if (!journal.Contains("已通关 · 可再战") || stamp != File.GetLastWriteTimeUtc(file) || raw != File.ReadAllText(file))
            throw new Exception("Check journal: " + journal);
        Console.WriteLine("PASS ending reload: 旅程已完成 / 已通关 · 可再战, unchanged profile");
    }
}
'@
Set-Content -LiteralPath "$probe/Ending.cs" -Encoding utf8 -Value $source
$paths = @(
    foreach ($module in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$assets/Scripts/$module" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs'
    }
    foreach ($name in 'Campaign','CampaignControls','CampaignTables','CampaignTown','TownWalkV02','TownMotion','WorldDriver') { Get-Item -LiteralPath "$assets/Scripts/Adventure/$name.cs" }
    Get-Item -LiteralPath "$probe/Ending.cs", "$probe/Hud.cs"
)
Add-Type -Path $paths.FullName -CompilerOptions '/nowarn:0649'
[EndingProbe]::Run($save.FullName, "$probe/input.json", "$assets/Data/CombatConfig.json")
