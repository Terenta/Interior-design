<#
.SYNOPSIS
  Autonomous Windows Ecosystem Bootstrapper for Interior Design Pipeline.
  - Picks drive with maximum free space (protects tight C: drives)
  - Installs Blender 4.5 LTS (portable, numeric version sorting, no admin required) & verifies launch
  - Installs FFmpeg (portable) & verifies launch
  - Creates isolated Python venv (<InstallRoot>\venv), verifies Python >= 3.10, pip exit code, pip check & real imports
  - Stores optional VDS Proxy token ONLY in User Environment (Read-Host -AsSecureString; never duplicated in plaintext JSON)
  - Writes UTF-8 WITHOUT BOM to ~/.agents/interior_workspace_config.json including gpu_backend & recommended_blender_mode
#>
param(
    [string]$InstallRoot = "",
    [string]$ProxyUrl = "",
    [string]$UserToken = "",
    [switch]$NonInteractive,
    [switch]$SkipBlender,
    [switch]$SkipFFmpeg,
    [switch]$UseSystemPython,
    [switch]$NoPathModify
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Write-Utf8NoBom([string]$Path, [string]$Text) {
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($Path, $Text, $utf8NoBom)
}

function Add-ToUserPath([string]$DirPath) {
    if ($NoPathModify -or -not (Test-Path $DirPath)) { return }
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

Write-Host ""
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "  Interior Design Ecosystem — Autonomous Windows Setup" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan

# 1. Pick optimal drive with maximum free space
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
$env:TEMP = $TmpDir
$env:TMP  = $TmpDir
$env:PIP_CACHE_DIR = Join-Path $TmpDir "pip_cache"

# 2. Locate or autonomously install Blender 4.5 LTS (numeric version sort!)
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
    $latestZip = [regex]::Matches($html, 'blender-(4\.5\.\d+)-windows-x64\.zip') |
        ForEach-Object { [PSCustomObject]@{ File = $_.Value; Ver = [version]$_.Groups[1].Value } } |
        Sort-Object Ver -Unique |
        Select-Object -Last 1 -ExpandProperty File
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
    if (-not $innerDir) { throw "Blender ZIP extraction produced no directory." }
    $targetDir = Join-Path $InstallRoot "Blender4.5"
    if (Test-Path $targetDir) { Remove-Item -Recurse -Force $targetDir }
    Move-Item -Path $innerDir.FullName -Destination $targetDir
    Remove-Item -Force -ErrorAction SilentlyContinue $zipPath
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $extractTmp
    $BlenderExe = Join-Path $targetDir "blender.exe"
    Add-ToUserPath $targetDir
} elseif ($BlenderExe) {
    Write-Host "  Found existing Blender: $BlenderExe" -ForegroundColor Green
    Add-ToUserPath (Split-Path $BlenderExe -Parent)
}

if (-not $SkipBlender) {
    if (-not $BlenderExe -or -not (Test-Path $BlenderExe)) {
        throw "Blender executable missing after installation!"
    }
    $bVerOut = & $BlenderExe --version 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Blender launch check failed (exit $LASTEXITCODE): $bVerOut"
    }
    Write-Host ("  Verified Blender: {0}" -f ($bVerOut | Select-Object -First 1)) -ForegroundColor Green
}

# 3. Locate or autonomously install FFmpeg & verify launch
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
    if (-not $innerF) { throw "FFmpeg ZIP extraction produced no directory." }
    $targetF = Join-Path $InstallRoot "ffmpeg"
    if (Test-Path $targetF) { Remove-Item -Recurse -Force $targetF }
    Move-Item -Path $innerF.FullName -Destination $targetF
    Remove-Item -Force -ErrorAction SilentlyContinue $ffZip
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $ffExt
    $FFmpegExe = Join-Path $targetF "bin\ffmpeg.exe"
    Add-ToUserPath (Join-Path $targetF "bin")
} elseif ($FFmpegExe) {
    Write-Host "  Found existing FFmpeg: $FFmpegExe" -ForegroundColor Green
    Add-ToUserPath (Split-Path $FFmpegExe -Parent)
}

if (-not $SkipFFmpeg) {
    if (-not $FFmpegExe -or -not (Test-Path $FFmpegExe)) {
        throw "FFmpeg executable missing after installation!"
    }
    $ffVerOut = & $FFmpegExe -version 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "FFmpeg launch check failed (exit $LASTEXITCODE): $ffVerOut"
    }
    Write-Host ("  Verified FFmpeg: {0}" -f ($ffVerOut | Select-Object -First 1)) -ForegroundColor Green
}

# 4. Python >= 3.10 + isolated venv + strict exit-code & import verification!
Write-Host "[4/6] Checking Python >= 3.10 & setting up isolated environment ..." -ForegroundColor Yellow
$PyCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $PyCmd) {
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if ($winget) {
        Write-Host "  Python missing. Installing Python 3.12 via winget ..." -ForegroundColor Cyan
        & winget install --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements
        if ($LASTEXITCODE -ne 0) { throw "winget Python install failed with exit code $LASTEXITCODE" }
        $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
        $PyCmd = Get-Command python -ErrorAction SilentlyContinue
    }
}
if (-not $PyCmd) {
    throw "Python 3.10+ not found and could not be auto-installed."
}
$BasePython = $PyCmd.Source
& $BasePython -c "import sys; assert sys.version_info >= (3, 10), f'Need Python >= 3.10, got {sys.version}'"
if ($LASTEXITCODE -ne 0) {
    throw "Base Python at $BasePython is older than 3.10!"
}

