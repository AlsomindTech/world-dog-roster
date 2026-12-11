<# : Windows setup for the Taiwan data upload of AlsomindTech/world-dog-roster (double-click once)
@echo off
set "SETUP_FILE=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-Expression ([System.IO.File]::ReadAllText($env:SETUP_FILE))"
echo.
pause
exit /b
#>
# 台灣狗名單：設定這台電腦每天下載農業部動物認領養公開資料，原封不動上傳到 GitHub 的 tw-feed 分支。
# 點兩下執行一次即可。會做的事：
#   1. 檢查 Python 和 git（沒有的話，問你要不要安裝）
#   2. 把 tw_feed_upload.py 放到「使用者資料夾\world-dog-roster-tw-feed-tool」
#   3. 立刻執行一次（第一次上傳時可能跳出 GitHub 登入視窗，請自己登入）
#   4. 在「工作排程器」加入每天 03:30 和 12:30 執行（名稱：world-dog-roster tw-feed）
# 要停用：打開「工作排程器」，刪除 world-dog-roster tw-feed。

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$Tool = Join-Path $env:USERPROFILE 'world-dog-roster-tw-feed-tool'
$Work = Join-Path $env:USERPROFILE 'world-dog-roster-tw-feed'
$Raw = 'https://raw.githubusercontent.com/AlsomindTech/world-dog-roster/main/scraper/tw_feed_upload.py'
$TaskName = 'world-dog-roster tw-feed'

function Find-Python {
    foreach ($name in @('py', 'python')) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }
        $pyArgs = @('-c', 'import sys; print(sys.executable)')
        if ($name -eq 'py') { $pyArgs = @('-3') + $pyArgs }
        try {
            $out = & $cmd.Source @pyArgs 2>$null
            if ($LASTEXITCODE -eq 0 -and $out) {
                $exe = ($out | Select-Object -First 1).Trim()
                if (Test-Path -LiteralPath $exe) { return $exe }
            }
        } catch { }
    }
    return $null
}

function Find-Git {
    $cmd = Get-Command git -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    foreach ($p in @("$env:ProgramFiles\Git\cmd\git.exe", "$env:LOCALAPPDATA\Programs\Git\cmd\git.exe")) {
        if (Test-Path -LiteralPath $p) { return $p }
    }
    return $null
}

function Install-Offer($what, $id, $page) {
    Write-Host "這台電腦還沒有 $what。"
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        $ans = Read-Host "要現在安裝 $what 嗎？輸入 Y 再按 Enter"
        if ($ans -match '^[Yy]') {
            winget install -e --id $id
            Write-Host ''
            Write-Host '安裝好以後，請關掉這個視窗，再點兩下這個設定檔一次。'
            return
        }
    }
    Write-Host "請到 $page 下載安裝，裝好後再點兩下這個設定檔一次。"
}

function Main {
    Write-Host '台灣狗名單：設定這台電腦每天下載農業部的資料，再上傳到 GitHub'
    Write-Host ''

    $py = Find-Python
    if (-not $py) { Install-Offer 'Python' 'Python.Python.3.12' 'https://www.python.org/downloads/ （安裝時勾選 Add python.exe to PATH）'; return }
    Write-Host "Python：$py"
    $git = Find-Git
    if (-not $git) { Install-Offer 'git' 'Git.Git' 'https://git-scm.com/download/win'; return }
    Write-Host "git：$git"

    New-Item -ItemType Directory -Force -Path $Tool | Out-Null
    $Script = Join-Path $Tool 'tw_feed_upload.py'
    Invoke-WebRequest -UseBasicParsing -Uri $Raw -OutFile $Script
    Write-Host "程式：$Script"

    Write-Host ''
    Write-Host '第一次執行：下載台灣的狗名單，再上傳到 GitHub（大約 1 到 3 分鐘）。'
    Write-Host '如果跳出 GitHub 登入視窗，請登入可以修改 AlsomindTech/world-dog-roster 的帳號。'
    $env:TW_FEED_GIT = $git
    & $py $Script $Work
    if ($LASTEXITCODE -ne 0) {
        Write-Host ''
        Write-Host '第一次執行沒有成功，還沒有設定每天執行。請把這個視窗的文字拍照或複製給 Claude。'
        return
    }

    $runner = Join-Path (Split-Path -Parent $py) 'pythonw.exe'
    if (-not (Test-Path -LiteralPath $runner)) { $runner = $py }
    $action = New-ScheduledTaskAction -Execute $runner -Argument ('"{0}" "{1}"' -f $Script, $Work) -WorkingDirectory $Tool
    $triggers = @((New-ScheduledTaskTrigger -Daily -At '03:30'), (New-ScheduledTaskTrigger -Daily -At '12:30'))
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $triggers -Settings $settings -Force -Description '每天下載農業部動物認領養公開資料，上傳到 AlsomindTech/world-dog-roster 的 tw-feed 分支' | Out-Null
    $info = Get-ScheduledTask -TaskName $TaskName | Get-ScheduledTaskInfo

    Write-Host ''
    Write-Host '設定完成。'
    Write-Host ('每天 03:30 和 12:30 自動執行；電腦睡眠時會叫醒它，關機時會在開機後補做。下次執行：{0}' -f $info.NextRunTime)
    Write-Host ('每次執行的結果寫在：{0}' -f (Join-Path $Work 'last_run.txt'))
}

try { Main } catch { Write-Host ''; Write-Host ('出錯了：{0}' -f $_.Exception.Message); Write-Host '請把這個視窗的文字拍照或複製給 Claude。' }
