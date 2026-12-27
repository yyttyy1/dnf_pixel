#requires -Version 7.4
param([Parameter(Mandatory)][string]$Work)
$ErrorActionPreference='Stop'
$unity='D:/Unity/2022.3.62f3/Editor/Data'
$runtime="$Work/Assets/Campaign/Runtime"
$refs = Get-ChildItem "$unity/Managed/UnityEngine" -Filter '*.dll' | ForEach-Object { '-r:'+$_.FullName }
$files = Get-ChildItem $runtime,"$Work/Assets/Scripts/Characters" -Recurse -File -Filter '*.cs'
& dotnet "$unity/DotNetSdkRoslyn/csc.dll" -nologo -nostdlib+ -target:library -langversion:9 "-out:$Work/Rift.dll" "-r:$unity/NetStandard/ref/2.1.0/netstandard.dll" @refs $files.FullName
if ($LASTEXITCODE) { throw 'Campaign compile failed' }
'PASS J07 Campaign + J12, Unity 2022.3.62f3 DLLs'
$scripts = @(
    foreach ($part in 'Combat','Progression','World') {
        Get-ChildItem "$runtime/$part" -File -Filter '*.cs'
    }
    Get-Item "$runtime/Input/InputActionCatalog.cs","$runtime/Input/InputKey.cs"
    Get-Item "$runtime/Adventure/RiftCues.cs","$runtime/Features/report/BattleReport.cs","$runtime/Features/boss3/TideHud.cs","$runtime/Features/monsters/EnemyPose.cs"
    Get-Item "$PSScriptRoot/Checks.cs","$PSScriptRoot/View.cs"
)
$view = Get-Content "$runtime/Adventure/CombatSliceView.cs" -Encoding utf8 -Raw
$position = [regex]::Match($view,'public static Vector3 Position[^;]+;').Value
"using UnityEngine; using DnfPixel.Combat; namespace DnfPixel.Adventure { internal sealed class CombatSliceView { const int PixelsPerUnit=32; $position } }" | Set-Content "$Work/Position.cs"
Add-Type -Path ($scripts.FullName + @("$Work/Position.cs")) -CompilerOptions '/nowarn:0649,0414'
$options=[System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields=$true
$config=[System.Text.Json.JsonSerializer]::Deserialize((Get-Content "$Work/Assets/Data/Campaign.json" -Raw -Encoding utf8),[DnfPixel.Combat.CombatConfig],$options)
[RiftChecks]::Run($config)
