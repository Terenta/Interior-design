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
$SkillsList = @("interior-design-pipeline", "interior-workspace-setup")

New-Item -ItemType Directory -Path $TmpDir -Force | Out-Null

function Preserve-LocalRuntimeData([string]$SkillDir, [string]$BackupStage) {
    $preserved = @()
    $proxyDir = Join-Path $SkillDir "vds_proxy"
    if (Test-Path $proxyDir) {
        $envFile = Join-Path $proxyDir ".env"
        if (Test-Path $envFile) {
            $dst = Join-Path $BackupStage "vds_proxy\.env"
            New-Item -ItemType Directory -Path (Split-Path $dst -Parent) -Force | Out-Null
            Copy-Item -Path $envFile -Destination $dst -Force
            $preserved += "vds_proxy\.env"
        }
        $dataDir = Join-Path $proxyDir "data"
        if (Test-Path $dataDir) {
            $dst = Join-Path $BackupStage "vds_proxy\data"
            New-Item -ItemType Directory -Path (Split-Path $dst -Parent) -Force | Out-Null
            Copy-Item -Path $dataDir -Destination $dst -Recurse -Force
            $preserved += "vds_proxy\data"
        }
    }
    return $preserved
}

function Restore-LocalRuntimeData([string]$SkillDir, [string]$BackupStage, [string[]]$Preserved) {
    foreach ($rel in $Preserved) {
        $src = Join-Path $BackupStage $rel
        $dst = Join-Path $SkillDir $rel
        if (Test-Path $src) {
            New-Item -ItemType Directory -Path (Split-Path $dst -Parent) -Force | Out-Null
            Copy-Item -Path $src -Destination $dst -Recurse -Force
            Write-Host "  Preserved local file/folder: $rel" -ForegroundColor Cyan
        }
    }
}

try {
    Write-Host "[1/3] Downloading skills from github.com/Terenta/Interior-design ..." -ForegroundColor Yellow
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri $RepoZip -OutFile $ZipFile -UseBasicParsing

    Write-Host "[2/3] Validating archive & safely installing BOTH skills into $SkillsRoot ..." -ForegroundColor Yellow
    Expand-Archive -Path $ZipFile -DestinationPath $TmpDir -Force
    $ExtractedRoot = Get-ChildItem -Path $TmpDir -Directory | Select-Object -First 1
    if (-not $ExtractedRoot) {
        throw "Extracted archive root directory not found!"
    }

    # Validate BOTH skills BEFORE touching any existing installation
    foreach ($skillName in $SkillsList) {
        $src = Join-Path $ExtractedRoot.FullName "skills\$skillName"
        if (-not (Test-Path (Join-Path $src "SKILL.md")) -or -not (Test-Path (Join-Path $src "scripts"))) {
            throw "Invalid skill package '$skillName': missing SKILL.md or scripts/ in downloaded archive!"
        }
    }

    New-Item -ItemType Directory -Path $SkillsRoot -Force | Out-Null
    foreach ($skillName in $SkillsList) {
        $src = Join-Path $ExtractedRoot.FullName "skills\$skillName"
        $dst = Join-Path $SkillsRoot $skillName
        $bak = "$dst.bak-" + [Guid]::NewGuid().ToString("N").Substring(0, 8)
        $preserveStage = Join-Path $TmpDir ("preserve_" + $skillName)
        $preserved = @()

        if (Test-Path $dst) {
            $preserved = Preserve-LocalRuntimeData -SkillDir $dst -BackupStage $preserveStage
            Move-Item -Path $dst -Destination $bak -Force
        }

        try {
            Copy-Item -Path $src -Destination $dst -Recurse -Force
            if (-not (Test-Path (Join-Path $dst "SKILL.md"))) {
                throw "Post-copy validation failed for $skillName!"
            }
            if ($preserved.Count -gt 0) {
                Restore-LocalRuntimeData -SkillDir $dst -BackupStage $preserveStage -Preserved $preserved
            }
            if (Test-Path $bak) {
                Remove-Item -Path $bak -Recurse -Force
            }
            Write-Host "  Installed: $dst" -ForegroundColor Green
        } catch {
            Write-Host "  Install error for $skillName; rolling back previous version..." -ForegroundColor Red
            if (Test-Path $dst) { Remove-Item -Path $dst -Recurse -Force -ErrorAction SilentlyContinue }
            if (Test-Path $bak) { Move-Item -Path $bak -Destination $dst -Force }
            throw
        }
    }

    Write-Host "[3/3] Full Ecosystem Setup (Blender 4.5 LTS + FFmpeg + Python venv + GPU + Workspace)" -ForegroundColor Yellow
    Write-Host "  Tip: You can run it right now OR simply tell your AI agent:" -ForegroundColor DarkGray
    Write-Host "       'Разверни рабочую среду для дизайна интерьеров'" -ForegroundColor Cyan
    $runNow = Read-Host "Run autonomous Windows ecosystem setup (Blender 4.5 LTS, FFmpeg, Python, VDS Proxy) right now? [Y/n]"
    if ($runNow -eq "" -or $runNow -match "^[Yy]") {
        $setupScript = Join-Path $SkillsRoot "interior-workspace-setup\scripts\install_ecosystem.ps1"
        & powershell -ExecutionPolicy Bypass -File $setupScript
        if ($LASTEXITCODE -ne 0) {
            throw "install_ecosystem.ps1 failed with exit code $LASTEXITCODE"
        }

        # Resolve python from saved workspace config (preferred isolated venv) or PATH
        $pyExe = ""
        $cfgPath = Join-Path $env:USERPROFILE ".agents\interior_workspace_config.json"
        if (Test-Path $cfgPath) {
            try {
                $wsCfg = Get-Content -Path $cfgPath -Raw -Encoding UTF8 | ConvertFrom-Json
                if ($wsCfg.python_exe -and (Test-Path $wsCfg.python_exe)) { $pyExe = $wsCfg.python_exe }
            } catch {}
        }
        if (-not $pyExe) {
            $pyCmd = Get-Command python -ErrorAction SilentlyContinue
            if ($pyCmd) { $pyExe = $pyCmd.Source }
        }
        $smokeScript = Join-Path $SkillsRoot "interior-workspace-setup\scripts\smoke_test_ecosystem.py"
        if ($pyExe -and (Test-Path $smokeScript)) {
            Write-Host ""
            Write-Host "Running full End-to-End Smoke Test ..." -ForegroundColor Yellow
            & $pyExe $smokeScript
            if ($LASTEXITCODE -ne 0) {
                throw "smoke_test_ecosystem.py failed with exit code $LASTEXITCODE"
            }
        } else {
            throw "Python executable not available for smoke test!"
        }
    }

    Write-Host ""
    Write-Host "DONE! Installed skills:" -ForegroundColor Green
    Write-Host "  1) interior-workspace-setup  (autonomous Blender/FFmpeg/GPU/workspace bootstrap)" -ForegroundColor White
    Write-Host "  2) interior-design-pipeline  (4-stage interior design production pipeline)" -ForegroundColor White
    Write-Host "Open Antigravity / Claude Code / Codex and get started!" -ForegroundColor Cyan
    Write-Host ""
}
catch {
    Write-Host "INSTALLER FAILED: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
finally {
    if (Test-Path $TmpDir) {
        Remove-Item -Path $TmpDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
