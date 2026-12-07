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

graphify hook install
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$attributes = Join-Path $root ".gitattributes"
if (Test-Path $attributes) {
    $text = [IO.File]::ReadAllText($attributes)
    $kept = ($text -split "(?<=\n)") | Where-Object { $_ -notmatch 'graph\.json merge=graphify' }
    $result = -join $kept
    if ($result -ne $text) { [IO.File]::WriteAllText($attributes, $result) }
}

$env:PYTHONHASHSEED = "0"
graphify update .
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
graphify hook status
