$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$pythonPath = $env:SENTINELMEM_PYTHON
if (-not $pythonPath) {
    $localPython = Join-Path $repoRoot ".venv\Scripts\python.exe"
    $pythonPath = if (Test-Path -LiteralPath $localPython) { $localPython } else { "python" }
}
& $pythonPath (Join-Path $PSScriptRoot "check.py")
exit $LASTEXITCODE
