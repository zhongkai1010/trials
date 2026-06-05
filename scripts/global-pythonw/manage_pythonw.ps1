# 查看和管理 pythonw 进程（隐藏窗口运行的 Python 程序）

Write-Host '========================================' -ForegroundColor Cyan
Write-Host '        pythonw 进程管理工具' -ForegroundColor Cyan
Write-Host '========================================' -ForegroundColor Cyan
Write-Host ''

$pythonwProcesses = Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
    Select-Object ProcessId,
                  @{N='CommandLine';E={$_.CommandLine}},
                  @{N='StartTime';E={$_.CreationDate}}

if (-not $pythonwProcesses) {
    Write-Host '当前没有运行中的 pythonw 进程。' -ForegroundColor Yellow
    Write-Host ''
    Write-Host '按任意键退出...'
    $null = $Host.UI.RawUI.ReadKey('NoEcho,IncludeKeyDown')
    exit 0
}

Write-Host '当前运行的 pythonw 进程：' -ForegroundColor Green
Write-Host ''
Write-Host ('{0,-8} {1,-22} {2}' -f 'PID', '启动时间', '启动参数')
Write-Host ('{0,-8} {1,-22} {2}' -f '---', '--------------------', '--------')

$processList = @()
foreach ($proc in $pythonwProcesses) {
    $cmd = $proc.CommandLine
    if (-not $cmd) { $cmd = '(无法获取命令行)' }
    if ($cmd -match 'apps[\\/]([^\\/]+)') {
        $label = "[$($Matches[1])] $cmd"
    } else {
        $label = $cmd
    }
    if ($label.Length -gt 100) { $label = $label.Substring(0, 97) + '...' }

    $startTime = if ($proc.StartTime) { $proc.StartTime.ToString('yyyy-MM-dd HH:mm:ss') } else { 'N/A' }

    Write-Host ('{0,-8} {1,-22} {2}' -f $proc.ProcessId, $startTime, $label)
    $processList += $proc
}

Write-Host ''
Write-Host '----------------------------------------' -ForegroundColor Gray
Write-Host '输入 PID 终止进程，直接回车退出。' -ForegroundColor Gray
Write-Host ''

while ($true) {
    $userInput = Read-Host '请输入要终止的 PID'

    if ([string]::IsNullOrWhiteSpace($userInput)) {
        Write-Host '已退出。' -ForegroundColor Gray
        exit 0
    }

    if ($userInput -match '^\d+$') {
        $targetPid = [int]$userInput
        $found = $processList | Where-Object { $_.ProcessId -eq $targetPid }

        if ($found) {
            Write-Host "正在终止 PID $targetPid ..." -ForegroundColor Yellow
            try {
                Stop-Process -Id $targetPid -Force -ErrorAction Stop
                Write-Host "PID $targetPid 已终止。" -ForegroundColor Green
            }
            catch {
                Write-Host "终止失败: $_" -ForegroundColor Red
            }
        }
        else {
            Write-Host "PID $targetPid 不在当前 pythonw 进程列表中。" -ForegroundColor Red
        }
    }
    else {
        Write-Host '请输入有效的数字 PID。' -ForegroundColor Red
    }
    Write-Host ''
}
