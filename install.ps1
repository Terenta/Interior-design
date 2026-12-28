$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  Interior Design Pipeline Skill - Windows Installer" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host ""

$RepoZip   = "https://github.com/Terenta/Interior-design/archive/refs/heads/main.zip"
$SkillDest = Join-Path $env:USERPROFILE ".agents\skills\interior-design-pipeline"
$TmpDir    = Join-Path $env:TEMP ("interior-skill-install-" + [Guid]::NewGuid().ToString("N"))
$ZipFile   = Join-Path $TmpDir "repo.zip"

New-Item -ItemType Directory -Path $TmpDir -Force | Out-Null

try {
    Write-Host "[1/4] Downloading skill from github.com/Terenta/Interior-design ..." -ForegroundColor Yellow
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri $RepoZip -OutFile $ZipFile -UseBasicParsing

    Write-Host "[2/4] Extracting skill into $SkillDest ..." -ForegroundColor Yellow
    Expand-Archive -Path $ZipFile -DestinationPath $TmpDir -Force
    $ExtractedRoot = Get-ChildItem -Path $TmpDir -Directory | Select-Object -First 1
    $SkillSrc = Join-Path $ExtractedRoot.FullName "skills\interior-design-pipeline"

    if (-not (Test-Path (Join-Path $SkillSrc "SKILL.md"))) {
        throw "SKILL.md not found in downloaded archive!"
    }

    if (Test-Path $SkillDest) {
        Remove-Item -Path $SkillDest -Recurse -Force
    }
    New-Item -ItemType Directory -Path (Split-Path $SkillDest -Parent) -Force | Out-Null
    Copy-Item -Path $SkillSrc -Destination $SkillDest -Recurse -Force
    Write-Host "  Installed: $SkillDest" -ForegroundColor Green

    Write-Host "[3/4] Checking Python dependencies (pillow, pymupdf, opencv-python, numpy) ..." -ForegroundColor Yellow
    $pyCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pyCmd) {
        $installDeps = Read-Host "Install/update Python packages now? [Y/n]"
        if ($installDeps -eq "" -or $installDeps -match "^[Yy]") {
            $reqFile = Join-Path $ExtractedRoot.FullName "requirements.txt"
            & python -m pip install --upgrade --quiet -r $reqFile
            Write-Host "  Python dependencies ready." -ForegroundColor Green
        }
    } else {
        Write-Host "  Python not found in PATH (skip pip install; install Python 3.10+ for PDF/video scripts)." -ForegroundColor DarkYellow
    }

    Write-Host "[4/4] Optional: Connect to team MiniMax-H3 VDS Proxy" -ForegroundColor Yellow
    Write-Host "  (Press Enter to skip if you only need image prompts or will configure later)" -ForegroundColor DarkGray
    $proxyUrl = Read-Host "INTERIOR_PROXY_URL (e.g. https://video-api.yourdomain.ru)"
    if ($proxyUrl.Trim() -ne "") {
        $proxyUrl = $proxyUrl.Trim().TrimEnd("/")
        $userTok = Read-Host "INTERIOR_USER_TOKEN (personal token issued by admin)"
        if ($userTok.Trim() -ne "") {
            [Environment]::SetEnvironmentVariable("INTERIOR_PROXY_URL", $proxyUrl, "User")
            [Environment]::SetEnvironmentVariable("INTERIOR_USER_TOKEN", $userTok.Trim(), "User")
            $env:INTERIOR_PROXY_URL  = $proxyUrl
            $env:INTERIOR_USER_TOKEN = $userTok.Trim()
            Write-Host "  Saved INTERIOR_PROXY_URL and INTERIOR_USER_TOKEN to User environment." -ForegroundColor Green
            try {
                $bal = Invoke-RestMethod -Uri "$proxyUrl/me/balance" -Headers @{ Authorization = "Bearer $($userTok.Trim())" } -TimeoutSec 10
                Write-Host ("  Proxy connected! User: {0} | Remaining budget: `${1:N2} / `${2:N2}" -f $bal.user, $bal.remaining_usd, $bal.budget_usd) -ForegroundColor Green
            } catch {
                Write-Host "  Warning: could not verify /me/balance right now: $($_.Exception.Message)" -ForegroundColor DarkYellow
            }
        }
    }

    Write-Host ""
    Write-Host "DONE! Skill 'interior-design-pipeline' is ready." -ForegroundColor Green
    Write-Host "Open Antigravity / Claude Code / Codex and share your interior project folder." -ForegroundColor White
    Write-Host "ChatGPT standalone prompt: $SkillDest\references\02_chatgpt_standalone_prompt.md" -ForegroundColor Gray
    Write-Host ""
}
finally {
    if (Test-Path $TmpDir) {
        Remove-Item -Path $TmpDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
