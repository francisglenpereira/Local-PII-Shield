# Start Local PII Shield on http://127.0.0.1:8765 (Windows PowerShell 5.1+).
#   .\scripts\start_app.ps1             # hybrid when the local model is installed, otherwise rules-only
#   .\scripts\start_app.ps1 -RulesOnly  # never load the model
param([switch]$RulesOnly)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) {
    Write-Host "No .venv found. Create it first:  py -3.12 -m venv .venv" -ForegroundColor Yellow
    exit 1
}
$model = Join-Path $root 'models\gliner_multi-v2.1\model.safetensors'
if (-not $RulesOnly -and -not (Test-Path $model)) {
    Write-Host "Local model not installed -> the app will run in rules-only mode (see README section 1 to install)." -ForegroundColor Yellow
}
$env:HF_HUB_OFFLINE = '1'; $env:TRANSFORMERS_OFFLINE = '1'; $env:HF_HUB_DISABLE_TELEMETRY = '1'
Set-Location $root
$argsList = @('-m', 'pii.server')
if ($RulesOnly) { $argsList += '--rules-only' }
Write-Host 'Open http://127.0.0.1:8765 in Firefox or Chromium. Press Ctrl+C to stop.'
& $py @argsList
