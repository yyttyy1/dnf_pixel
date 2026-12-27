#requires -Version 7.4
$ErrorActionPreference = 'Stop'
$scripts = Join-Path (Get-Location) 'Assets/Campaign/Runtime'
$cs = @(
    foreach ($part in 'Combat','Progression','World','Input') {
        Get-ChildItem -LiteralPath "$scripts/$part" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs','MenuKeys.cs','InputRouter.cs'
    }
    Get-Item -LiteralPath "$scripts/Features/boss1/GateBellFight.cs","$scripts/Features/boss2/ForemanHud.cs",
        "$scripts/Features/monsters/EnemyPose.cs","$scripts/Features/hero/BattleHeroPose.cs",
        "$scripts/Adventure/MineCues.cs","$PSScriptRoot/Check.cs","$PSScriptRoot/Draw.cs"
)
Add-Type -Path $cs.FullName -CompilerOptions '/nowarn:0649,0414'
[MineCheck]::Run((Get-Location).Path)
