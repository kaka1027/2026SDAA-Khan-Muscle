$ErrorActionPreference = 'Stop'
$archive = $PSScriptRoot
$labDirectory = (Get-Item -LiteralPath $archive).Parent.Parent.FullName
$qa = Join-Path $archive 'qa'
New-Item -ItemType Directory -Force -Path $qa | Out-Null
python (Join-Path $archive 'build.py')
if ($LASTEXITCODE -ne 0) {
    throw 'Lab 9 HTML generation failed.'
}
$sourceUrl = ([System.Uri] (Join-Path $archive 'lab9.html')).AbsoluteUri
$browser = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
$browserProfile = Join-Path ([System.IO.Path]::GetTempPath()) ('unsad-lab9-' + [guid]::NewGuid())
$draftPdf = Join-Path $qa 'Lab9_Database_Design.pdf'
$arguments = @(
    '--headless=new'
    '--disable-gpu'
    '--no-pdf-header-footer'
    ('--user-data-dir=' + $browserProfile)
    ('--print-to-pdf=' + $draftPdf)
    $sourceUrl
)
$process = Start-Process -FilePath $browser -ArgumentList $arguments -WindowStyle Hidden -Wait -PassThru
if ($process.ExitCode -ne 0 -or !(Test-Path -LiteralPath $draftPdf -PathType Leaf)) {
    throw "Chrome failed to print the PDF. Exit code: $($process.ExitCode)"
}
python (Join-Path $archive 'verify.py') $draftPdf
if ($LASTEXITCODE -ne 0) {
    throw 'Lab 9 PDF verification failed.'
}
$target = Join-Path $labDirectory 'Lab9_Database_Design.pdf'
Copy-Item -LiteralPath $draftPdf -Destination $target
Get-Item -LiteralPath $target | Select-Object FullName, Length
