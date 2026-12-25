#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '../../../../..')
$sources = @(
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Combat/*.cs') -File
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Progression/*.cs') -File
    Get-ChildItem (Join-Path $root 'Assets/Scripts/World/*.cs') -File
    foreach ($name in 'InputKey','InputActionCatalog','InputProfile','ActionInputBuffer') {
        Get-Item (Join-Path $root "Assets/Scripts/Input/$name.cs")
    }
    Get-Item (Join-Path $PSScriptRoot 'Trace.cs')
)
Add-Type -Path $sources.FullName
$cfg = Get-Content -LiteralPath (Join-Path $root 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($cfg, [DnfPixel.Combat.CombatConfig], $options)
$town = Get-Content -LiteralPath (Join-Path $root 'Assets/Scripts/Adventure/M3TownGame.cs') -Raw -Encoding UTF8
$geometry = $town.Substring($town.IndexOf('private void RefreshTownObstacles()')).Split('walk.SetObstacles(items);')[0]
$rects = [regex]::Matches($geometry, 'Rect\((\d+), (\d+), (\d+), (\d+)\)')
if ($rects.Count -ne 12 -or !$town.Contains('float scale = .44f;')) { throw 'Recheck M3 projection and obstacles' }
[H4Trace]::Run($config, $rects, (Join-Path $PSScriptRoot 'controller.csv'))
