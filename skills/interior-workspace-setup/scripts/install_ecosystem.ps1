<#
.SYNOPSIS
  Autonomous Windows Ecosystem Bootstrapper for Interior Design Pipeline.
  Installs & configures Blender 4.5 LTS (portable, no admin required!), FFmpeg,
  Python packages, folder architecture on the drive with the most free space,
  User PATH, optional Team VDS Proxy, and writes ~/.agents/interior_workspace_config.json.
#>
param(
    [string]$InstallRoot = "",
    [string]$ProxyUrl = "",
    [string]$UserToken = "",
    [switch]$NonInteractive,
    [switch]$SkipBlender,
    [switch]$SkipFFmpeg
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

Write-Host ""
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "  Interior Design Ecosystem — Autonomous Windows Setup" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan

# 1. Pick optimal drive with maximum free space (protects tight C: drives!)
if (-not $InstallRoot) {
    $bestDrive = Get-PSDrive -PSProvider FileSystem |
        Where-Object { $_.Free -gt 0 -and $_.Root -match '^[A-Z]:\\$' } |
        Sort-Object Free -Descending |
        Select-Object -First 1
    $InstallRoot = Join-Path $bestDrive.Root "InteriorEcosystem"
    Write-Host ("[1/6] Selected best drive: {0} ({1:N1} GB free) -> {2}" -f $bestDrive.Root, ($bestDrive.Free / 1GB), $InstallRoot) -ForegroundColor Yellow
} else {
    Write-Host "[1/6] Using requested InstallRoot: $InstallRoot" -ForegroundColor Yellow
}

$Dirs = @(
    $InstallRoot,
    (Join-Path $InstallRoot "01_Projects"),
    (Join-Path $InstallRoot "02_Blender_Renders"),
    (Join-Path $InstallRoot "03_Client_Exports"),
    (Join-Path $InstallRoot "tmp")
)
foreach ($d in $Dirs) {
    New-Item -ItemType Directory -Path $d -Force | Out-Null
}
$TmpDir = Join-Path $InstallRoot "tmp"

function Add-ToUserPath([string]$DirPath) {
    if (-not (Test-Path $DirPath)) { return }
    $cur = [Environment]::GetEnvironmentVariable("Path", "User")
    if (-not $cur) { $cur = "" }
    $parts = $cur.Split(";") | Where-Object { $_ -ne "" }
    if ($parts -notcontains $DirPath) {
        $newPath = ($parts + $DirPath) -join ";"
        [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
        if ($env:Path -notlike "*$DirPath*") {
            $env:Path = "$DirPath;$env:Path"
        }
        Write-Host "  Added to User PATH: $DirPath" -ForegroundColor Green
    }
}

# 2. Locate or autonomously install Blender 4.5 LTS (Portable ZIP -> zero admin rights needed!)
Write-Host "[2/6] Checking Blender 4.5 LTS ..." -ForegroundColor Yellow
$BlenderExe = ""
$cmdB = Get-Command blender -ErrorAction SilentlyContinue
if ($cmdB) { $BlenderExe = $cmdB.Source }
if (-not $BlenderExe) {
    $searchCands = @(
        (Join-Path $InstallRoot "Blender4.5\blender.exe"),
        "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe",
        "D:\blender.exe"
    )
    foreach ($c in $searchCands) {
        if (Test-Path $c) { $BlenderExe = $c; break }
    }
}

if (-not $BlenderExe -and -not $SkipBlender) {
    Write-Host "  Blender 4.5 LTS not found. Resolving latest official Blender 4.5 LTS portable ZIP ..." -ForegroundColor Cyan
    $relIndex = "https://download.blender.org/release/Blender4.5/"
    $html = (Invoke-WebRequest -Uri $relIndex -UseBasicParsing).Content
    $matches = [regex]::Matches($html, 'blender-4\.5\.\d+-windows-x64\.zip') | ForEach-Object { $_.Value } | Sort-Object -Unique
    $latestZip = $matches | Select-Object -Last 1
    if (-not $latestZip) {
        throw "Could not resolve Blender 4.5 LTS ZIP filename from $relIndex"
    }
    $dlUrl = "$relIndex$latestZip"
    $zipPath = Join-Path $TmpDir $latestZip
    Write-Host "  Downloading $dlUrl (~380 MB) ..." -ForegroundColor Cyan
    Invoke-WebRequest -Uri $dlUrl -OutFile $zipPath -UseBasicParsing

    $extractTmp = Join-Path $TmpDir "blender_extract"
    if (Test-Path $extractTmp) { Remove-Item -Recurse -Force $extractTmp }
    Write-Host "  Extracting Blender 4.5 LTS ..." -ForegroundColor Cyan
    Expand-Archive -Path $zipPath -DestinationPath $extractTmp -Force
    $innerDir = Get-ChildItem -Path $extractTmp -Directory | Select-Object -First 1
    $targetDir = Join-Path $InstallRoot "Blender4.5"
    if (Test-Path $targetDir) { Remove-Item -Recurse -Force $targetDir }
    Move-Item -Path $innerDir.FullName -Destination $targetDir
    Remove-Item -Force -ErrorAction SilentlyContinue $zipPath
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $extractTmp
    $BlenderExe = Join-Path $targetDir "blender.exe"
    Add-ToUserPath $targetDir
    Write-Host "  Blender 4.5 LTS installed: $BlenderExe" -ForegroundColor Green
} elseif ($BlenderExe) {
    Write-Host "  Found existing Blender: $BlenderExe" -ForegroundColor Green
    Add-ToUserPath (Split-Path $BlenderExe -Parent)
}

# 3. Locate or autonomously install FFmpeg (Portable gyan.dev essentials ZIP!)
Write-Host "[3/6] Checking FFmpeg ..." -ForegroundColor Yellow
$FFmpegExe = ""
$cmdF = Get-Command ffmpeg -ErrorAction SilentlyContinue
if ($cmdF) { $FFmpegExe = $cmdF.Source }
if (-not $FFmpegExe) {
    $candF = Join-Path $InstallRoot "ffmpeg\bin\ffmpeg.exe"
    if (Test-Path $candF) { $FFmpegExe = $candF }
}
if (-not $FFmpegExe -and -not $SkipFFmpeg) {
    Write-Host "  FFmpeg not found. Downloading official gyan.dev portable essentials ..." -ForegroundColor Cyan
    $ffUrl = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
    $ffZip = Join-Path $TmpDir "ffmpeg-release-essentials.zip"
    Invoke-WebRequest -Uri $ffUrl -OutFile $ffZip -UseBasicParsing
    $ffExt = Join-Path $TmpDir "ffmpeg_extract"
    if (Test-Path $ffExt) { Remove-Item -Recurse -Force $ffExt }
    Expand-Archive -Path $ffZip -DestinationPath $ffExt -Force
    $innerF = Get-ChildItem -Path $ffExt -Directory | Select-Object -First 1
    $targetF = Join-Path $InstallRoot "ffmpeg"
    if (Test-Path $targetF) { Remove-Item -Recurse -Force $targetF }
    Move-Item -Path $innerF.FullName -Destination $targetF
    Remove-Item -Force -ErrorAction SilentlyContinue $ffZip
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $ffExt
    $FFmpegExe = Join-Path $targetF "bin\ffmpeg.exe"
    Add-ToUserPath (Join-Path $targetF "bin")
    Write-Host "  FFmpeg installed: $FFmpegExe" -ForegroundColor Green
} elseif ($FFmpegExe) {
    Write-Host "  Found existing FFmpeg: $FFmpegExe" -ForegroundColor Green
}

# 4. Python + required packages
Write-Host "[4/6] Checking Python & installing required packages ..." -ForegroundColor Yellow
$PyCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $PyCmd) {
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if ($winget) {
        Write-Host "  Python missing. Installing Python 3.12 via winget ..." -ForegroundColor Cyan
        & winget install --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements
        $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
        $PyCmd = Get-Command python -ErrorAction SilentlyContinue
    }
}
$PythonExe = if ($PyCmd) { $PyCmd.Source } else { "" }
if ($PythonExe) {
    & $PythonExe -m pip install --upgrade --quiet pillow pymupdf opencv-python numpy requests
    Write-Host "  Python packages ready ($PythonExe)." -ForegroundColor Green
} else {
    Write-Host "  WARNING: Python 3.10+ not found. Please install Python 3.12 and re-run." -ForegroundColor DarkYellow
}

# 5. Optional Team VDS Proxy connection
Write-Host "[5/6] Configuring optional Team MiniMax-H3 VDS Proxy ..." -ForegroundColor Yellow
if (-not $NonInteractive -and -not $ProxyUrl) {
    $ProxyUrl = Read-Host "INTERIOR_PROXY_URL (press Enter to skip)"
    if ($ProxyUrl.Trim() -ne "") {
        $UserToken = Read-Host "INTERIOR_USER_TOKEN (personal token from admin)"
    }
}
if ($ProxyUrl.Trim() -ne "" -and $UserToken.Trim() -ne "") {
    $ProxyUrl = $ProxyUrl.Trim().TrimEnd("/")
    $UserToken = $UserToken.Trim()
    [Environment]::SetEnvironmentVariable("INTERIOR_PROXY_URL", $ProxyUrl, "User")
    [Environment]::SetEnvironmentVariable("INTERIOR_USER_TOKEN", $UserToken, "User")
    $env:INTERIOR_PROXY_URL = $ProxyUrl
    $env:INTERIOR_USER_TOKEN = $UserToken
    Write-Host "  Saved VDS Proxy credentials to User environment." -ForegroundColor Green
}

# 6. Write persistent ~/.agents/interior_workspace_config.json
Write-Host "[6/6] Writing ~/.agents/interior_workspace_config.json ..." -ForegroundColor Yellow
$OidnDir = ""
if ($BlenderExe) {
    $candO = Join-Path (Split-Path $BlenderExe -Parent) "blender.shared"
    if (Test-Path $candO) { $OidnDir = $candO }
}
$CfgPath = Join-Path $env:USERPROFILE ".agents\interior_workspace_config.json"
New-Item -ItemType Directory -Path (Split-Path $CfgPath -Parent) -Force | Out-Null
$CfgObj = [ordered]@{
    workspace_root = $InstallRoot
    projects_dir   = (Join-Path $InstallRoot "01_Projects")
    renders_dir    = (Join-Path $InstallRoot "02_Blender_Renders")
    exports_dir    = (Join-Path $InstallRoot "03_Client_Exports")
    temp_dir       = $TmpDir
    blender_exe    = $BlenderExe
    oidn_dir       = $OidnDir
    ffmpeg_exe     = $FFmpegExe
    python_exe     = $PythonExe
    proxy_url      = $ProxyUrl
    user_token     = $UserToken
}
$CfgObj | ConvertTo-Json -Depth 4 | Set-Content -Path $CfgPath -Encoding UTF8
Write-Host "  Saved workspace config: $CfgPath" -ForegroundColor Green
Write-Host ""
Write-Host "ECOSYSTEM_SETUP_COMPLETE! Next: run smoke_test_ecosystem.py to verify all 4 stages." -ForegroundColor Green
