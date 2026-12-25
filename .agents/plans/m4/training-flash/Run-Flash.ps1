#requires -Version 7.1
param([string]$Unity = 'D:/Unity/2022.3.62f3/Editor/Unity.exe')
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$relative = '.agents/plans/m4/training-flash/.probe'
$project = Join-Path $root $relative
if ($project -ne (Join-Path $PSScriptRoot '.probe')) { throw 'Unexpected probe location' }
if (!(Test-Path -LiteralPath $Unity -PathType Leaf)) { throw 'Specify -Unity with the path to Unity.exe' }
$patch = Join-Path $PSScriptRoot 'training-flash.patch'
git -C $root apply --check $patch
if ($LASTEXITCODE) { throw 'TrainingHud.cs changed: review patch context before running.' }

# Only copied scripts enter this disposable project; do not resolve the main project's packages.
foreach ($dir in 'Assets/Scripts/Training', 'Assets/Scripts/Combat', 'Assets/Scripts/Input', 'Packages', 'ProjectSettings') {
    [void][IO.Directory]::CreateDirectory((Join-Path $project $dir))
}
$assets = Join-Path $project 'Assets'
foreach ($group in 'Combat', 'Input', 'Training') {
    Get-ChildItem (Join-Path $root "Assets/Scripts/$group/*.cs") -File |
        Copy-Item -Destination (Join-Path $assets "Scripts/$group")
}
foreach ($file in 'Audio/TrainingAudio.cs', 'Characters/HeroIdle.cs', 'World/WorldDefinition.cs') {
    Copy-Item -LiteralPath (Join-Path $root "Assets/Scripts/$file") -Destination $assets
}
Copy-Item -LiteralPath (Join-Path $root 'ProjectSettings/ProjectVersion.txt') -Destination (Join-Path $project 'ProjectSettings')
Copy-Item -LiteralPath (Join-Path $root 'Assets/Data/CombatConfig.json') -Destination $project
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'FlashProbe.cs') -Destination $assets
$hud = Get-Content -LiteralPath (Join-Path $assets 'Scripts/Training/TrainingHud.cs') -Encoding utf8 -Raw
$hud.Replace('TrainingHud','BaselineHud') | Set-Content -LiteralPath (Join-Path $assets 'BaselineHud.cs') -Encoding utf8 -NoNewline
git -C $root apply --directory=$relative $patch
if ($LASTEXITCODE) { throw 'Could not apply candidate to the copy' }
@'
{
  "dependencies": {
    "com.unity.ugui": "1.0.0",
    "com.unity.modules.animation": "1.0.0",
    "com.unity.modules.audio": "1.0.0",
    "com.unity.modules.jsonserialize": "1.0.0"
  }
}
'@ | Set-Content -LiteralPath (Join-Path $project 'Packages/manifest.json') -Encoding utf8

$log = Join-Path $project 'Editor.log'
$settings = Join-Path $project 'input.json'
$argsList = @('-batchmode', '-nographics', '-quit', '-projectPath', "`"$project`"", '-logFile', "`"$log`"",
              '-executeMethod', 'FlashProbe.Run', '-input-settings-path', "`"$settings`"", '-job-worker-count', '2')
$run = Start-Process -FilePath $Unity -ArgumentList $argsList -PassThru -Wait -WindowStyle Hidden
if ($run.ExitCode -or !(Select-String -LiteralPath $log -SimpleMatch 'PASS training-flash' -Quiet)) {
    Select-String -LiteralPath $log -Pattern 'error CS|Exception:|FLASH FAIL|Aborting batchmode' | Select-Object -Last 15
    throw "Unity exit $($run.ExitCode): inspect $log"
}
Copy-Item -LiteralPath (Join-Path $project 'trace.csv') -Destination $PSScriptRoot
Get-Content -LiteralPath (Join-Path $project 'trace.csv')
Write-Output 'PASS training-flash'
