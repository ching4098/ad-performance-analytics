param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Name
)

$ErrorActionPreference = "Stop"

if ($Name -notmatch '^[A-Za-z0-9_.][A-Za-z0-9._-]*$') {
    [Console]::Error.WriteLine("start-work: name must use letters, digits, dot, dash or underscore, and not start with a dash")
    exit 2
}
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    [Console]::Error.WriteLine("start-work: git not found on PATH")
    exit 2
}
$ErrorActionPreference = "Continue"
& git check-ref-format --branch $Name *> $null
$refOk = $LASTEXITCODE -eq 0
$ErrorActionPreference = "Stop"
if (-not $refOk) {
    [Console]::Error.WriteLine("start-work: $Name is not a valid branch name")
    exit 2
}
if (-not (Get-Command graphify -ErrorAction SilentlyContinue)) {
    [Console]::Error.WriteLine("start-work: graphify not found on PATH")
    [Console]::Error.WriteLine('start-work: install it with: uv tool install "graphifyy[sql]"')
    exit 2
}

function Test-Ref {
    param([string]$Main, [string]$Ref)
    git -C $Main show-ref --verify --quiet $Ref
    return ($LASTEXITCODE -eq 0)
}

$commonDir = (Resolve-Path (git rev-parse --git-common-dir)).Path
$main = Split-Path -Parent $commonDir
$path = Join-Path $main ".claude\worktrees\$Name"

if (Test-Path $path) {
    [Console]::Error.WriteLine("start-work: $path already exists")
    exit 1
}
if (Test-Ref $main "refs/heads/$Name") {
    [Console]::Error.WriteLine("start-work: branch $Name already exists")
    exit 1
}

git -C $main fetch origin
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if (Test-Ref $main "refs/remotes/origin/$Name") {
    [Console]::Error.WriteLine("start-work: branch origin/$Name already exists")
    exit 1
}

git -C $main worktree add $path -b $Name origin/main
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Set-Location $path
$env:PYTHONHASHSEED = "0"
graphify update .
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if (-not (Test-Path "graphify-out\graph.json")) {
    [Console]::Error.WriteLine("start-work: graph.json was not built")
    exit 1
}
Write-Host "start-work: ready at $path"
