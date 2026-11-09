# Run all automated tests (Python unittest + Node built-in runner). Exit code 0 only if both pass.
#   .\scripts\run_tests.ps1            # model test skipped
#   .\scripts\run_tests.ps1 -WithModel # also runs the real offline model test (needs models\ downloaded)
param([switch]$WithModel)
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$py = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { Write-Host 'No .venv found: py -3.12 -m venv .venv'; exit 1 }
$env:PYTHONIOENCODING = 'utf-8'
if ($WithModel) { $env:PII_RUN_MODEL_TESTS = '1' } else { Remove-Item Env:PII_RUN_MODEL_TESTS -ErrorAction SilentlyContinue }
& $py -B -m unittest discover -s tests
$pyStatus = $LASTEXITCODE
$nodeStatus = 0
if (Get-Command node -ErrorAction SilentlyContinue) { node --test "tests/js/*.test.js"; $nodeStatus = $LASTEXITCODE }
else { Write-Host 'Node.js not found: UI helper tests skipped.' -ForegroundColor Yellow }
if ($pyStatus -ne 0 -or $nodeStatus -ne 0) { Write-Host 'TESTS FAILED' -ForegroundColor Red; exit 1 }
Write-Host 'ALL TESTS PASSED' -ForegroundColor Green
