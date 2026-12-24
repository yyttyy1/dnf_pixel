#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '../..')
$core = Join-Path $root 'Assets/Scripts/Input'
$sources = @(
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Combat/*.cs') -File
    Get-Item (Join-Path $root 'Assets/Scripts/World/WorldDefinition.cs')
    Get-Item (Join-Path $core 'InputKey.cs')
    Get-Item (Join-Path $core 'InputActionCatalog.cs')
    Get-Item (Join-Path $core 'InputProfile.cs')
    Get-Item (Join-Path $core 'ActionInputBuffer.cs')
    Get-Item (Join-Path $core 'KeyBindingCapturePolicy.cs')
    Get-Item (Join-Path $core 'InputSettingsCodec.cs')
    Get-Item (Join-Path $core 'InputSettingsStore.cs')
    Get-Item (Join-Path $PSScriptRoot 'InputMappingTests.cs')
)
Add-Type -Path $sources.FullName

$json = Get-Content -LiteralPath (Join-Path $root 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[InputMappingTests]::Run($config)

# 鼠标只能交给 IMGUI 菜单；战斗控制器与输入路由不得读取鼠标按键或屏幕位置。
$controllerFiles = @(
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Adventure/*Game.cs') -File
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Training/*Game.cs') -File
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Input/*.cs') -File
)
$mouseCombat = $controllerFiles | Select-String -Pattern 'GetMouseButton|mousePosition'
if ($mouseCombat) {
    throw 'Combat/input controllers must not read mouse button or cursor position: ' +
        (($mouseCombat | ForEach-Object { "$($_.Path):$($_.LineNumber)" }) -join ', ')
}

$hardcoded = Get-ChildItem (Join-Path $root 'Assets/Scripts/Adventure/*Game.cs'), `
    (Join-Path $root 'Assets/Scripts/Training/*Game.cs') -File |
    Select-String -Pattern '\bKeyCode\b'
if ($hardcoded) {
    throw 'A game controller contains hardcoded KeyCode: ' +
        (($hardcoded | ForEach-Object { "$($_.Path):$($_.LineNumber)" }) -join ', ')
}

Write-Output 'PASS InputMappingTests'
