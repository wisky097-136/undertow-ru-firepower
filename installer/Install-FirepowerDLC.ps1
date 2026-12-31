# undertow_ru_firepower（v0.2）一键安装器。
# 把一个纯数据 mod 包装进游戏的用户数据 "mods" 目录，并写入语言目录（缺 Cpt-Ryo 中文包时连字体一起装）。
#
# 全程不碰游戏 PCK、不碰 campaign.json / 战役存档，也不碰 Cpt-Ryo 创意工坊 mod。
#
[CmdletBinding()]
param(
    [string]$UserDataDir = '',
    [string]$Version = '',
    [switch]$Force,
    [switch]$DryRun,
    [switch]$NoLocale,
    [switch]$Quiet,
    [switch]$NoPromo,
    [int]$PromoPreviewSeconds = 0,
    [string]$PromoScreenshot = ''
)

$ErrorActionPreference = 'Stop'

$script:PackId    = 'undertow_ru_firepower'
$script:ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$script:RootDir   = Split-Path -Parent $script:ScriptDir
$script:PackSrc   = Join-Path $script:RootDir 'modpack\undertow_ru_firepower'
$script:LogLines  = New-Object System.Collections.Generic.List[string]

# 版本号以包里 mod.json 为准，避免安装器写死版本与数据脱节。
if (-not $Version) {
    $modJsonPath = Join-Path $script:PackSrc 'mod.json'
    if (Test-Path -LiteralPath $modJsonPath) {
        try {
            $Version = [string]((Get-Content -LiteralPath $modJsonPath -Raw -Encoding UTF8 | ConvertFrom-Json).version)
        } catch {
            $Version = ''
        }
    }
    if (-not $Version) { $Version = '0.2.5' }
}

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
        Write-Host '安装失败。按回车键关闭窗口……'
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
        if (Test-Path -LiteralPath (Join-Path $candidate 'campaign_save.json')) { return $candidate }
    }
    $root = Join-Path $env:APPDATA 'Godot\app_userdata'
    if (Test-Path -LiteralPath $root) {
        $hits = @(Get-ChildItem -LiteralPath $root -Directory |
                  Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'campaign_save.json') })
        if ($hits.Count -eq 1) { return $hits[0].FullName }
        if ($hits.Count -gt 1) {
            Fail ('找到多个游戏用户数据目录（' + (($hits | ForEach-Object { $_.Name }) -join '、') + '）。请用 -UserDataDir "<完整路径>" 重新运行。')
        }
    }
    return ''
}

# ---- 安装完成页的跨作品推荐（包装层，不读写任何游戏数据） -------------------
function Read-PromoConfig {
    $promoDir = Join-Path $script:RootDir 'promo'
    $cfgPath = Join-Path $promoDir 'promo_config.json'
    if (-not (Test-Path -LiteralPath $cfgPath)) { return $null }
    try {
        $cfg = Get-Content -LiteralPath $cfgPath -Raw -Encoding UTF8 | ConvertFrom-Json
    } catch {
        return $null
    }
    if (-not $cfg.enabled) { return $null }
    $poster = ''
    if ($cfg.poster_file) {
        $candidate = Join-Path $promoDir ([string]$cfg.poster_file)
        if (Test-Path -LiteralPath $candidate) { $poster = $candidate }
    }
    return [pscustomobject]@{ Config = $cfg; Poster = $poster; Dir = $promoDir }
}

