<#
.SYNOPSIS
  gis-map-studio 一键环境安装（Windows）：装 QGIS LTR → 写环境配置 → 体检 → 可选装 MCP 后端。

.DESCRIPTION
  设计目标：别人把本 skill 放进 agent 的 skills 目录后，跑这一条命令就能出图，
  不需要手工改脚本里的 D:\QGIS、不需要手工配 PATH。

  做的事：
    1. 探测本机已有 QGIS（qgis_env.py）：有就跳过下载
    2. 没有就解析 https://download.qgis.org/downloads/ 上最新的 LTR MSI，校验 sha256 后静默安装
    3. 把探测到的 QGIS 根目录写进 config/env.local.json
    4. 缺中文字体时下载 Noto Sans/Serif SC（OFL）
    5. 跑 scripts/doctor.py 体检
    6. -WithMcp 时创建独立 venv 并装 qgis-mcp（GPL-2.0，上游项目）+ pure-python 后端依赖

.PARAMETER Prefix
  目标安装目录。不填则用 MSI 默认目录（装完按实际探测结果回写配置）。

.PARAMETER WithMcp
  同时准备 MCP 后端：mv venv + pip install qgis-mcp / mcp / geopandas …

.PARAMETER DryRun
  只打印计划，不下载不安装。

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File install\install_windows.ps1
  powershell -ExecutionPolicy Bypass -File install\install_windows.ps1 -WithMcp
#>
[CmdletBinding()]
param(
    [string]$Prefix = "",
    [switch]$WithMcp,
    [switch]$SkipQgis,
    [switch]$SkipFonts,
    [switch]$DryRun,
    [string]$MsiUrl = ""
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}

$Skill = Split-Path -Parent $PSScriptRoot
$Log = Join-Path $env:TEMP "gis-map-studio-install.log"
$IndexUrl = "https://download.qgis.org/downloads/"
$script:Step = 0

function Say($msg, $color = "Cyan") { Write-Host ("[{0}] {1}" -f (++$script:Step), $msg) -ForegroundColor $color }
function Note($msg) { Write-Host ("      " + $msg) -ForegroundColor DarkGray }
function Fail($msg) { Write-Host ("[X] " + $msg) -ForegroundColor Red; exit 1 }
function IsAdmin { $id = [Security.Principal.WindowsIdentity]::GetCurrent(); (New-Object Security.Principal.WindowsPrincipal $id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) }

function Get-QgisInfo {
    $py = Join-Path $Skill "scripts\qgis_env.py"
    # 用任意 python 都可能没有；优先用已探测到的 QGIS python，其次 py/path 上的 python
    $cands = @()
    $probe = & cmd /c "where python 2>nul"
    if ($probe) { $cands += ($probe -split "`r?`n")[0].Trim() }
    $probe = & cmd /c "py -3 -c ""import sys;print(sys.executable)"" 2>nul"
    if ($probe) { $cands += $probe.Trim() }
    foreach ($c in $cands) {
        try {
            $json = & $c $py --json 2>$null
            if ($LASTEXITCODE -eq 0 -and $json) { return ($json | ConvertFrom-Json) }
        } catch {}
    }
    # 退回纯文件系统探测
    foreach ($p in @($env:GIS_QGIS_PREFIX, "C:\OSGeo4W", "D:\QGIS", "C:\QGIS") + (Get-ChildItem "C:\Program Files" -Filter "QGIS*" -Directory -ErrorAction SilentlyContinue | ForEach-Object FullName)) {
        if ($p -and (Test-Path (Join-Path $p "apps"))) {
            return [pscustomobject]@{ ok = $true; prefix = $p; python = $null; source = "filesystem" }
        }
    }
    return [pscustomobject]@{ ok = $false }
}

function Resolve-LatestMsi {
    if ($MsiUrl) { return $MsiUrl }
    Say "查询 QGIS 最新 LTR 安装包"
    $html = (Invoke-WebRequest -Uri $IndexUrl -UseBasicParsing -TimeoutSec 60).Content
    # 只取 Qt5 的 LTR 包（QGIS-OSGeo4W-x.y.z-n.msi），排除 QGISQT6- 前缀
    $ms = [regex]::Matches($html, '(?<![A-Za-z])QGIS-OSGeo4W-(\d+\.\d+\.\d+)-(\d+)\.msi')
    if ($ms.Count -eq 0) { Fail "没在 $IndexUrl 找到 MSI；请用 -MsiUrl 指定下载地址" }
    $best = $ms | Sort-Object { [version]($_.Groups[1].Value) } | Select-Object -Last 1
    $rel = $best.Value
    Note ("最新 LTR：" + $rel)
    return ($IndexUrl + $rel)
}

