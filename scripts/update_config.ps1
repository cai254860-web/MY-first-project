#requires -Version 5.1
$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Subscriptions = Join-Path $ProjectRoot "subscriptions.local.yaml"
$Dist = Join-Path $ProjectRoot "dist"
$Output = Join-Path $Dist "config.yaml"
$Next = Join-Path $Dist "config.next.yaml"
$Log = Join-Path $Dist "auto-update.log"

New-Item -ItemType Directory -Force -Path $Dist | Out-Null

function Write-Log([string]$Message) {
    Add-Content -LiteralPath $Log -Encoding UTF8 -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $Message"
}

try {
    if (-not (Test-Path -LiteralPath $Subscriptions -PathType Leaf)) {
        throw "找不到 subscriptions.local.yaml。请先复制示例文件并在本机填写订阅地址。"
    }

    $Python = Get-Command python -ErrorAction SilentlyContinue
    if (-not $Python) {
        throw "找不到 Python。请先安装 Python 3.10 或更新版本。"
    }

    Push-Location $ProjectRoot
    try {
        & $Python.Source "scripts/build_config.py" --subscriptions $Subscriptions --output $Next 2>&1 |
            ForEach-Object { Write-Log "$_" }
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $Next -PathType Leaf)) {
            throw "构建失败；原有 config.yaml 未更改。请查看 dist/auto-update.log。"
        }
    }
    finally {
        Pop-Location
    }

    if (Test-Path -LiteralPath $Output) {
        $Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
        Copy-Item -LiteralPath $Output -Destination (Join-Path $Dist "config.backup-$Stamp.yaml") -Force
    }

    Move-Item -LiteralPath $Next -Destination $Output -Force
    Write-Log "成功：已更新 dist/config.yaml。"
    Get-ChildItem -LiteralPath $Dist -Filter "config.backup-*.yaml" |
        Sort-Object LastWriteTime -Descending |
        Select-Object -Skip 7 |
        Remove-Item -Force
    exit 0
}
catch {
    if (Test-Path -LiteralPath $Next) {
        Remove-Item -LiteralPath $Next -Force -ErrorAction SilentlyContinue
    }
    Write-Log "失败：$($_.Exception.Message)"
    Write-Error $_.Exception.Message
    exit 1
}
