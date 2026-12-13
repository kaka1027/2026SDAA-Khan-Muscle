$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
Add-Type -AssemblyName System.IO.Compression
$buildDir = $PSScriptRoot
$target = (Join-Path $PSScriptRoot '..\..\final\a\Lab8_SRS_a_baseline.docx')
$stage = Join-Path $PSScriptRoot '..\..\internal\baseline_a\package'
New-Item -ItemType Directory -Path $stage,(Join-Path $stage '_rels'),(Join-Path $stage 'word'),(Join-Path $stage 'word\_rels'),(Join-Path $stage 'docProps') -Force | Out-Null
$utf8 = [Text.UTF8Encoding]::new($false)
function Save-Xml([string]$relative,[string]$text) { [IO.File]::WriteAllText((Join-Path $stage $relative),$text,$utf8) }
function Escape-Xml([string]$text) { [Security.SecurityElement]::Escape($text) }
$body = [Text.StringBuilder]::new()
$inTable = $false
foreach ($line in Get-Content -LiteralPath (Join-Path $buildDir 'content.md') -Encoding UTF8) {
  if ($line.StartsWith('|')) {
    if ($line -match '^\|[- :|]+\|$') { continue }
    $isHeader = -not $inTable
    if ($isHeader) {
      [void]$body.Append('<w:tbl><w:tblPr><w:tblW w:w="9638" w:type="dxa"/><w:tblBorders><w:top w:val="single" w:sz="4" w:color="D9D9D9"/><w:left w:val="single" w:sz="4" w:color="D9D9D9"/><w:bottom w:val="single" w:sz="4" w:color="D9D9D9"/><w:right w:val="single" w:sz="4" w:color="D9D9D9"/><w:insideH w:val="single" w:sz="4" w:color="D9D9D9"/><w:insideV w:val="single" w:sz="4" w:color="D9D9D9"/></w:tblBorders><w:tblCellMar><w:top w:w="90" w:type="dxa"/><w:bottom w:w="90" w:type="dxa"/><w:left w:w="110" w:type="dxa"/><w:right w:w="110" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid><w:gridCol w:w="2000"/><w:gridCol w:w="7638"/></w:tblGrid>')
      $inTable=$true
    }
    [void]$body.Append('<w:tr><w:trPr><w:cantSplit/>')
    if ($isHeader) { [void]$body.Append('<w:tblHeader/>') }
    [void]$body.Append('</w:trPr>')
    $cells=$line.Trim('|').Split('|'); $ci=0
    foreach ($cell in $cells) {
      $width=if ($ci -eq 0) {2000} else {7638}
      [void]$body.Append('<w:tc><w:tcPr><w:tcW w:w="'+$width+'" w:type="dxa"/><w:vAlign w:val="center"/>')
      if ($isHeader) { [void]$body.Append('<w:shd w:fill="E7EEF4"/>') }
      [void]$body.Append('</w:tcPr><w:p><w:pPr><w:spacing w:after="0" w:line="260" w:lineRule="auto"/></w:pPr><w:r><w:rPr><w:sz w:val="21"/>')
      if ($isHeader) { [void]$body.Append('<w:b/>') }
      [void]$body.Append('</w:rPr><w:t>'+ (Escape-Xml $cell.Trim())+'</w:t></w:r></w:p></w:tc>'); $ci++
    }
    [void]$body.Append('</w:tr>'); continue
  }
  if ($inTable) { [void]$body.Append('</w:tbl><w:p><w:pPr><w:spacing w:after="30"/></w:pPr></w:p>'); $inTable=$false }
  if (-not $line.Trim()) { continue }
  $style = 'Normal'
  $text = $line
  if ($line.StartsWith('@title ')) { $style='Title'; $text=$line.Substring(7) }
  elseif ($line.StartsWith('@subtitle ')) { $style='Subtitle'; $text=$line.Substring(10) }
  elseif ($line.StartsWith('### ')) { $style='Heading3'; $text=$line.Substring(4) }
  elseif ($line.StartsWith('## ')) { $style='Heading2'; $text=$line.Substring(3) }
  elseif ($line.StartsWith('# ')) { $style='Heading1'; $text=$line.Substring(2) }
  $escaped=Escape-Xml $text
  [void]$body.Append('<w:p><w:pPr><w:pStyle w:val="'+$style+'"/></w:pPr><w:r><w:t xml:space="preserve">'+$escaped+'</w:t></w:r></w:p>')
}
$sect='<w:sectPr><w:footerReference w:type="default" r:id="rIdFooter"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567"/><w:cols w:space="720"/><w:docGrid w:linePitch="312"/></w:sectPr>'
Save-Xml 'word\document.xml' ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>'+$body.ToString()+$sect+'</w:body></w:document>')
Save-Xml 'word\styles.xml' @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="宋体"/><w:color w:val="000000"/><w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="en-US" w:eastAsia="zh-CN"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="70" w:line="276" w:lineRule="auto"/><w:widowControl/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:next w:val="Subtitle"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="0" w:after="140"/></w:pPr><w:rPr><w:rFonts w:eastAsia="黑体"/><w:b/><w:sz w:val="34"/><w:color w:val="000000"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:after="200"/></w:pPr><w:rPr><w:sz w:val="26"/><w:color w:val="000000"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="240" w:after="100"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:rFonts w:eastAsia="黑体"/><w:b/><w:sz w:val="28"/><w:color w:val="000000"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="180" w:after="70"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:rFonts w:eastAsia="黑体"/><w:b/><w:sz w:val="24"/><w:color w:val="000000"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="100" w:after="45"/><w:outlineLvl w:val="2"/></w:pPr><w:rPr><w:b/><w:sz w:val="22"/><w:color w:val="000000"/></w:rPr></w:style>
</w:styles>
'@
Save-Xml 'word\settings.xml' '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:defaultTabStop w:val="420"/><w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat><w:updateFields w:val="true"/></w:settings>'
Save-Xml 'word\footer1.xml' '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="0" w:after="0"/></w:pPr><w:r><w:rPr><w:sz w:val="18"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'
Save-Xml 'word\_rels\document.xml.rels' '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rIdSettings" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/><Relationship Id="rIdFooter" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>'
Save-Xml '_rels\.rels' '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdDocument" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rIdCore" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>'
Save-Xml 'docProps\core.xml' '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>户外健身活动与共享装备协同调度平台 软件需求规格说明书</dc:title><dc:subject>Week 8 SRS</dc:subject><dc:language>zh-CN</dc:language></cp:coreProperties>'
Save-Xml '[Content_Types].xml' '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>'
if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target }
$zip=[IO.Compression.ZipFile]::Open($target,[IO.Compression.ZipArchiveMode]::Create)
try {
  foreach ($file in Get-ChildItem -LiteralPath $stage -File -Recurse) {
    $name=$file.FullName.Substring($stage.Length+1).Replace('\','/')
    [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,$file.FullName,$name,[IO.Compression.CompressionLevel]::Optimal)
  }
} finally { $zip.Dispose() }
Get-Item -LiteralPath $target | Select-Object FullName,Length
