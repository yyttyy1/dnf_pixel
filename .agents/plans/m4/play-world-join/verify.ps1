#requires -Version 7.4
param([Parameter(Mandatory)][ValidateSet('campaign','routes','parry','practice','rescue','journal','gear','craft','tabs')][string]$Suite)
$ErrorActionPreference = 'Stop'
$m4 = Split-Path $PSScriptRoot -Parent
$tmp = Get-Item -LiteralPath "$PSScriptRoot/../../../tmp"
$work = Get-Item -LiteralPath (Join-Path $tmp.FullName 'm4-play-world-join')
if ($tmp.LinkType -or $work.LinkType -or $work.Parent.FullName -ne $tmp.FullName) { throw 'Expected private build folder' }
$assets = Join-Path $work.FullName 'Project/Assets'
$probe = New-Item -ItemType Directory -Path (Join-Path $work.FullName ("probe-$Suite-" + [guid]::NewGuid().ToString('N')))
$env:TEMP = $env:TMP = $probe.FullName
Write-Host "Isolated $Suite test: $($probe.FullName)"
$paths = @(
    foreach ($module in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$assets/Scripts/$module" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs'
    }
    foreach ($script in 'Campaign','CampaignControls','CampaignTables','CampaignTown','TownWalkV02','TownMotion','WorldDriver') {
        Get-Item -LiteralPath "$assets/Scripts/Adventure/$script.cs"
    }
    Get-Item -LiteralPath "$m4/battle-join/BattlePilot.cs"
    if ($Suite -eq 'campaign') {
        Get-Item -LiteralPath "$m4/unity-join/Probe.cs"
        $trial = Get-Content -Raw -Encoding UTF8 -LiteralPath "$m4/solo-trial/TrialChecks.cs"
        $body = $trial.Substring($trial.IndexOf('        static CombatCommand X()'))
        $body = $body.Substring(0,$body.IndexOf('        static string Replay('))
        $template = Get-Content -Raw -Encoding UTF8 -LiteralPath "$m4/trial-gate/TrialInputs.cs.in"
        $source = Join-Path $probe.FullName 'TrialInputs.cs'
        Set-Content -LiteralPath $source -Value $template.Replace('// INPUTS',$body) -Encoding utf8
        Get-Item -LiteralPath $source
    } elseif ($Suite -in 'routes','rescue','journal','gear','craft','tabs') {
        $adapter = Get-Content -LiteralPath "$m4/unity-join/Probe.cs" -Encoding utf8 -Raw
        $source = Join-Path $probe.FullName 'Keyboard.cs'
        Set-Content -LiteralPath $source -Encoding utf8 -Value $adapter.Substring(0,$adapter.IndexOf('public static class CampaignProbe'))
        Get-Item -LiteralPath $source
        if ($Suite -in 'journal','gear','craft','tabs') {
            python -B "$PSScriptRoot/probe.py" $Suite $probe.FullName
            if ($LASTEXITCODE -ne 0) { throw 'HUD extraction failed' }
            Get-Item -LiteralPath "$probe/Hud.cs"
        }
        switch ($Suite) {
            'routes' { Get-Item -LiteralPath "$m4/play-routes/RouteProbe.cs" }
            'rescue' { Get-Item -LiteralPath "$m4/play-rescue/RescueProbe.cs" }
            'journal' { Get-Item -LiteralPath "$probe/Journal.cs" }
            'gear' { Get-Item -LiteralPath "$m4/play-gear/GearProbe.cs" }
            'craft' { Get-Item -LiteralPath "$m4/play-craft/CraftProbe.cs" }
            'tabs' { Get-Item -LiteralPath "$probe/Tabs.cs" }
        }
    } elseif ($Suite -eq 'parry') {
        Get-Item -LiteralPath "$m4/play-parry/ParryProbe.cs"
    } else {
        Get-Item -LiteralPath "$m4/play-practice/PracticeProbe.cs"
    }
)
$route = (Get-Content -LiteralPath "$m4/journey/report.json" -Raw -Encoding UTF8 | ConvertFrom-Json).runs[0]
if ($route.template -ne 'chase' -or $route.branches -ne 'AAA' -or $route.checkpoints.Count -ne 36) { throw 'Review reference route' }
Add-Type -Path $paths.FullName -CompilerOptions '/nowarn:0649'
$json = "$assets/Data/CombatConfig.json"
switch ($Suite) {
    'campaign' { [CampaignProbe]::Run($probe.FullName, $json, $route.operations, $route.checkpoints.level) }
    'routes'   { [RouteProbe]::Run($probe.FullName, $json) }
    'parry'    { [ParryProbe]::Run($probe.FullName, $json, $route.operations, $route.checkpoints.level) }
    'practice' { [PracticeProbe]::Run($probe.FullName, $json, $route.operations) }
    'rescue'   { [RescueProbe]::Run($probe.FullName, $json, $route.operations) }
    'journal'  { [JournalProbe]::Run($probe.FullName, $json, $route.operations) }
    'gear'     { [DnfPixel.Adventure.M4Game]::Run($probe.FullName, $json) }
    'craft'    { [DnfPixel.Adventure.M4Game]::Probe($probe.FullName, $json) }
    'tabs'     { [RescueProbe]::Run($probe.FullName, $json, $route.operations) }
}
