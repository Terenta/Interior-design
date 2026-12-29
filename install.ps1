$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "  Interior Design Ecosystem — Windows 1-Command Installer" -ForegroundColor Cyan
Write-Host "  Skills: interior-design-pipeline + interior-workspace-setup" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host ""

$RepoZip    = "https://github.com/Terenta/Interior-design/archive/refs/heads/main.zip"
$SkillsRoot = Join-Path $env:USERPROFILE ".agents\skills"
$TmpDir     = Join-Path $env:TEMP ("interior-skill-install-" + [Guid]::NewGuid().ToString("N"))
$ZipFile    = Join-Path $TmpDir "repo.zip"

New-Item -ItemType Directory -Path $TmpDir -Force | Out-Null

try {
    Write-Host "[1/3] Downloading skills from github.com/Terenta/Interior-design ..." -ForegroundColor Yellow
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri $RepoZip -OutFile $ZipFile -UseBasicParsing

    Write-Host "[2/3] Installing BOTH skills into $SkillsRoot ..." -ForegroundColor Yellow
    Expand-Archive -Path $ZipFile -DestinationPath $TmpDir -Force
    $ExtractedRoot = Get-ChildItem -Path $TmpDir -Directory | Select-Object -First 1

    New-Item -ItemType Directory -Path $SkillsRoot -Force | Out-Null
    foreach ($skillName in @("interior-design-pipeline", "interior-workspace-setup")) {
        $src = Join-Path $ExtractedRoot.FullName "skills\$skillName"
        $dst = Join-Path $SkillsRoot $skillName
        if (-not (Test-Path (Join-Path $src "SKILL.md"))) {
            throw "SKILL.md not found for $skillName in downloaded archive!"
        }
        if (Test-Path $dst) {
            Remove-Item -Path $dst -Recurse -Force
        }
        Copy-Item -Path $src -Destination $dst -Recurse -Force
        Write-Host "  Installed: $dst" -ForegroundColor Green
    }

    Write-Host "[3/3] Full Ecosystem Setup (Blender 4.5 LTS + FFmpeg + Python + GPU + Workspace)" -ForegroundColor Yellow
    Write-Host "  Tip: You can run it right now OR simply tell your AI agent:" -ForegroundColor DarkGray
    Write-Host "       'Разверни рабочую среду для дизайна интерьеров'" -ForegroundColor Cyan
    $runNow = Read-Host "Run autonomous Windows ecosystem setup (Blender 4.5 LTS, FFmpeg, Python, VDS Proxy) right now? [Y/n]"
    if ($runNow -eq "" -or $runNow -match "^[Yy]") {
        $setupScript = Join-Path $SkillsRoot "interior-workspace-setup\scripts\install_ecosystem.ps1"
        & powershell -ExecutionPolicy Bypass -File $setupScript
        $smokeScript = Join-Path $SkillsRoot "interior-workspace-setup\scripts\smoke_test_ecosystem.py"
        $pyCmd = Get-Command python -ErrorAction SilentlyContinue
        if ($pyCmd -and (Test-Path $smokeScript)) {
            Write-Host ""
            Write-Host "Running 4-stage End-to-End Smoke Test ..." -ForegroundColor Yellow
            & python $smokeScript
        }
    }

    Write-Host ""
    Write-Host "DONE! Installed skills:" -ForegroundColor Green
    Write-Host "  1) interior-workspace-setup  (autonomous Blender/FFmpeg/GPU/workspace bootstrap)" -ForegroundColor White
    Write-Host "  2) interior-design-pipeline  (4-stage interior design production pipeline)" -ForegroundColor White
    Write-Host "Open Antigravity / Claude Code / Codex and get started!" -ForegroundColor Cyan
    Write-Host ""
}
finally {
    if (Test-Path $TmpDir) {
        Remove-Item -Path $TmpDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
