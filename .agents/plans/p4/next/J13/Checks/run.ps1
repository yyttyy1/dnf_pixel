#requires -Version 7.4
param([string] $Data='D:/Unity/2022.3.62f3/Editor/Data', [switch] $CompileOnly)
$ErrorActionPreference='Stop'
$pack = (Resolve-Path "$PSScriptRoot/..").Path
$agents = (Resolve-Path "$pack/../../../..").Path
$base = "$agents/tmp/p4-j07"
$pin = '61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f'
if ((Get-FileHash "$base/built-input.sha256").Hash -ne $pin) { throw 'Wrong J07 candidate' }
$run = (New-Item -ItemType Directory -Path "$agents/tmp/p4-j13/run-$([guid]::NewGuid().ToString('N').Substring(0,8))").FullName
Write-Output "J07 $pin => $run"
$env:TEMP=$run
$env:TMP=$run
$manifest = @{}
foreach ($line in (Get-Content "$base/built-input.sha256")) { $manifest[$line.Substring(66)] = $line.Substring(0,64) }
foreach ($path in $manifest.Keys) {
    if ($path -notmatch '^Assets/((Campaign/Runtime/|Scripts/Characters/).*\.cs|Data/Campaign\.json|Resources/P4/(beast4/.*png|court/.*png|hero/(base.png|poses.json)))$') { continue }
    $target = Join-Path $run $path
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target))
    [IO.File]::Copy("$base/Project/$path",$target)
    if ((Get-FileHash $target).Hash -ne $manifest[$path]) { throw "J07 source changed: $path" }
}
# --no-index-style application inside a separate, empty repository, never in the J07 tree.
git -C $run init -q
if ($LASTEXITCODE) { throw 'isolated init failed' }
git -C $run apply --whitespace=error "$pack/court.patch"
if ($LASTEXITCODE) { throw 'patch failed' }
Copy-Item -LiteralPath "$pack/Assets/Resources/P4/beast4/court-verdict.png" -Destination "$run/Assets/Resources/P4/beast4/"
$runtime = "$run/Assets/Campaign/Runtime"
$rsp = @(
    '-nologo','-nostdlib','-langversion:9','-target:library','-nowarn:0649',"-out:`"$run/Campaign.dll`""
    "-r:`"$Data/NetStandard/ref/2.1.0/netstandard.dll`""
    Get-ChildItem "$Data/Managed/UnityEngine/UnityEngine*.dll" | ForEach-Object { '-r:"' + $_.FullName + '"' }
    Get-ChildItem "$run/Assets" -Recurse -Filter '*.cs' | ForEach-Object { '"'+$_.FullName+'"' }
)
Set-Content "$run/compile.rsp" -Value $rsp -Encoding UTF8
& "$Data/NetCoreRuntime/dotnet.exe" "$Data/DotNetSdkRoslyn/csc.dll" "@$run/compile.rsp"
if ($LASTEXITCODE) { throw 'Campaign compilation failed' }
Write-Output 'PASS Roslyn Campaign + Characters + J13'
if ($CompileOnly) { return }
$view = Get-Content "$runtime/Adventure/CombatSliceView.cs" -Raw -Encoding UTF8
$projection = [regex]::Match($view,'public static Vector3 Position\([^;]+;').Value
$ppu = [regex]::Match($view,'private const int PixelsPerUnit[^;]+;').Value
"using UnityEngine; using DnfPixel.Combat; namespace DnfPixel.Adventure { class CombatSliceView { $ppu $projection } }" | Set-Content "$run/Position.cs" -Encoding utf8
$stub = Get-Content "$agents/plans/m4/play-court-cues/RenderProbe.cs" -Raw -Encoding utf8
$stub = $stub.Replace('public string name;', 'public static Texture2D whiteTexture; public string name;').Replace('public static float Round(', 'public static float Clamp01(float f) => Math.Clamp(f,0,1); public static float Round(')
$stub = $stub.Replace('public Rect(int x, int y, int w, int h) {}', 'public int x,y; public Rect(int x, int y, float w, int h) {this.x=x; this.y=y;}').Replace('public Vector2 pivot;', 'public Rect rect; public Vector2 pivot;').Replace('texture = tex, pivot = pivot','texture = tex, pivot = pivot, rect=rect')
$stub | Set-Content "$run/RenderProbe.cs" -Encoding utf8
$tests = @(
    foreach ($part in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$runtime/$part" -File -Filter '*.cs' | Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs','MenuKeys.cs'
    }
    Get-Item "$runtime/Features/boss1/GateBellFight.cs", "$runtime/Adventure/CourtCues.cs", "$runtime/Features/boss4/KeeperHud.cs", "$runtime/Features/monsters/EnemyPose.cs", "$runtime/Features/hero/BattleHeroPose.cs",
        "$agents/plans/m4/battle-join/BattlePilot.cs", "$run/RenderProbe.cs",
        "$run/Position.cs", "$PSScriptRoot/CourtChecks.cs", "$PSScriptRoot/HudProbe.cs"
)
Add-Type -Path $tests.FullName -CompilerOptions '/nowarn:0649,0414'
$opts = [System.Text.Json.JsonSerializerOptions]::new()
$opts.IncludeFields = $true
$json = Get-Content "$run/Assets/Data/Campaign.json" -Raw -Encoding UTF8
$cfg = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $opts)
[CourtChecks]::Run($cfg, $run)
