#requires -Version 7.4
param([Parameter(Mandatory)][string]$Work)
$ErrorActionPreference = 'Stop'
$dir = Get-Item -LiteralPath $Work
$parent = (Resolve-Path -LiteralPath "$PSScriptRoot/../../../tmp/m4-play-gear").Path
if ($dir.Parent.FullName -ne $parent -or $dir.Name -notmatch '^run-[a-f0-9]{32}$' -or $dir.LinkType) { throw 'Use verify.py to prepare a private run.' }
$assets = Join-Path $Work 'Project/Assets'
$probe = New-Item -ItemType Directory -Path (Join-Path $Work ('probe-' + [guid]::NewGuid().ToString('N')))
$env:TEMP = $env:TMP = $probe.FullName
$paths = @(
    foreach ($module in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$assets/Scripts/$module" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs'
    }
    foreach ($name in 'Campaign','CampaignControls','CampaignTables') {
        Get-Item -LiteralPath "$assets/Scripts/Adventure/$name.cs"
    }
    Get-Item -LiteralPath "$Work/Hud.cs", "$Work/Keyboard.cs", "$PSScriptRoot/GearProbe.cs"
)
Add-Type -Path $paths.FullName -CompilerOptions '/nowarn:0649'
[DnfPixel.Adventure.M4Game]::Run($probe.FullName, "$assets/Data/CombatConfig.json")

# Font metrics are only an offline fit check, not a Unity render.
$bitmap = [Drawing.Bitmap]::new(1280,720)
$surface = [Drawing.Graphics]::FromImage($bitmap)
$surface.PageUnit = [Drawing.GraphicsUnit]::Pixel
$fonts = @{}
try {
    foreach ($size in 20,22,23,31) {
        $fonts[$size] = [Drawing.Font]::new('Microsoft YaHei',$size,[Drawing.GraphicsUnit]::Pixel)
    }
    $labels = [DnfPixel.Adventure.M4Game]::Samples
    foreach ($sample in $labels) {
        $parts = $sample.Split('|',4)
        $font = $fonts[[int]$parts[0]]
        $measure = $surface.MeasureString($parts[3],$font,2000,[Drawing.StringFormat]::GenericTypographic)
        if ($measure.Width -gt [int]$parts[1] -or $measure.Height -gt [int]$parts[2]) {
            throw "Text overrun: $sample = $measure"
        }
    }
    Write-Host "PASS 1280x720 bounds and estimated YaHei fit: $($labels.Count) unique strings/sizes"
} finally {
    foreach ($font in $fonts.Values) { $font.Dispose() }
    $surface.Dispose()
    $bitmap.Dispose()
}
