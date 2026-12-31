# undertow_ru_firepower（v0.2）一键卸载器。
# 删除 mod 目录，并按安装时的快照把被替换的内容恢复回去，
# 同时清掉安装器自己产生的记录与备份。
# 全程不碰游戏 PCK、不碰战役存档，也不碰 Cpt-Ryo 创意工坊 mod。
[CmdletBinding()]
param(
    [string]$UserDataDir = '',
    [switch]$Force,
    [switch]$RestorePrevious,
    [switch]$DryRun,
    [switch]$Quiet
)

$ErrorActionPreference = 'Stop'

$script:PackId    = 'undertow_ru_firepower'
$script:ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$script:RootDir   = Split-Path -Parent $script:ScriptDir
$script:LogLines  = New-Object System.Collections.Generic.List[string]

function Write-Log {
    param([string]$Text, [string]$Level = 'INFO')
    $line = '[{0}] {1} {2}' -f (Get-Date -Format 'HH:mm:ss'), $Level.PadRight(5), $Text
    $script:LogLines.Add($line)
    if (-not $Quiet) { Write-Host $line }
}

function Fail {
    param([string]$Text)
    Write-Log $Text 'ERROR'
    if (-not $Quiet) {
        Write-Host ''
        Write-Host '卸载失败。按回车键关闭窗口……'
        [void](Read-Host)
    }
    exit 2
}

function Find-UserDataDir {
    $candidates = @(
        (Join-Path $env:APPDATA 'Godot\app_userdata\Steel Wolverines- Modern Armored Combat'),
        (Join-Path $env:APPDATA 'Godot\app_userdata\Steel Wolverines')
    )
    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath (Join-Path $candidate 'UndertowFirepowerBackup')) { return $candidate }
        if (Test-Path -LiteralPath (Join-Path $candidate 'campaign_save.json')) { return $candidate }
    }
    $root = Join-Path $env:APPDATA 'Godot\app_userdata'
    if (Test-Path -LiteralPath $root) {
        $hits = @(Get-ChildItem -LiteralPath $root -Directory |
                  Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'UndertowFirepowerBackup') })
        if ($hits.Count -eq 1) { return $hits[0].FullName }
    }
    return ''
}

if ([string]::IsNullOrWhiteSpace($UserDataDir)) { $UserDataDir = Find-UserDataDir }
if ([string]::IsNullOrWhiteSpace($UserDataDir) -or -not (Test-Path -LiteralPath $UserDataDir)) {
    Fail '没有找到《Steel Wolverines》的用户数据目录。游戏装在别处时请用 -UserDataDir "<完整路径>" 指定。'
}

$packDir   = Join-Path (Join-Path $UserDataDir 'mods') $script:PackId
$backupDir = Join-Path $UserDataDir 'UndertowFirepowerBackup'
$statePath = Join-Path $backupDir 'state.json'

try { $Host.UI.RawUI.WindowTitle = "西线暗潮 · 俄军场外支援扩展 v$Version —— 卸载" } catch { }
Write-Host ''
Write-Host "  《西线暗潮》俄军场外支援扩展 v$Version"
Write-Host '  正在卸载，请稍候……'
Write-Host ''
if ($DryRun) { Write-Host '  （预演模式：只检查，不删除任何文件）' }

Write-Log ('游戏用户数据目录：' + $UserDataDir)

$state = $null
if (Test-Path -LiteralPath $statePath) {
    try { $state = Get-Content -LiteralPath $statePath -Raw -Encoding UTF8 | ConvertFrom-Json }
    catch { Write-Log '安装记录 state.json 解析失败，改为直接删除目录。' 'WARN' }
}

if (-not (Test-Path -LiteralPath $packDir) -and -not (Test-Path -LiteralPath $backupDir)) {
    Write-Log '没有可卸载的内容：mod 目录和安装器备份都不存在。'
    if (-not $Quiet) { Write-Host ''; Write-Host '按回车键关闭窗口……'; [void](Read-Host) }
    exit 0
}

if ((Test-Path -LiteralPath $packDir) -and $null -eq $state -and -not $Force) {
    Fail ('目录存在但缺少安装记录，说明它不是本安装器装的：' + $packDir + '。请先移走，或加 -Force 强制卸载。')
}

