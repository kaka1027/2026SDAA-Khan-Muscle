$ErrorActionPreference = 'Stop'
$archive = $PSScriptRoot
$labDirectory = (Get-Item -LiteralPath $archive).Parent.Parent.FullName
$sourceUrl = ([System.Uri] (Join-Path $archive 'lab6.html')).AbsoluteUri
$browser = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
$browserProfile = Join-Path ([System.IO.Path]::GetTempPath()) ('unsad-lab6-' + [guid]::NewGuid())
$draftPdf = Join-Path $archive 'qa\Lab6_Project_Statement.pdf'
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
    throw 'Lab 6 PDF verification failed.'
}
$target = Join-Path $labDirectory 'Lab6_Project_Statement.pdf'
Copy-Item -LiteralPath $draftPdf -Destination $target
Get-Item -LiteralPath $target | Select-Object FullName, Length