$PythonExe = $BasePython
if (-not $UseSystemPython) {
    $VenvDir = Join-Path $InstallRoot "venv"
    $VenvPy  = Join-Path $VenvDir "Scripts\python.exe"
    if (-not (Test-Path $VenvPy)) {
        Write-Host "  Creating isolated virtual environment at $VenvDir ..." -ForegroundColor Cyan
        & $BasePython -m venv $VenvDir
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path $VenvPy)) {
            throw "Failed to create Python venv at $VenvDir (exit $LASTEXITCODE)"
        }
    }
    $PythonExe = $VenvPy
}

$pkgs = @("pillow", "pymupdf", "opencv-python", "numpy", "requests")
Write-Host "  Ensuring required packages in $PythonExe (temp/cache on $TmpDir) ..." -ForegroundColor Cyan
& $PythonExe -m pip install --no-cache-dir --quiet @pkgs
if ($LASTEXITCODE -ne 0) {
    throw "pip install failed with exit code $LASTEXITCODE! Check network/PyPI access."
}
& $PythonExe -m pip check
if ($LASTEXITCODE -ne 0) {
    throw "pip check detected broken dependencies (exit $LASTEXITCODE)!"
}
& $PythonExe -c "import PIL, fitz, cv2, numpy, requests; print('IMPORTS_VERIFIED_OK')"
if ($LASTEXITCODE -ne 0) {
    throw "Python dependency import verification failed (exit $LASTEXITCODE)!"
}
Write-Host "  Python environment & imports verified ($PythonExe)." -ForegroundColor Green

# 5. Optional Team VDS Proxy connection (masked input, token NEVER saved in plaintext JSON!)
Write-Host "[5/6] Configuring optional Team MiniMax-H3 VDS Proxy ..." -ForegroundColor Yellow
if (-not $NonInteractive -and -not $ProxyUrl) {
    $ProxyUrl = Read-Host "INTERIOR_PROXY_URL (press Enter to skip)"
    if ($ProxyUrl.Trim() -ne "") {
        $secTok = Read-Host "INTERIOR_USER_TOKEN (input hidden)" -AsSecureString
        $bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($secTok)
        try { $UserToken = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr) }
        finally { [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
    }
}
$TokenConfigured = $false
if ($ProxyUrl.Trim() -ne "") {
    $ProxyUrl = $ProxyUrl.Trim().TrimEnd("/")
    if (-not $NoPathModify) {
        [Environment]::SetEnvironmentVariable("INTERIOR_PROXY_URL", $ProxyUrl, "User")
    }
    $env:INTERIOR_PROXY_URL = $ProxyUrl
    if ($UserToken.Trim() -ne "") {
        $tok = $UserToken.Trim()
        if (-not $NoPathModify) {
            [Environment]::SetEnvironmentVariable("INTERIOR_USER_TOKEN", $tok, "User")
        }
        $env:INTERIOR_USER_TOKEN = $tok
        $TokenConfigured = $true
        Write-Host "  Saved INTERIOR_PROXY_URL & INTERIOR_USER_TOKEN to User environment (token NOT written to JSON)." -ForegroundColor Green
    }
} elseif ($env:INTERIOR_USER_TOKEN) {
    $TokenConfigured = $true
}

# 6. Detect GPU backend & write UTF-8 (NO BOM!) ~/.agents/interior_workspace_config.json
Write-Host "[6/6] Detecting GPU profile & writing UTF-8 (no BOM) workspace config ..." -ForegroundColor Yellow
$GpuBackend = "CPU"
$GpuCount = 0
$RecMode = "schematic"
try {
    $smi = & nvidia-smi --query-gpu=name --format=csv,noheader 2>$null
    if ($LASTEXITCODE -eq 0 -and $smi) {
        $gpuLines = @($smi | Where-Object { $_.Trim() -ne "" })
        $GpuCount = $gpuLines.Count
        if ($GpuCount -gt 0) {
            $hasRtx = ($gpuLines -join " ") -match "(?i)rtx|ada|l40|a100|h100|a6000|a5000|a4000"
            $GpuBackend = if ($hasRtx) { "OPTIX" } else { "CUDA" }
            $RecMode = "photoreal"
        }
    }
} catch {}

$OidnDir = ""
if ($BlenderExe) {
    $candO = Join-Path (Split-Path $BlenderExe -Parent) "blender.shared"
    if (Test-Path $candO) { $OidnDir = $candO }
}
$CfgPath = Join-Path $env:USERPROFILE ".agents\interior_workspace_config.json"
New-Item -ItemType Directory -Path (Split-Path $CfgPath -Parent) -Force | Out-Null
$CfgObj = [ordered]@{
    workspace_root           = $InstallRoot
    projects_dir             = (Join-Path $InstallRoot "01_Projects")
    renders_dir              = (Join-Path $InstallRoot "02_Blender_Renders")
    exports_dir              = (Join-Path $InstallRoot "03_Client_Exports")
    temp_dir                 = $TmpDir
    blender_exe              = $BlenderExe
    oidn_dir                 = $OidnDir
    ffmpeg_exe               = $FFmpegExe
    python_exe               = $PythonExe
    gpu_backend              = $GpuBackend
    gpu_count                = $GpuCount
    recommended_blender_mode = $RecMode
    proxy_url                = $ProxyUrl
    token_configured         = $TokenConfigured
}
$jsonText = ($CfgObj | ConvertTo-Json -Depth 4) + "`n"
Write-Utf8NoBom -Path $CfgPath -Text $jsonText
Write-Host "  Saved UTF-8 (no BOM) workspace config: $CfgPath (GPU=$GpuBackend x$GpuCount, mode=$RecMode)" -ForegroundColor Green
Write-Host ""
Write-Host "ECOSYSTEM_SETUP_COMPLETE! Next: run smoke_test_ecosystem.py to verify all stages." -ForegroundColor Green