function Download-File($url, $dst) {
    Say ("下载 " + $url)
    Note ("→ " + $dst)
    $dir = Split-Path -Parent $dst
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    $bits = Get-Command Start-BitsTransfer -ErrorAction SilentlyContinue
    if ($bits) {
        try { Start-BitsTransfer -Source $url -Destination $dst -Description "QGIS LTR" ; return } catch { Note "BITS 失败，改用 HTTP 直下" }
    }
    $wc = New-Object System.Net.WebClient
    $wc.DownloadFile($url, $dst)
}

function Verify-Sha($file, $url) {
    try {
        $sumUrl = $url + ".sha256sum"
        $txt = (Invoke-WebRequest -Uri $sumUrl -UseBasicParsing -TimeoutSec 30).Content
        $expect = ($txt -split '\s+')[0].Trim().ToLower()
        $actual = (Get-FileHash -Path $file -Algorithm SHA256).Hash.ToLower()
        if ($expect -and $actual -ne $expect) { Fail "sha256 不符：期望 $expect 实际 $actual（包可能损坏，删掉重下）" }
        Note "sha256 校验通过"
    } catch {
        Note "跳过 sha256（校验文件不可取）"
    }
}

function Install-Msi($msi, $target) {
    if (-not (IsAdmin)) {
        Say "需要管理员权限安装 QGIS" "Yellow"
        Note "将弹出 UAC；同意后继续。若不方便，可手动装好 QGIS 再重跑本脚本（会自动跳过下载）"
        if ($DryRun) { Note "(DryRun：跳过提权)"; return }
        $argline = "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
        foreach ($kv in $PSBoundParameters.GetEnumerator()) {
            if ($kv.Key -in @("DryRun")) { continue }
            if ($kv.Value -is [switch]) { if ($kv.Value.IsPresent) { $argline += " -$($kv.Key)" } }
            else { $argline += " -$($kv.Key) `"$($kv.Value)`"" }
        }
        Start-Process powershell -Verb RunAs -ArgumentList $argline
        Write-Host "已在提权窗口继续，本窗口结束。" -ForegroundColor Yellow
        exit 0
    }
    Say "静默安装 QGIS（1.3 GB 左右，5–15 分钟，别关窗口）"
    $msiArgs = @("/i", "`"$msi`"", "/qn", "/norestart", "/l*v", "`"$Log`"")
    if ($target) { $msiArgs += "INSTALLDIR=`"$target`"" }
    $p = Start-Process msiexec.exe -ArgumentList $msiArgs -Wait -PassThru
    if ($p.ExitCode -ne 0 -and $p.ExitCode -ne 3010) { Fail "msiexec 退出码 $($p.ExitCode)，日志：$Log" }
    Note "msiexec 退出码 $($p.ExitCode)（3010=需重启，可忽略）"
}

function Write-EnvConfig($qgis) {
    $py = $qgis.python
    if (-not $py) {
        $py = (Get-ChildItem (Join-Path $qgis.prefix "apps") -Directory -Filter "Python3*" -ErrorAction SilentlyContinue |
               Sort-Object Name | Select-Object -Last 1)
        if ($py) { $py = Join-Path $py.FullName "python.exe" }
    }
    Say "写入 config\env.local.json"
    $cfg = [ordered]@{ qgis_prefix = $qgis.prefix; qgis_python = $py; _note = "本机路径，勿提交；由 install_windows.ps1 生成" }
    $dst = Join-Path $Skill "config\env.local.json"
    # 不能 Out-File -Encoding utf8：PS 5.1 会加 BOM，json 解析器会报 unexpected token
    [IO.File]::WriteAllText($dst, ($cfg | ConvertTo-Json -Depth 4), (New-Object Text.UTF8Encoding($false)))
    Note $dst
    return $py
}

function Test-Env($py) {
    Say "环境体检"
    $doc = Join-Path $Skill "scripts\doctor.py"
    & $py $doc
    if ($LASTEXITCODE -eq 2) { Fail "体检未通过（见上），先按 ↳ 修复提示处理" }
    Note "体检通过（退出码 $LASTEXITCODE，3=仅告警）"
}

function Install-Fonts($py) {
    if ($SkipFonts) { return }
    Say "检查中文字体"
    $f = Join-Path $Skill "scripts\fonts.py"
    $out = & $py $f --json 2>$null
    $cjk = $true
    try { $cjk = ($out | ConvertFrom-Json).cjk_ok } catch {}
    if ($cjk) { Note "已有机上中文字体，跳过"; return }
    Note "机上没有中文字体，下载 Noto Sans/Serif SC（OFL，约 18 MB）"
    & $py $f --fetch
}

function Install-Mcp($py) {
    Say "准备 MCP 后端"
    $venv = Join-Path $env:LOCALAPPDATA "gis-map-studio\venv-mcp"
    $vpy = Join-Path $venv "Scripts\python.exe"
    if (-not (Test-Path $vpy)) {
        Note "创建独立 venv：$venv"
        & $py -m venv $venv
        if ($LASTEXITCODE -ne 0) { Fail "创建 venv 失败（QGIS python 可能缺 ensurepip）；可改用 uv：uv venv --python `"$py`" `"$venv`"" }
    }
    Note "安装 pure-python 后端依赖（mcp / geopandas / pyproj / shapely）"
    & $vpy -m pip install --disable-pip-version-check -q --upgrade pip
    & $vpy -m pip install --disable-pip-version-check -q "mcp[cli]" geopandas pyproj shapely
    if ($LASTEXITCODE -ne 0) { Note "依赖安装有失败项，pure-python 后端可能不可用" }
    Note "安装 qgis-mcp（GPL-2.0 上游项目，独立安装，不随本仓库分发）"
    & $vpy -m pip install --disable-pip-version-check -q qgis-mcp
    if ($LASTEXITCODE -ne 0) { Note "qgis-mcp 安装失败；可手动：$vpy -m pip install qgis-mcp" }

    Say "把 QGIS 插件装进 QGIS（可选，qgis 后端需要）"
    $pluginOk = $false
    foreach ($cand in @("qgis-mcp-install", "qgis_mcp_install")) {
        $exe = Join-Path $venv "Scripts\$cand.exe"
        if (Test-Path $exe) {
            & $exe --profile default --non-interactive
            $pluginOk = ($LASTEXITCODE -eq 0)
            break
        }
    }
    if (-not $pluginOk) {
        & $vpy -c "import qgis_mcp.install" 2>$null
        if ($LASTEXITCODE -eq 0) { & $vpy -m qgis_mcp.install --profile default --non-interactive; $pluginOk = ($LASTEXITCODE -eq 0) }
    }
    if (-not $pluginOk) {
        Note "自动装插件未成功 —— 在 QGIS 里手动：插件 → 管理并安装插件 → 搜索 qgis_mcp_plugin → 启用"
    }
    Say "后端状态"
    & $py (Join-Path $Skill "scripts\backends.py")
}

# ------------------------------------------------------------------ main
Write-Host ""
Write-Host " gis-map-studio · Windows 环境安装" -ForegroundColor White
Write-Host " skill: $Skill" -ForegroundColor DarkGray
if ($DryRun) { Write-Host " 模式: DRY RUN（只打印计划）" -ForegroundColor Yellow }
Write-Host ""

$qgis = Get-QgisInfo
if ($qgis.ok) {
    Say "已检测到 QGIS：$($qgis.prefix)（来源 $($qgis.source)）"
    Note "跳过下载与安装"
} elseif ($SkipQgis) {
    Say "未检测到 QGIS，但指定了 -SkipQgis" "Yellow"
    Note "只做字体/体检；地形与线路执行器会不可用"
} else {
    if (-not (IsAdmin)) {
        Say "当前非管理员：下载照常，安装阶段会请求提权" "Yellow"
    }
    $url = Resolve-LatestMsi
    $msi = Join-Path $env:TEMP (Split-Path -Leaf $url)
    if ($DryRun) {
        $dir = ""
        if ($Prefix) { $dir = " INSTALLDIR=$Prefix" }
        Say "DRY RUN 计划"
        Note "1) 下载 $url -> $msi"
        Note "2) 校验 sha256"
        Note ("3) msiexec /i " + $msi + " /qn" + $dir)
        Note "4) 探测安装位置并写 config\env.local.json"
        Note "5) doctor.py 体检"
        if ($WithMcp) { Note "6) 创建 venv 并装 mcp 依赖 + qgis-mcp" }
        exit 0
    }
    if (-not (Test-Path $msi)) { Download-File $url $msi } else { Note "已有安装包，复用：$msi" }
    Verify-Sha $msi $url
    Install-Msi $msi $Prefix
    $qgis = Get-QgisInfo
    if (-not $qgis.ok) { Fail "装完仍未探测到 QGIS。手动指定：python scripts\qgis_env.py --prefix <QGIS根目录> --write" }
    Say "安装后探测：$($qgis.prefix)" "Green"
}

if (-not $qgis.ok) {
    Write-Host ""
    Write-Host "环境未就绪：请先安装 QGIS LTR（https://qgis.org/download/），再重跑本脚本。" -ForegroundColor Yellow
    exit 2
}

$py = Write-EnvConfig $qgis
if (-not $py -or -not (Test-Path $py)) { Fail "找不到 QGIS 自带 python，检查 $($qgis.prefix)\apps\Python3*\python.exe" }
Note "QGIS python：$py"
Install-Fonts $py
Test-Env $py
if ($WithMcp) { Install-Mcp $py }

Write-Host ""
Write-Host " 完成。下一步：" -ForegroundColor Green
Write-Host "   出图   $py scripts\qgis_terrain.py build --cfg config\terrain_xxx.json" -ForegroundColor Gray
Write-Host "   体检   $py scripts\doctor.py" -ForegroundColor Gray
Write-Host "   后端   $py scripts\backends.py" -ForegroundColor Gray
Write-Host ""
