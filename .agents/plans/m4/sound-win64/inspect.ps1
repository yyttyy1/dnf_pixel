#requires -Version 7.4
$ErrorActionPreference='Stop'
$work='D:\dnf\.agents\tmp\m4-sound-win64'
if ((Get-Location).Path -ne $work) { throw 'Use audit.py' }
$dll="$work\Player\Campaign_Data\Managed\Assembly-CSharp.dll"
$cecil='D:\Unity\2022.3.62f3\Editor\Data\Managed\Unity.Cecil.dll'
Add-Type -Path $cecil
$refs = @(Get-ChildItem -LiteralPath "$PSHOME/ref" -Filter '*.dll' | Select-Object -ExpandProperty FullName)
Add-Type -Path "$PSScriptRoot/../gm-release-check/Inspect.cs" -ReferencedAssemblies ($refs + $cecil)
[Inspect]::Assembly($dll,$false)
$asm=[Mono.Cecil.AssemblyDefinition]::ReadAssembly($dll)
try {
    $mod=$asm.MainModule
    $game=$mod.GetType('DnfPixel.Adventure.M4Game')
    function RequireOps($type,$name,$tokens) {
        $op=($type.Methods | Where-Object Name -CEQ $name).Body.Instructions.Operand -join "`n"
        foreach($t in $tokens) { if (!$op.Contains($t)) {throw "Missing $name : $t"} }
    }
    RequireOps $game 'get_DataFolder' @('Application::get_dataPath','../CampaignProfile','Path::Combine','Path::GetFullPath')
    RequireOps $game 'Awake' @('M4Game::get_DataFolder','save.json','Campaign::.ctor','input.json','InputSettingsStore::.ctor','CampaignSounds::.ctor','M4Game::InitPreferences')
    RequireOps $game 'InitPreferences' @('M4Game::get_DataFolder','PreferenceStore::.ctor','SettingsSession::.ctor')
    RequireOps $game 'Update' @('PreferencesFrame','SyncSound')
    RequireOps $game 'TownHud' @('OpenPreferences')
    RequireOps $game 'PausePick' @('OpenPreferences')
    RequireOps ($mod.GetType('DnfPixel.Adventure.PreferenceStore')) '.ctor' @('preferences.json','Path::Combine')
    RequireOps ($mod.GetType('DnfPixel.Adventure.CampaignSounds')) 'Clip' @('CampaignSounds/','Resources::Load')
    foreach ($t in $mod.GetTypes()) {
        if ($t.Name -cmatch 'Gm[A-Z]|[a-z]Gm$|^GM') { throw $t.Name }
        foreach ($method in $t.Methods.Where({$_.HasBody})) {
            if ($method.Name -cmatch 'Gm[A-Z]|[a-z]Gm$|^GM') {throw $method.Name}
            foreach ($i in $method.Body.Instructions) {
                if ($i.Operand -isnot [Mono.Cecil.MethodReference]) {continue}
                $target=$i.Operand.DeclaringType.FullName
                if ($target -match '^(System\.Net\.|UnityEngine\.(Networking\.|WWW|PlayerPrefs))') {throw $target}
                if ($target -match '^System\.IO\.(File|FileInfo|FileStream|Directory)$' -and $t.Name -notin 'ProfileStorage','InputSettingsStore','PreferenceStore') {throw $method.FullName}
                if ($target -eq 'System.Environment' -and $i.Operand.Name -eq 'GetFolderPath' -and $t.Name -notin 'ProfileStorage','InputSettingsStore') {throw $method.FullName}
            }
        }
    }
    'PASS real DLL: local profile, input and preferences paths; menu and sound wiring; no managed network or PlayerPrefs calls'
} finally { $asm.Dispose() }
