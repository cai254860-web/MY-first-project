#requires -Version 5.1
$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$UpdateScript = Join-Path $PSScriptRoot "update_config.ps1"
$TaskName = "Mihomo-Wenhong-AutoUpdate"

if (-not (Test-Path -LiteralPath $UpdateScript -PathType Leaf)) {
    throw "找不到自动更新脚本：$UpdateScript"
}
if (-not (Test-Path -LiteralPath (Join-Path $ProjectRoot "subscriptions.local.yaml") -PathType Leaf)) {
    throw "请先创建 subscriptions.local.yaml 并填写本机订阅地址，再安装定时任务。"
}

$PowerShell = (Get-Command powershell.exe -ErrorAction Stop).Source
$TaskAction = '"' + $PowerShell + '" -NoProfile -ExecutionPolicy Bypass -File "' + $UpdateScript + '"'
& schtasks.exe /Create /SC HOURLY /MO 1 /TN $TaskName /TR $TaskAction /F
if ($LASTEXITCODE -ne 0) {
    throw "创建定时任务失败。"
}

Write-Host "已创建每小时自动更新任务：$TaskName"
Write-Host "现在立即执行一次首次更新……"
& schtasks.exe /Run /TN $TaskName
if ($LASTEXITCODE -ne 0) {
    throw "任务已创建，但立即启动失败；可在 Windows 任务计划程序中手动运行。"
}
Write-Host "完成。生成文件：dist/config.yaml；备份和日志也保存在 dist 文件夹。"
