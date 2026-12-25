#requires -Version 7.4
param([Parameter(Mandatory)][string]$Run)
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath "$PSScriptRoot/../../../tmp/m4-sound-integration").Path
$work=Get-Item -LiteralPath $Run
if ($work.Parent.FullName -ne $root -or $work.LinkType -or $work.Name -notlike 'run-*') {throw 'Use a fresh sound probe'}
$m4=Split-Path $PSScriptRoot -Parent
$assets=Join-Path $work.FullName 'Project/Assets'
$route=(Get-Content -Raw -Encoding UTF8 "$m4/journey/report.json" | ConvertFrom-Json).runs[0]
if ($route.template -ne 'chase' -or $route.branches -ne 'AAA' -or $route.checkpoints.Count -ne 36) {throw 'Unexpected route'}
$trial=Get-Content -Raw -Encoding UTF8 "$m4/solo-trial/TrialChecks.cs"
$body=$trial.Substring($trial.IndexOf('        static CombatCommand X()'))
$body=$body.Substring(0,$body.IndexOf('        static string Replay('))
$template=Get-Content -Raw -Encoding UTF8 "$m4/trial-gate/TrialInputs.cs.in"
Set-Content -LiteralPath "$Run/TrialInputs.cs" -Encoding UTF8 -Value $template.Replace('// INPUTS',$body)
$campaign=Get-Content -Raw -Encoding UTF8 "$m4/unity-join/Probe.cs"
$campaign=$campaign.Replace('game.Signal = _ => { };','game.AudioCue = SoundProbe.Record;')
$campaign=$campaign.Replace('Check(game.Cleared,objective', 'Check(SoundProbe.Count("RoomClear")==game.P.encounterCounter,"Victory count " + room); Check(game.Cleared,objective')
$campaign=$campaign.Replace('Check(game.Cleared && !game.Ended,', @'
        Check(SoundProbe.Count("TrialVictory")==0,"premature ending sound");
        using (File.Open(save+".tmp",FileMode.OpenOrCreate,FileAccess.Write,FileShare.None))
        {
            Press(InputKey.Z);
            Check(game.InTrial && !game.Ended && SoundProbe.Count("TrialVictory")==0,"blocked ending victory");
        }
        Check(game.Cleared && !game.Ended,
'@)
Set-Content -LiteralPath "$Run/CampaignProbe.cs" -Encoding UTF8 -Value $campaign
$practice=Get-Content -Raw -Encoding UTF8 "$m4/play-practice/PracticeProbe.cs"
$practice=$practice.Substring(0,$practice.IndexOf('namespace DnfPixel.Input'))+$practice.Substring($practice.IndexOf('public static class PracticeProbe'))
$practice=$practice.Replace('game.Signal = _ => { };','game.AudioCue = SoundProbe.Record;')
Set-Content -LiteralPath "$Run/PracticeProbe.cs" -Encoding UTF8 -Value $practice
$routes=Get-Content -Raw -Encoding UTF8 "$m4/play-routes/RouteProbe.cs"
$routes=$routes.Replace('game.Signal = signal => {','game.AudioCue = SoundProbe.Record; game.Signal = signal => {')
$routes=$routes.Replace('int prior = P.encounterCounter','int soundBefore=SoundProbe.Count("RoomClear"); int prior = P.encounterCounter')
$routes=$routes.Replace('if (block) Press(confirm);','if (block) { Check(soundBefore==SoundProbe.Count("RoomClear"),"locked victory sound"); Press(confirm); } Check(soundBefore+1==SoundProbe.Count("RoomClear"),"missing retry victory");')
Set-Content -LiteralPath "$Run/RouteProbe.cs" -Encoding UTF8 -Value $routes
$rescue=Get-Content -Raw -Encoding UTF8 "$m4/play-rescue/RescueProbe.cs"
Set-Content -LiteralPath "$Run/RescueProbe.cs" -Encoding UTF8 -Value $rescue.Replace('g.Signal = e => {','g.AudioCue = SoundProbe.Record; g.Signal = e => {')
$runtime=Get-Content -Raw -Encoding UTF8 "$assets/Scripts/Adventure/M4Game.cs"
$keyUI=Get-Content -Raw -Encoding UTF8 "$assets/Scripts/Input/KeyBindingOverlay.cs"
$mock=Get-Content -Raw -Encoding UTF8 "$PSScriptRoot/HudProbe.cs.in"
function Slice([string]$text,[string]$start,[string]$end) {
    $idx=$text.IndexOf($start)
    return $text.Substring($idx,$text.IndexOf($end,$idx)-$idx)
}
$mock=$mock.Replace('// UPDATE', (Slice $runtime '        void Update()' '        void SyncPanel()'))
$mock=$mock.Replace('// FOCUS', (Slice $runtime '        void OnApplicationFocus' '        void OnDestroy()'))
$mock=$mock.Replace('// CAPTURE', (Slice $keyUI '        private void BeginCapture' '        private void DrawConflict'))
$mock=$mock.Replace('// CONFLICT', (Slice $keyUI '        private void ResolveConflict' '        private GUIStyle Style'))
Set-Content -LiteralPath "$Run/HudProbe.cs" -Encoding UTF8 -Value $mock
$src=@(
    foreach($part in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$assets/Scripts/$part" -File -Filter '*.cs' | Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs','MenuKeys.cs'
    }
    foreach ($name in 'Campaign','CampaignTables','CampaignControls','CampaignTown','WorldDriver','TownMotion','TownWalkV02','CampaignSignals','CampaignPreferences','SettingsSession','CampaignMixer','SoundBank','CampaignSounds','SettingsHud') {
        Get-Item -LiteralPath "$assets/Scripts/Adventure/$name.cs"
    }
    Get-Item -LiteralPath "$Run/HudProbe.cs","$assets/Scripts/Input/MenuKeys.cs"
    Get-Item -LiteralPath "$m4/battle-join/BattlePilot.cs","$PSScriptRoot/SoundProbe.cs","$Run/TrialInputs.cs","$Run/CampaignProbe.cs","$Run/RouteProbe.cs","$Run/RescueProbe.cs","$Run/PracticeProbe.cs"
)
Add-Type -Path $src.FullName -CompilerOptions '/nowarn:0649,0414'
$config="$assets/Data/CombatConfig.json"
foreach ($case in 'settings','campaign','routes','rescue','practice') {
    $path=(New-Item -ItemType Directory -Path "$Run/$case").FullName
    [SoundProbe]::Reset()
    switch ($case) {
        'settings' {
            [SoundProbe]::Run($path)
            [DnfPixel.Adventure.M4Game]::Run($assets,(New-Item -ItemType Directory -Path "$Run/hud").FullName)
        }
        'campaign' { [CampaignProbe]::Run($path,$config,$route.operations,$route.checkpoints.level) }
        'routes' { [RouteProbe]::Run($path,$config) }
        'rescue' { [RescueProbe]::Run($path,$config,$route.operations) }
        'practice' { [PracticeProbe]::Run($path,$config,$route.operations) }
    }
    [SoundProbe]::Finish($case)
}