function Test-PromoTargetInstalled {
    param($Config, [string]$UserRoot)
    foreach ($rel in @($Config.target_detect_paths)) {
        if (-not $rel) { continue }
        $probe = Join-Path $UserRoot ($rel.ToString().Replace('/', '\'))
        if (Test-Path -LiteralPath $probe) { return $true }
    }
    return $false
}

function Show-CrossPromoDialog {
    param(
        $Promo,
        [int]$AutoCloseSeconds = 0,
        [string]$ShotPath = ''
    )
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    $cfg = $Promo.Config
    $dark = [System.Drawing.Color]::FromArgb(15, 20, 25)
    $amber = [System.Drawing.Color]::FromArgb(255, 176, 0)
    $ink = [System.Drawing.Color]::FromArgb(232, 236, 240)

    # 竖向紧凑版：海报 540x720 承载全部文案，下面只留一个大按钮与一个关闭。
    $posterW = 540
    $posterH = 720
    $form = New-Object System.Windows.Forms.Form
    $form.Text = '同作者作品推荐'
    $form.ClientSize = New-Object System.Drawing.Size(($posterW + 20), ($posterH + 84))
    $form.StartPosition = 'CenterScreen'
    $form.FormBorderStyle = 'FixedDialog'
    $form.MaximizeBox = $false
    $form.MinimizeBox = $false
    $form.BackColor = $dark
    $form.TopMost = $true
    $form.AutoScaleMode = [System.Windows.Forms.AutoScaleMode]::Dpi

    $pic = New-Object System.Windows.Forms.PictureBox
    $pic.Size = New-Object System.Drawing.Size($posterW, $posterH)
    $pic.Location = New-Object System.Drawing.Point(10, 10)
    $pic.SizeMode = [System.Windows.Forms.PictureBoxSizeMode]::Zoom
    $pic.BackColor = [System.Drawing.Color]::FromArgb(10, 13, 16)
    if ($Promo.Poster -ne '') {
        try { $pic.Image = [System.Drawing.Image]::FromFile($Promo.Poster) } catch { }
    }
    $form.Controls.Add($pic)

    $go = New-Object System.Windows.Forms.Button
    $go.Text = [string]$cfg.cta_text
    $go.Font = New-Object System.Drawing.Font('Microsoft YaHei UI', 11, [System.Drawing.FontStyle]::Bold)
    $go.Size = New-Object System.Drawing.Size(($posterW - 96), 46)
    $go.Location = New-Object System.Drawing.Point(10, ($posterH + 26))
    $go.BackColor = $amber
    $go.ForeColor = [System.Drawing.Color]::FromArgb(20, 20, 20)
    $go.FlatStyle = 'Flat'
    $go.FlatAppearance.BorderSize = 0
    $go.Add_Click({
        $u = [string]$cfg.url
        if ($u -match '^https://') { try { Start-Process $u } catch { } }
        $form.Close()
    })
    $form.Controls.Add($go)

    $close = New-Object System.Windows.Forms.Button
    $close.Text = '关闭'
    $close.Font = New-Object System.Drawing.Font('Microsoft YaHei UI', 9)
    $close.Size = New-Object System.Drawing.Size(86, 46)
    $close.Location = New-Object System.Drawing.Point(($posterW - 76), ($posterH + 26))
    $close.BackColor = [System.Drawing.Color]::FromArgb(36, 46, 56)
    $close.ForeColor = $ink
    $close.FlatStyle = 'Flat'
    $close.FlatAppearance.BorderColor = [System.Drawing.Color]::FromArgb(70, 84, 98)
    $close.Add_Click({ $form.Close() })
    $form.Controls.Add($close)

    $form.AcceptButton = $go
    $form.CancelButton = $close

    # 计时器：可见后 600ms 截图（可选），AutoCloseSeconds 秒后自动关闭；无倒计时则模态等待。
    $autoTimer = New-Object System.Windows.Forms.Timer
    $autoTimer.Interval = [Math]::Max(1000, $AutoCloseSeconds * 1000)
    $autoTimer.Add_Tick({
        $autoTimer.Stop()
        $form.Close()
    })
    $shotTimer = New-Object System.Windows.Forms.Timer
    $shotTimer.Interval = 600
    $shotTimer.Add_Tick({
        $shotTimer.Stop()
        if ($ShotPath -ne '') {
            try {
                $bmp = New-Object System.Drawing.Bitmap($form.Width, $form.Height)
                $rect = New-Object System.Drawing.Rectangle(0, 0, $form.Width, $form.Height)
                $form.DrawToBitmap($bmp, $rect)
                $bmp.Save($ShotPath, [System.Drawing.Imaging.ImageFormat]::Png)
                $bmp.Dispose()
            } catch {
                Write-Log ('推荐弹窗截屏失败：' + $_.Exception.Message) 'WARN'
            }
        }
    })
    $form.Add_Shown({
        $shotTimer.Start()
        if ($AutoCloseSeconds -gt 0) { $autoTimer.Start() }
    })
    [void]$form.ShowDialog()
    $form.Dispose()
}


function Get-RyoState {
    param([string]$UserRoot)
    $result = [ordered]@{ Present = $false; Source = ''; Detail = '' }
    $localePo = Join-Path $UserRoot 'locale\zh.po'
    if (Test-Path -LiteralPath $localePo) {
        $result.Present = $true
        $result.Source = 'user-locale'
        $result.Detail = $localePo
        return $result
    }
    $modsRoot = Join-Path $UserRoot 'mods'
    if (Test-Path -LiteralPath $modsRoot) {
        foreach ($dir in @(Get-ChildItem -LiteralPath $modsRoot -Directory)) {
            $manifest = Join-Path $dir.FullName 'mod.json'
            if (-not (Test-Path -LiteralPath $manifest)) { continue }
            $raw = Get-Content -LiteralPath $manifest -Raw -Encoding UTF8
            if ($raw -match '(?i)"(id|name|pack_id)"\s*:\s*"[^"]*ryo') {
                $result.Present = $true
                $result.Source = 'pack'
                $result.Detail = $dir.Name
                return $result
            }
        }
    }
    return $result
}

# ---- 安装前检查 -----------------------------------------------------------
if (-not (Test-Path -LiteralPath (Join-Path $script:PackSrc 'mod.json'))) {
    Fail ('安装源缺失：' + $script:PackSrc)
}
$required = @(
    'data\support_catalog.json',
    'data\artillery.json',
    'data\aircraft.json',
    'data\uavs.json',
    'data\elite_infantry_attachments.json',
    'maps\ru_firepower_range.json'
)
foreach ($relative in $required) {
    if (-not (Test-Path -LiteralPath (Join-Path $script:PackSrc $relative))) {
        Fail ('安装源不完整，缺少：' + $relative)
    }
}

if ([string]::IsNullOrWhiteSpace($UserDataDir)) {
    $UserDataDir = Find-UserDataDir
}
if ([string]::IsNullOrWhiteSpace($UserDataDir) -or -not (Test-Path -LiteralPath $UserDataDir)) {
    Fail '没有找到《Steel Wolverines》的用户数据目录。请先启动一次游戏再运行；或用 -UserDataDir "<完整路径>" 指定。'
}
if (-not (Test-Path -LiteralPath (Join-Path $UserDataDir 'campaign_save.json'))) {
    Fail ('这不是《Steel Wolverines》的用户数据目录（缺少 campaign_save.json）：' + $UserDataDir)
}

$modsRoot  = Join-Path $UserDataDir 'mods'
$packDir   = Join-Path $modsRoot $script:PackId
$backupDir = Join-Path $UserDataDir 'UndertowFirepowerBackup'
$statePath = Join-Path $backupDir 'state.json'
try { $Host.UI.RawUI.WindowTitle = "西线暗潮 · 俄军场外支援扩展 v$Version —— 安装" } catch { }
Write-Host ''
Write-Host "  《西线暗潮》俄军场外支援扩展 v$Version"
Write-Host '  正在安装，请稍候……'
Write-Host ''
if ($DryRun) { Write-Host '  （预演模式：只检查，不写入任何文件）' }

$stamp     = Get-Date -Format 'yyyyMMdd_HHmmss'

Write-Log ('游戏用户数据目录：' + $UserDataDir)
Write-Log ('安装目标目录    ：' + $packDir)

$existingState = $null
if (Test-Path -LiteralPath $statePath) {
    try { $existingState = Get-Content -LiteralPath $statePath -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $existingState = $null }
}

if (Test-Path -LiteralPath $packDir) {
    if ($null -eq $existingState -and -not $Force) {
        Fail ('已存在同名文件夹 "' + $script:PackId + '"，但它不是本安装器装的：' + $packDir + '。请先移走，或加 -Force 强制覆盖。')
    }
    Write-Log '检测到旧版本安装，升级前会先做快照。' 'WARN'
}

$ryo = Get-RyoState -UserRoot $UserDataDir
if ($ryo.Present) {
    Write-Log ('检测到 Cpt-Ryo 中文包（' + $ryo.Source + '：' + $ryo.Detail + '）。语言模式：增量（只装本 DLC 词条）。')
} else {
    Write-Log '未检测到 Cpt-Ryo 中文包。语言模式：完整（合并词库 + Noto 字体）。'
}

# ---- 语言文件准备 ---------------------------------------------------------
$localePlan = [ordered]@{ Enabled = $false; Mode = 'none'; PoText = ''; Fonts = @() }
if (-not $NoLocale) {
    $dlcPo = Join-Path $script:RootDir 'docs\locale\zh_dlc.po'
    if (-not (Test-Path -LiteralPath $dlcPo)) {
        Write-Log ('缺少本 DLC 语言文件，跳过语言安装：' + $dlcPo) 'WARN'
    } else {
        $dlcLines = @(Get-Content -LiteralPath $dlcPo -Encoding UTF8)
        $cursor = 0
        while ($cursor -lt $dlcLines.Count -and $dlcLines[$cursor].Trim() -ne '') { $cursor++ }
        # 保留 PO 头部（Content-Type / Language: zh）：增量模式也必须是合法 PO，
        # 否则 mods\<id>\locale\zh.po 解析失败、中文不生效。
        $dlcHeader = ''
        if ($cursor -gt 0) { $dlcHeader = (($dlcLines[0..($cursor - 1)]) -join "`r`n") }
        $dlcEntries = ($dlcLines[$cursor..($dlcLines.Count - 1)] -join "`r`n").Trim()
        $dlcFull = ($dlcHeader + "`r`n`r`n" + $dlcEntries).Trim()
        if ($ryo.Present) {
            $localePlan.Enabled = $true
            $localePlan.Mode = 'incremental'
            $localePlan.PoText = $dlcFull
        } else {
            $basePo = Join-Path $script:RootDir 'locale_base\zh_base.po'
            if (Test-Path -LiteralPath $basePo) {
                $baseText = [System.IO.File]::ReadAllText($basePo, [System.Text.Encoding]::UTF8)
                $localePlan.Enabled = $true
                $localePlan.Mode = 'full'
                $localePlan.PoText = $baseText.TrimEnd() + "`r`n`r`n" + $dlcEntries
                $localePlan.Fonts = @(
                    @{ Source = (Join-Path $script:RootDir 'locale_base\zh.ttf'); Name = 'zh.ttf' },
                    @{ Source = (Join-Path $script:RootDir 'locale_base\zh-bold.ttf'); Name = 'zh-bold.ttf' }
                )
            } else {
                $localePlan.Enabled = $true
                $localePlan.Mode = 'incremental'
                $localePlan.PoText = $dlcFull
                Write-Log '安装包内没有合并词库，只安装 DLC 词条。' 'WARN'
            }
        }
    }
}

if ($DryRun) {
    Write-Log '预演模式：没有写入任何文件。'
    Write-Log ('将安装版本 ' + $Version + ' 到 ' + $packDir)
    Write-Log ('将写入语言目录，模式：' + $localePlan.Mode)
    exit 0
}

# ---- 暂存复制 -------------------------------------------------------------
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
$stageDir = Join-Path $backupDir ('stage_' + $stamp)
if (Test-Path -LiteralPath $stageDir) { Remove-Item -LiteralPath $stageDir -Recurse -Force }

Write-Log '正在复制 mod 文件……'
$null = & robocopy $script:PackSrc $stageDir /E /NFL /NDL /NJH /NJS /NP /R:1 /W:1
if ($LASTEXITCODE -ge 8) {
    Fail ('复制失败（robocopy 返回 ' + $LASTEXITCODE + '）。')
}

if ($localePlan.Enabled) {
    $localeDir = Join-Path $stageDir 'locale'
    New-Item -ItemType Directory -Force -Path $localeDir | Out-Null
    $poPath = Join-Path $localeDir 'zh.po'
    [System.IO.File]::WriteAllText($poPath, $localePlan.PoText, (New-Object System.Text.UTF8Encoding($false)))
    Write-Log ('已写入语言文件：' + $poPath + '（' + $localePlan.Mode + '）')
    foreach ($font in $localePlan.Fonts) {
        if (Test-Path -LiteralPath $font.Source) {
            Copy-Item -LiteralPath $font.Source -Destination (Join-Path $localeDir $font.Name) -Force
            Write-Log ('已安装字体：' + $font.Name)
        } else {
            Write-Log ('安装包里缺少字体：' + $font.Source) 'WARN'
        }
    }
}

# ---- 替换就位 -------------------------------------------------------------
New-Item -ItemType Directory -Force -Path $modsRoot | Out-Null
$prevSnapshot = ''
if (Test-Path -LiteralPath $packDir) {
    $prevSnapshot = 'prev_' + $stamp
    $prevPath = Join-Path $backupDir $prevSnapshot
    Write-Log '正在为旧版本做快照……'
    $null = & robocopy $packDir $prevPath /E /NFL /NDL /NJH /NJS /NP /R:1 /W:1
    if ($LASTEXITCODE -ge 8) { Fail ('旧版本快照失败。') }
    Remove-Item -LiteralPath $packDir -Recurse -Force
}

$moved = $false
for ($attempt = 1; $attempt -le 5 -and -not $moved; $attempt++) {
    try {
        Move-Item -LiteralPath $stageDir -Destination $packDir -Force
        $moved = $true
    } catch {
        Start-Sleep -Milliseconds 300
    }
}
if (-not $moved) { Fail ('无法把暂存的 mod 移动到目标位置：' + $packDir) }

# ---- 场景（测试靶场）条目 --------------------------------------------------
# The vanilla TRAINING RANGE entry is a fixed tutorial scenario, so a mod map can
# only be reached through the SCENARIOS board, which scans user://scenarios.
# The range scenario lives inside the pack and is copied to that folder here.
$scenarioTargets = @{}
$scenarioSrc = Join-Path $packDir 'scenarios\firepower_test_range.scenario.json'
if (Test-Path -LiteralPath $scenarioSrc) {
    $scenariosDir = Join-Path $UserDataDir 'scenarios'
    New-Item -ItemType Directory -Force -Path $scenariosDir | Out-Null
    $scenarioName = 'firepower_test_range.scenario.json'
    $scenarioTarget = Join-Path $scenariosDir $scenarioName
    if (Test-Path -LiteralPath $scenarioTarget) {
        $scenarioBackupDir = Join-Path $backupDir ('scenario_prev_' + $stamp)
        New-Item -ItemType Directory -Force -Path $scenarioBackupDir | Out-Null
        Move-Item -LiteralPath $scenarioTarget -Destination (Join-Path $scenarioBackupDir $scenarioName) -Force
        Write-Log ('已备份原有的场景文件：' + $scenarioName)
    }
    Copy-Item -LiteralPath $scenarioSrc -Destination $scenarioTarget -Force
    $scenarioTargets[$scenarioName] = $scenarioName
    Write-Log ('已把测试靶场放进【想定】列表：' + $scenarioTarget)
} else {
    Write-Log ('安装包里缺少靶场场景，跳过此步：' + $scenarioSrc) 'WARN'
}

# ---- 安装记录 -------------------------------------------------------------
$files = @{}
foreach ($file in @(Get-ChildItem -LiteralPath $packDir -Recurse -File)) {
    $relative = $file.FullName.Substring($packDir.Length + 1).Replace('\', '/')
    $files[$relative] = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLower()
}
$state = [ordered]@{
    pack_id        = $script:PackId
    version        = $Version
    installed_at   = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ss')
    user_data_dir  = $UserDataDir
    pack_dir       = $packDir
    locale_mode    = $localePlan.Mode
    ryo_present    = [bool]$ryo.Present
    ryo_source     = [string]$ryo.Source
    previous       = $prevSnapshot
    scenario_files = @($scenarioTargets.Keys)
    scenario_backup_dir = ('scenario_prev_' + $stamp)
    file_count     = $files.Count
    files          = $files
}
$state | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $statePath -Encoding UTF8

if ($prevSnapshot -ne '') { Remove-Item -LiteralPath (Join-Path $backupDir ('stage_' + $stamp)) -Recurse -Force -ErrorAction SilentlyContinue }

Write-Log ('安装完成：' + $script:PackId + ' v' + $Version + '（共 ' + $files.Count + ' 个文件）。')
Write-Log ('安装记录：' + $statePath)
Write-Log '现在可以启动游戏，进入【战斗编组】或遭遇战界面，俄军支援列表里就能看到新增装备。'

# ---- 完成页推荐弹窗（包装层，可选；任何异常都不影响安装结果） -------------
if (-not $DryRun -and -not $NoPromo -and -not $Quiet) {
    try {
        $promo = Read-PromoConfig
        if ($null -ne $promo) {
            if ((Test-PromoTargetInstalled $promo.Config $UserDataDir) -and $PromoPreviewSeconds -le 0) {
                Write-Log '检测到已安装同作者的另一作品，跳过推荐弹窗。'
            } else {
                Write-Log '显示同作者作品推荐弹窗。'
                Show-CrossPromoDialog -Promo $promo -AutoCloseSeconds $PromoPreviewSeconds -ShotPath $PromoScreenshot
            }
        }
    } catch {
        Write-Log ('推荐弹窗异常，已忽略，不影响安装结果：' + $_.Exception.Message) 'WARN'
        if ($_.ScriptStackTrace) { Write-Log ('弹窗堆栈：' + ($_.ScriptStackTrace -replace "`r?`n", ' | ')) 'WARN' }
    }
}

$logPath = Join-Path $backupDir ('install_' + $stamp + '.log')
$script:LogLines | Set-Content -LiteralPath $logPath -Encoding UTF8
if (-not $Quiet) {
    Write-Host ''
    Write-Host '完成。按回车键关闭窗口……'
    [void](Read-Host)
}
exit 0
