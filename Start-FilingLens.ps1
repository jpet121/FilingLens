param([string]$Runtime)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if ($Runtime) {
    python scripts/dev.py --runtime $Runtime run
} else {
    python scripts/dev.py run
}
