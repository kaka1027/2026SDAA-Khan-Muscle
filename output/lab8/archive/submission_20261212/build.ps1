$ErrorActionPreference = 'Stop'
$archive = $PSScriptRoot
$runtime = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $runtime (Join-Path $archive 'build_srs.py')
if ($LASTEXITCODE -ne 0) { throw 'SRS source failed to build.' }

$sourceUrl = ([uri](Join-Path $archive 'lab8.html')).AbsoluteUri
$profile = Join-Path ([IO.Path]::GetTempPath()) ('unsad-lab8-' + [guid]::NewGuid())
$proof = Join-Path $archive 'Lab8_SRS_proof.pdf'
$browser = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
$arguments = @('--headless=new', '--disable-gpu', '--no-pdf-header-footer', ('--user-data-dir=' + $profile), ('--print-to-pdf=' + $proof), $sourceUrl)
$process = Start-Process -FilePath $browser -ArgumentList $arguments -WindowStyle Hidden -Wait -PassThru
if ($process.ExitCode -ne 0 -or !(Test-Path -LiteralPath $proof)) { throw 'SRS PDF print failed.' }

& $runtime (Join-Path $archive 'verify_srs.py')
if ($LASTEXITCODE -ne 0) { throw 'SRS PDF verification failed.' }
