param(
    [switch]$Full,
    [switch]$PythonOnly
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$hooksDir = git rev-parse --git-path hooks 2>$null
if ($LASTEXITCODE -eq 0 -and $hooksDir) {
    $postCommit = Join-Path $hooksDir "post-commit"
    if (-not ((Test-Path $postCommit) -and (Select-String -Path $postCommit -Pattern "graphify" -Quiet))) {
        Write-Host "check: WARNING graphify git hooks are not installed; run scripts/setup-dev.ps1 in the main checkout" -ForegroundColor Yellow
    }
}

$cargoBin = Join-Path $env:USERPROFILE ".cargo\bin"
if (Test-Path $cargoBin) { $env:PATH = "$cargoBin;$env:PATH" }

$candidates = @((Join-Path $root ".venv\Scripts\python.exe"), "python", "python3", "py")
$py = $null
foreach ($c in $candidates) {
    if (-not (Get-Command $c -ErrorAction SilentlyContinue)) { continue }
    & $c -c "pass" 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $py = $c; break }
}
if (-not $py) {
    [Console]::Error.WriteLine("check: no python found in .venv or on PATH")
    exit 2
}

$script:passed = 0
$script:skipped = 0

function Invoke-Step {
    param([string]$Name, [string]$Dir, [string]$Exe, [string[]]$StepArgs)
    $n = $script:passed + $script:skipped + 1
    Write-Host "check: step ${n}: $Name"
    $ErrorActionPreference = "Continue"
    Push-Location (Join-Path $root $Dir)
    try {
        & $Exe @StepArgs
        $code = $LASTEXITCODE
    } finally {
        Pop-Location
    }
    if ($code -ne 0) {
        Write-Host "check: FAILED at step ${n}: $Name" -ForegroundColor Red
        exit 1
    }
    $script:passed++
}

function Skip-Step {
    param([string]$Names, [string]$Reason)
    Write-Host "check: SKIPPED ${Names}: $Reason" -ForegroundColor Yellow
    $script:skipped++
}

Invoke-Step "ruff check" "." $py @("-m", "ruff", "check", ".")
Invoke-Step "ruff format --check" "." $py @("-m", "ruff", "format", "--check", ".")
if ($Full) {
    Invoke-Step "pytest (full suite, includes mypy)" "." $py @("-m", "pytest", "-p", "no:warnings")
} else {
    Invoke-Step "mypy" "." $py @("-m", "mypy")
    Invoke-Step "pytest (fast set)" "." $py @(
        "-m", "pytest", "-p", "no:warnings",
        "tests/test_no_comments.py", "tests/test_app_fixtures.py",
        "tests/test_contract.py", "tests/test_startup_imports.py"
    )
}

if ($PythonOnly) {
    Write-Host "check: app steps not requested (-PythonOnly)"
} else {
    if (Get-Command pnpm -ErrorAction SilentlyContinue) {
        Invoke-Step "pnpm check:contract" "app" "pnpm" @("check:contract")
        Invoke-Step "pnpm tsc --noEmit" "app" "pnpm" @("tsc", "--noEmit")
        Invoke-Step "pnpm vitest run" "app" "pnpm" @("vitest", "run")
    } else {
        Skip-Step "pnpm check:contract, pnpm tsc --noEmit, pnpm vitest run" "pnpm not found on PATH"
    }
    if (Get-Command cargo -ErrorAction SilentlyContinue) {
        Invoke-Step "cargo run -p gen-contract -- --check" "app" "cargo" @("run", "-q", "-p", "gen-contract", "--", "--check")
        Invoke-Step "cargo fmt --check" "app" "cargo" @("fmt", "--all", "--check")
        Invoke-Step "cargo clippy" "app" "cargo" @("clippy", "--workspace", "--all-targets", "--", "-D", "warnings")
        if ($Full) { Invoke-Step "cargo test" "app" "cargo" @("test", "--workspace") }
    } else {
        Skip-Step "cargo fmt --check, cargo clippy, cargo test" "cargo not found on PATH"
    }
}

if ($script:skipped -gt 0) {
    Write-Host "check: $($script:passed) steps passed, $($script:skipped) step groups SKIPPED"
} else {
    Write-Host "check: $($script:passed) steps passed"
}
