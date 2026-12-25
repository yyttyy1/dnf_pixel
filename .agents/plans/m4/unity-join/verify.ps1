#requires -Version 7.4
$ErrorActionPreference = 'Stop'
$m4 = Split-Path $PSScriptRoot -Parent
$work = Get-Item -LiteralPath "$PSScriptRoot/../../../tmp/m4-join-review"
if ($work.LinkType -or $work.Parent.Name -ne 'tmp') { throw 'Expected private build folder' }
$assets = Join-Path $work.FullName 'Project/Assets'
$paths = @(
    foreach ($module in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$assets/Scripts/$module" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs'
    }
    foreach ($script in 'Campaign','CampaignControls','CampaignTables') {
        Get-Item -LiteralPath "$assets/Scripts/Adventure/$script.cs"
    }
    Get-Item -LiteralPath "$PSScriptRoot/Probe.cs", "$m4/battle-join/BattlePilot.cs"
)
$probe = New-Item -ItemType Directory -Path (Join-Path $work.FullName ('probe-' + [guid]::NewGuid().ToString('N')))
$env:TEMP = $probe.FullName
$env:TMP = $probe.FullName
$trial = Get-Content -Raw -Encoding UTF8 -LiteralPath "$m4/solo-trial/TrialChecks.cs"
$body = $trial.Substring($trial.IndexOf('        static CombatCommand X()'))
$body = $body.Substring(0,$body.IndexOf('        static string Replay('))
$template = Get-Content -Raw -Encoding UTF8 -LiteralPath "$m4/trial-gate/TrialInputs.cs.in"
$source = Join-Path $probe.FullName 'TrialInputs.cs'
Set-Content -LiteralPath $source -Value $template.Replace('// INPUTS',$body) -Encoding utf8
Add-Type -Path ($paths.FullName + @($source))
$route = (Get-Content -LiteralPath "$m4/journey/report.json" -Raw -Encoding UTF8 | ConvertFrom-Json).runs[0]
if ($route.template -ne 'chase' -or $route.branches -ne 'AAA') { throw 'Review reference route' }
[CampaignProbe]::Run($probe.FullName, "$assets/Data/CombatConfig.json", $route.operations, $route.checkpoints.level)
