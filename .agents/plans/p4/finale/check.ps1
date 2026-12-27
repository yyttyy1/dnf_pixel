#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = Resolve-Path "$PSScriptRoot/../../../.."
$frozen = Join-Path $root '.agents/tmp/m4-sound-win64/Project/Assets'
$run = Join-Path $root '.agents/tmp/p4-finale'
$null = New-Item -ItemType Directory -Force -Path $run
$editor = 'D:/Unity/2022.3.62f3/Editor/Data'
$src = Get-Content "$frozen/Scripts/Adventure/M4Game.cs" -Encoding utf8 -Raw
$src = $src.Replace('target.localPosition = CombatSliceView.Position(gate.TargetX, gate.TargetY);', 'target.localPosition = CombatSliceView.Position(gate.TargetX, gate.TargetY); DrawFinaleStage();').Replace('sounds?.Dispose();','DisposeFinale(); sounds?.Dispose();')
Set-Content -LiteralPath "$run/M4Game.cs" -Value $src -Encoding utf8
$hud = Get-Content "$frozen/Scripts/Adventure/CampaignHud.cs" -Encoding utf8 -Raw
$hud = $hud.Replace('TrialFightHud(); return;', 'TrialFightHud(); DrawFinaleHud(); return;').Replace('Panel(302,165,676,310);', 'if (game.InTrial && game.Cleared) DrawFinaleHud(); Panel(302,165,676,310);')
Set-Content -LiteralPath "$run/CampaignHud.cs" -Value $hud -Encoding utf8
$mobility = Get-ChildItem "$PSScriptRoot/../mobility/Replace" -Filter '*.cs' -Recurse
$skip = @('M4Game.cs', 'CampaignHud.cs','SoloTrial.cs','TrialPlayer.cs') + $mobility.Name
$rsp = @(
    '-nologo','-nostdlib','-langversion:9','-target:library','-nowarn:0649',"-out:`"$run/Campaign.dll`""
    "-r:`"$editor/NetStandard/ref/2.1.0/netstandard.dll`""
    Get-ChildItem "$editor/Managed/UnityEngine/UnityEngine*.dll" | ForEach-Object { '-r:"' + $_.FullName + '"' }
    Get-ChildItem "$frozen/Scripts" -Filter '*.cs' -Recurse | Where-Object Name -NotIn $skip | ForEach-Object { '"' + $_.FullName + '"' }
    $mobility | ForEach-Object { '"' + $_.FullName + '"' }
    Get-ChildItem "$PSScriptRoot/Runtime/*.cs", "$PSScriptRoot/Replace/SoloTrial/*.cs", "$PSScriptRoot/../hero/Runtime/*.cs" | ForEach-Object { '"' + $_.FullName + '"' }
    "`"$run/CampaignHud.cs`"", "`"$run/M4Game.cs`""
)
Set-Content -LiteralPath "$run/finale.rsp" -Value $rsp -Encoding utf8
& "$editor/NetCoreRuntime/dotnet.exe" "$editor/DotNetSdkRoslyn/csc.dll" "@$run/finale.rsp"
if ($LASTEXITCODE) { throw 'Campaign compilation failed.' }
Write-Output 'PASS Unity Roslyn C# campaign with finale and battle hero'
$trial = Join-Path $root '.agents/plans/m4/solo-trial'
# Reuse the existing fixed-input controller, exposing only its script in this local test assembly.
$script = (Get-Content "$trial/TrialChecks.cs" -Raw -Encoding utf8).Replace('static CombatCommand Script(', 'public static CombatCommand Script(')
Set-Content -LiteralPath "$run/TrialChecks.cs" -Value $script -Encoding utf8
$files = @(
    foreach($folder in 'Input','Combat','Progression','World') {
        Get-ChildItem "$frozen/Scripts/$folder/*.cs" -Exclude 'KeyBindingOverlay.cs','UnityKeyboardAdapter.cs','InputRouter.cs','MenuKeys.cs'
    }
    Get-Item "$PSScriptRoot/Runtime/FinalePhase.cs", "$run/TrialChecks.cs", "$PSScriptRoot/Probe.cs"
    Get-ChildItem "$PSScriptRoot/Replace/SoloTrial/*.cs"
)
Add-Type -Path $files.FullName -CompilerOptions '/nowarn:0649'
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$json = Get-Content -LiteralPath "$frozen/Data/CombatConfig.json" -Raw -Encoding UTF8
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$rules = [M4.SoloTrial.TrialRules](Import-Csv -LiteralPath "$trial/Trial.csv")
$cues = [M4.SoloTrial.Cue[]](Import-Csv -LiteralPath "$trial/Cue.csv")
[FinaleProbe]::Run($config,$rules,$cues)
