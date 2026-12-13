$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$base = 'D:\unSAD\output\srs\archive\02_revised\b'
$target = 'D:\unSAD\output\srs\archive\02_revised\Lab8_SRS_b_revised.docx'
function Escape-Xml([string]$s) { [System.Security.SecurityElement]::Escape($s) }
function Para([string]$s, [string]$style = 'Normal') {
  $escaped = Escape-Xml $s
  $keep = if ($s.StartsWith('本组共 5 人')) { '<w:keepNext/>' } else { '' }
  return '<w:p><w:pPr><w:pStyle w:val="' + $style + '"/>' + $keep + '</w:pPr><w:r><w:t xml:space="preserve">' + $escaped + '</w:t></w:r></w:p>'
}
$body = [System.Text.StringBuilder]::new()
$lines = Get-Content -LiteralPath (Join-Path $base 'content.md') -Encoding UTF8
$inTable=$false
$rowIndex=0
foreach ($line in $lines) {
  if ($line.StartsWith('|')) {
    if (-not $inTable) {
      $cells = $line.Trim('|').Split('|')
      $columnCount = $cells.Count
      $widths = if ($columnCount -eq 4) { @(1800,1800,3200,2838) } elseif ($columnCount -eq 2) { @(2000,7638) } else { @(1700,2700,5238) }
      [void]$body.Append('<w:tbl><w:tblPr><w:tblW w:w="9638" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:tblBorders>')
      foreach ($edge in @('top','left','bottom','right','insideH','insideV')) { [void]$body.Append('<w:'+$edge+' w:val="single" w:sz="4" w:color="D9D9D9"/>') }
      [void]$body.Append('</w:tblBorders><w:tblCellMar><w:top w:w="70" w:type="dxa"/><w:left w:w="100" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>')
      foreach($width in $widths) { [void]$body.Append('<w:gridCol w:w="'+$width+'"/>') }
      [void]$body.Append('</w:tblGrid>')
      $inTable=$true; $rowIndex=0
    }
    [void]$body.Append('<w:tr><w:trPr><w:cantSplit/>')
    if ($rowIndex -eq 0) { [void]$body.Append('<w:tblHeader/>') }
    [void]$body.Append('</w:trPr>')
    $cellTexts = $line.Trim('|').Split('|')
    for($j=0;$j -lt $cellTexts.Count;$j++) {
      [void]$body.Append('<w:tc><w:tcPr><w:tcW w:w="'+$widths[$j]+'" w:type="dxa"/><w:vAlign w:val="center"/>')
      if ($rowIndex -eq 0) { [void]$body.Append('<w:shd w:fill="E7E6E6"/>') }
      [void]$body.Append('</w:tcPr>')
      [void]$body.Append((Para $cellTexts[$j].Trim() $(if ($rowIndex -eq 0) {'TableHeader'} else {'TableText'})))
      [void]$body.Append('</w:tc>')
    }
    [void]$body.Append('</w:tr>'); $rowIndex++
    continue
  }
  if ($inTable) { [void]$body.Append('</w:tbl>'); $inTable=$false }
  if (-not $line.Trim()) { continue }
  if ($line.StartsWith('#### ')) { [void]$body.Append((Para $line.Substring(5) 'Heading3')) }
  elseif ($line.StartsWith('### ')) { [void]$body.Append((Para $line.Substring(4) 'Heading2')) }
  elseif ($line.StartsWith('## ')) { [void]$body.Append((Para $line.Substring(3) 'Heading1')) }
  elseif ($line.StartsWith('# ')) { [void]$body.Append((Para $line.Substring(2) 'Title')) }
  elseif ($line -eq '软件需求规格说明书' -or $line.StartsWith('版本 B')) { [void]$body.Append((Para $line 'Subtitle')) }
  else { [void]$body.Append((Para $line)) }
}
if ($inTable) { [void]$body.Append('</w:tbl>') }
$document = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>' + $body.ToString() + '<w:sectPr><w:footerReference w:type="default" r:id="rIdFooter"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr></w:body></w:document>'
$styles = @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="宋体"/><w:color w:val="000000"/><w:sz w:val="21"/><w:szCs w:val="21"/><w:lang w:val="en-US" w:eastAsia="zh-CN"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="60" w:line="276" w:lineRule="auto"/><w:widowControl/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:next w:val="Subtitle"/><w:pPr><w:keepNext/><w:spacing w:before="0" w:after="120"/></w:pPr><w:rPr><w:rFonts w:eastAsia="黑体"/><w:b/><w:color w:val="000000"/><w:sz w:val="36"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:after="80"/></w:pPr><w:rPr><w:color w:val="000000"/><w:sz w:val="23"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="200" w:after="100"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:rFonts w:eastAsia="黑体"/><w:b/><w:color w:val="000000"/><w:sz w:val="29"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="150" w:after="60"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:rFonts w:eastAsia="黑体"/><w:b/><w:color w:val="000000"/><w:sz w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="100" w:after="40"/><w:outlineLvl w:val="2"/></w:pPr><w:rPr><w:b/><w:color w:val="000000"/><w:sz w:val="22"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="TableText"><w:name w:val="Table Text"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="0" w:after="0" w:line="264" w:lineRule="auto"/></w:pPr><w:rPr><w:sz w:val="20"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="TableHeader"><w:name w:val="Table Header"/><w:basedOn w:val="TableText"/><w:rPr><w:b/></w:rPr></w:style>
</w:styles>
'@
$footer='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:sz w:val="18"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'
$contentTypes='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>'
$rels='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'
$docRels='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rIdFooter" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>'
$files=@{'[Content_Types].xml'=$contentTypes;'_rels/.rels'=$rels;'word/document.xml'=$document;'word/styles.xml'=$styles;'word/footer1.xml'=$footer;'word/_rels/document.xml.rels'=$docRels}
$fs=[System.IO.File]::Open($target,[System.IO.FileMode]::Create)
$zip=[System.IO.Compression.ZipArchive]::new($fs,[System.IO.Compression.ZipArchiveMode]::Create)
try { foreach($name in $files.Keys) { [xml]$parsed=$files[$name]; $entry=$zip.CreateEntry($name); $writer=[System.IO.StreamWriter]::new($entry.Open(),[System.Text.UTF8Encoding]::new($false)); $writer.Write($files[$name]); $writer.Dispose() } } finally { $zip.Dispose(); $fs.Dispose() }
Get-Item -LiteralPath $target | Select-Object FullName,Length
