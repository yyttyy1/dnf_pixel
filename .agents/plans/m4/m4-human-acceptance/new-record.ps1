param(
    [Parameter(Mandatory = $true)]
    [string]$BuildRoot,
    [string]$Operator = "",
    [string]$OutputRoot = ""
)

$ErrorActionPreference = "Stop"
$package = Join-Path $PSScriptRoot "..\..\..\backups\m4-play-20261225-201534\M4-play-20261225-201534-win64.zip"
if (-not (Test-Path -LiteralPath $BuildRoot -PathType Container)) {
    throw "BuildRoot 不存在或不是目录：$BuildRoot"
}
if (-not (Test-Path -LiteralPath $package -PathType Leaf)) {
    throw "只读基线 ZIP 不存在：$package"
}

if ([string]::IsNullOrWhiteSpace($OutputRoot)) {
    $OutputRoot = Join-Path $PSScriptRoot "..\..\..\tmp\m4-m4-human-acceptance\records"
}
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$recordDir = Join-Path $OutputRoot $stamp
New-Item -ItemType Directory -Force -Path $recordDir | Out-Null

$matrix = Join-Path $PSScriptRoot "acceptance-matrix.csv"
Copy-Item -LiteralPath $matrix -Destination (Join-Path $recordDir "acceptance-matrix.csv")

$zipHash = (Get-FileHash -LiteralPath $package -Algorithm SHA256).Hash
$record = @"
# M4 真人验收记录

- Record: $stamp
- Operator: $Operator
- BuildRoot: $BuildRoot
- Baseline ZIP: $package
- Baseline SHA256: $zipHash
- StartedAt: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss zzz")
- Status: PENDING

## 规则

逐行填写 `acceptance-matrix.csv`。`PENDING` 只能由真人在实际操作后改为 `PASS`、`FAIL` 或 `BLOCKED`。自动日志、截图和启动检查只能作为 `Evidence`，不能替代真人结论。

## 结论

- Blocking issues: PENDING
- Full route completed: PENDING
- Settings and key binding: PENDING
- Audio with device: PENDING
- Audio without device / muted: PENDING
- Reopen and save readback: PENDING
- Human sign-off: PENDING
"@
Set-Content -LiteralPath (Join-Path $recordDir "record.md") -Value $record -Encoding UTF8
Set-Content -LiteralPath (Join-Path $recordDir "issues.md") -Value "# 问题记录`r`n`r`n没有真人填写前保持空白。每项写明：编号、复现步骤、实际结果、期望结果、阻断等级、复验结果。`r`n" -Encoding UTF8

Write-Output "Created: $recordDir"
Write-Output "Baseline SHA256: $zipHash"

