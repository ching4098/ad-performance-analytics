$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    [Console]::Error.WriteLine("setup-dev: git not found on PATH")
    exit 2
}
if (-not (Get-Command graphify -ErrorAction SilentlyContinue)) {
    [Console]::Error.WriteLine("setup-dev: graphify not found on PATH")
    [Console]::Error.WriteLine('setup-dev: install it with: uv tool install "graphifyy[sql]"')
    exit 2
}

$gitDir = (Resolve-Path (git rev-parse --git-dir)).Path
$commonDir = (Resolve-Path (git rev-parse --git-common-dir)).Path
if ($gitDir -ne $commonDir) {
    [Console]::Error.WriteLine("setup-dev: this is a linked worktree; run scripts/setup-dev.ps1 in the main checkout")
    exit 2
}

$attributes = Join-Path $root ".gitattributes"
$original = $null
if (Test-Path $attributes) { $original = [IO.File]::ReadAllText($attributes) }

graphify hook install
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if (Test-Path $attributes) {
    $text = [IO.File]::ReadAllText($attributes)
    $kept = ($text -split "(?<=\n)") | Where-Object { $_ -notmatch 'graph\.json merge=graphify' }
    $result = -join $kept
    if ($null -ne $original -and ($original -replace "`r", "") -eq ($result -replace "`r", "")) {
        $result = $original
    }
    if ($result -eq "") { Remove-Item $attributes } elseif ($result -ne $text) { [IO.File]::WriteAllText($attributes, $result) }
}
git config --local --remove-section merge.graphify 2>$null
$global:LASTEXITCODE = 0

$env:PYTHONHASHSEED = "0"
graphify update .
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
graphify hook status

function Read-Sha256([string]$Path) {
    $stream = [System.IO.File]::OpenRead($Path)
    try {
        $bytes = [System.Security.Cryptography.SHA256]::Create().ComputeHash($stream)
    } finally {
        $stream.Dispose()
    }
    if ($null -eq $bytes -or $bytes.Length -ne 32) { throw "setup-dev: could not hash $Path" }
    [System.BitConverter]::ToString($bytes)
}

$venvScripts = Join-Path $root ".venv\Scripts"
$cargoBin = Join-Path $env:USERPROFILE ".cargo\bin"
if (Test-Path $cargoBin) { $env:PATH = "$cargoBin;$env:PATH" }
if ((Test-Path $venvScripts) -and (Get-Command cargo -ErrorAction SilentlyContinue)) {
    $venvPython = Join-Path $venvScripts "python.exe"
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        uv pip install --python $venvPython -e $root --no-deps --quiet
    } else {
        & $venvPython -m pip install -e $root --no-deps --quiet
    }
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Push-Location (Join-Path $root "app")
    try {
        cargo build --release -p adperf-tui --bin adperf
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } finally {
        Pop-Location
    }
    $built = Join-Path $root "app\target\release\adperf.exe"
    $placed = Join-Path $venvScripts "adperf.exe"
    $same = (Test-Path $placed) -and ((Read-Sha256 $built) -eq (Read-Sha256 $placed))
    if ($same) {
        Write-Host "setup-dev: $placed is already the front binary"
    } else {
        Copy-Item $built $placed -Force
        Write-Host "setup-dev: placed the front binary at $placed"
    }
} else {
    [Console]::Error.WriteLine("setup-dev: front binary not placed (needs .venv and cargo); see CONTRIBUTING.md")
}
