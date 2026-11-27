$ErrorActionPreference = 'Stop'
$OutputEncoding = New-Object System.Text.UTF8Encoding($false)
[Console]::OutputEncoding = $OutputEncoding
$reportRoot = $PSScriptRoot
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$reportPath = Join-Path $reportRoot ($stamp + '.md')
$logPath = Join-Path $reportRoot ($stamp + '.log')
$errorLogPath = Join-Path $reportRoot ($stamp + '.stderr.log')
$statusPath = Join-Path $reportRoot 'last-status.json'
$started = Get-Date
@{
    status = 'running'
    started = $started.ToString('o')
    report = $reportPath
} | ConvertTo-Json | Set-Content -LiteralPath $statusPath -Encoding UTF8

try {
    $codexCommand = Get-Command codex -ErrorAction SilentlyContinue
    if ($codexCommand) {
        $codex = $codexCommand.Source
    } else {
        $package = Get-AppxPackage -Name 'OpenAI.Codex' |
            Sort-Object Version -Descending | Select-Object -First 1
        $codex = Join-Path $package.InstallLocation 'app/resources/codex.exe'
    }
    if (!(Test-Path -LiteralPath $codex)) { throw 'Codex executable missing.' }
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCommand) {
        $python = $pythonCommand.Source
    } else {
        throw 'Python was not found on PATH. Install Python and add it to PATH.'
    }
    $promptPath = Join-Path $reportRoot 'prompt.md'
    if (!(Test-Path -LiteralPath $promptPath -PathType Leaf)) { throw 'Daily search instructions missing.' }
    $codexArguments = @(
        '--search', 'exec', '--ephemeral', '--skip-git-repo-check',
        '--sandbox', 'read-only', '--color', 'never',
        '--output-last-message', ('"' + $reportPath + '"'), '-'
    )
    $process = Start-Process -FilePath $codex -ArgumentList $codexArguments -WorkingDirectory $reportRoot -RedirectStandardInput $promptPath -RedirectStandardOutput $logPath -RedirectStandardError $errorLogPath -WindowStyle Hidden -Wait -PassThru
    if ($process.ExitCode -ne 0) { throw "Codex exited with code $($process.ExitCode). See $errorLogPath" }
    if (!(Test-Path -LiteralPath $reportPath) -or (Get-Item -LiteralPath $reportPath).Length -eq 0) {
        throw 'Codex did not produce a report.'
    }
    & $python (Join-Path $reportRoot 'render_report.py') $reportPath >> $logPath 2>&1
    if ($LASTEXITCODE -ne 0) { throw 'Report rendering failed.' }
    @{
        status = 'success'
        started = $started.ToString('o')
        finished = (Get-Date).ToString('o')
        report = $reportPath
    } | ConvertTo-Json | Set-Content -LiteralPath $statusPath -Encoding UTF8
    try {
        Add-Type -AssemblyName System.Windows.Forms
        Add-Type -AssemblyName System.Drawing
        $notice = New-Object System.Windows.Forms.NotifyIcon
        $notice.Icon = [System.Drawing.SystemIcons]::Information
        $notice.Visible = $true
        $notice.BalloonTipTitle = '每日招聘检查已完成'
        $notice.BalloonTipText = '在脚本所在目录打开 latest.html 查看今天的岗位。'
        $notice.ShowBalloonTip(10000)
        Start-Sleep -Seconds 10
        $notice.Dispose()
    } catch {
        Add-Content -LiteralPath $logPath -Value ('Notification unavailable: ' + $_.Exception.Message)
    }
} catch {
    @{
        status = 'failed'
        started = $started.ToString('o')
        finished = (Get-Date).ToString('o')
        error = $_.Exception.Message
        log = $logPath
    } | ConvertTo-Json | Set-Content -LiteralPath $statusPath -Encoding UTF8
    Write-Error $_
    exit 1
}
