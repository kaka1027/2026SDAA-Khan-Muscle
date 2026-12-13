$ErrorActionPreference = 'Stop'
$srsPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if (-not (Test-Path -LiteralPath $srsPython)) { throw 'Codex Python runtime not found.' }
& $srsPython (Join-Path $PSScriptRoot 'build.py')
if ($LASTEXITCODE -ne 0) { throw 'SRS build failed.' }