# Report modified files before deleting anything.
if ((Test-Path -LiteralPath $packDir) -and $null -ne $state -and $null -ne $state.files) {
    $changed = 0
    foreach ($file in @(Get-ChildItem -LiteralPath $packDir -Recurse -File)) {
        $relative = $file.FullName.Substring($packDir.Length + 1).Replace('\', '/')
        $expected = $null
        try { $expected = $state.files.$relative } catch { $expected = $null }
        if ($null -eq $expected) { continue }
        $actual = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLower()
        if ($actual -ne $expected) { $changed++ }
    }
    if ($changed -gt 0) { Write-Log ($changed.ToString() + ' 个已安装文件与记录不一致（安装后被改过）。') 'WARN' }
}

if ($DryRun) {
    Write-Log '预演模式：没有删除任何文件。'
    if (Test-Path -LiteralPath $packDir) { Write-Log ('将删除：' + $packDir) }
    if (Test-Path -LiteralPath $backupDir) { Write-Log ('将删除：' + $backupDir) }
    exit 0
}

if (Test-Path -LiteralPath $packDir) {
    Remove-Item -LiteralPath $packDir -Recurse -Force
    Write-Log ('已删除：' + $packDir)
}

# Remove the scenario entry the installer placed on the SCENARIOS board, then put
# back whatever file it displaced (a user copy, or an older DLC version).
$scenariosDir = Join-Path $UserDataDir 'scenarios'
if ($null -ne $state -and $null -ne $state.scenario_files) {
    foreach ($name in @($state.scenario_files)) {
        $target = Join-Path $scenariosDir ([string]$name)
        if (Test-Path -LiteralPath $target) {
            Remove-Item -LiteralPath $target -Force
            Write-Log ('已移除场景条目：' + [string]$name)
        }
    }
    $scenarioBackupDir = Join-Path $backupDir ([string]$state.scenario_backup_dir)
    if (Test-Path -LiteralPath $scenarioBackupDir) {
        foreach ($file in @(Get-ChildItem -LiteralPath $scenarioBackupDir -File)) {
            Copy-Item -LiteralPath $file.FullName -Destination (Join-Path $scenariosDir $file.Name) -Force
            Write-Log ('已恢复原有的场景条目：' + $file.Name)
        }
    }
}

$logsDir = Join-Path $UserDataDir 'UndertowFirepowerLogs'
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
$uninstallStamp = Get-Date -Format 'yyyyMMdd_HHmmss'
if (Test-Path -LiteralPath $statePath) {
    Copy-Item -LiteralPath $statePath -Destination (Join-Path $logsDir ('state_' + $uninstallStamp + '.json')) -Force
}

if ($RestorePrevious -and $null -ne $state -and -not [string]::IsNullOrWhiteSpace([string]$state.previous)) {
    $prevPath = Join-Path $backupDir ([string]$state.previous)
    if (Test-Path -LiteralPath $prevPath) {
        Move-Item -LiteralPath $prevPath -Destination $packDir -Force
        Write-Log ('已恢复旧版本安装快照：' + $prevPath)
    } else {
        Write-Log ('旧版本快照不见了：' + $prevPath) 'WARN'
    }
} elseif ($null -ne $state -and -not [string]::IsNullOrWhiteSpace([string]$state.previous)) {
    Write-Log '存在旧版本快照但没有恢复（未加 -RestorePrevious），它会随备份目录一起被删除。'
}

if (Test-Path -LiteralPath $backupDir) {
    Remove-Item -LiteralPath $backupDir -Recurse -Force
    Write-Log ('已删除安装器备份：' + $backupDir)
}

$leftover = @(Get-ChildItem -LiteralPath (Join-Path $UserDataDir 'mods') -Directory -ErrorAction SilentlyContinue |
              Where-Object { $_.Name -like '*firepower*' })
if ($leftover.Count -eq 0) {
    Write-Log '卸载完成：mods 目录下已无本包残留。'
} else {
    Write-Log ('注意：仍有残留目录：' + (($leftover | ForEach-Object { $_.Name }) -join '、')) 'WARN'
}

$uninstallLog = Join-Path $logsDir ('uninstall_' + $uninstallStamp + '.log')
$script:LogLines | Set-Content -LiteralPath $uninstallLog -Encoding UTF8
Write-Log ('卸载日志：' + $uninstallLog)

if (-not $Quiet) { Write-Host ''; Write-Host '完成。按回车键关闭窗口……'; [void](Read-Host) }
exit 0
