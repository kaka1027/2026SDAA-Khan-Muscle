$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$base = $PSScriptRoot
$target = (Join-Path $PSScriptRoot '..\..\final\s\Lab8_SRS_s_baseline.docx')
$utf8 = [System.Text.UTF8Encoding]::new($false)
function Esc([string]$text) { [System.Security.SecurityElement]::Escape($text) }
function Para([string]$text, [string]$style='Normal') {
  '<w:p><w:pPr><w:pStyle w:val="' + $style + '"/></w:pPr><w:r><w:t xml:space="preserve">' + (Esc $text) + '</w:t></w:r></w:p>'
}
$body = [System.Text.StringBuilder]::new()
$lines = Get-Content -LiteralPath (Join-Path $base 'content.md') -Encoding UTF8
$i=0
while($i -lt $lines.Count) {
 $line=$lines[$i]
 if($line.StartsWith('|')) {
  $rows=[System.Collections.Generic.List[object]]::new()
  while($i -lt $lines.Count -and $lines[$i].StartsWith('|')) {
   $cells=$lines[$i].Trim('|').Split('|') | ForEach-Object {$_.Trim()}
   $rows.Add($cells); $i++
  }
  $count=$rows[0].Count
  $widths=switch($count) { 2 {@(2100,7538)} 3 {@(1950,2200,5488)} 4 {@(1600,1800,3000,3238)} }
  if($rows[0][0] -eq '修正对象') { $widths=@(1700,4200,3738) }
  [void]$body.Append('<w:tbl><w:tblPr><w:tblW w:w="9638" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:tblBorders>')
  foreach($side in 'top','left','bottom','right','insideH','insideV'){[void]$body.Append('<w:'+$side+' w:val="single" w:sz="4" w:color="D9D9D9"/>')}
  [void]$body.Append('</w:tblBorders><w:tblCellMar><w:top w:w="85" w:type="dxa"/><w:left w:w="100" w:type="dxa"/><w:bottom w:w="85" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>')
  foreach($width in $widths){[void]$body.Append('<w:gridCol w:w="'+$width+'"/>')}
  [void]$body.Append('</w:tblGrid>')
  for($ri=0;$ri -lt $rows.Count;$ri++){
   [void]$body.Append('<w:tr><w:trPr><w:cantSplit/>')
   if($ri -eq 0){[void]$body.Append('<w:tblHeader/>')}
   [void]$body.Append('</w:trPr>')
   for($ci=0;$ci -lt $count;$ci++){
    [void]$body.Append('<w:tc><w:tcPr><w:tcW w:w="'+$widths[$ci]+'" w:type="dxa"/><w:vAlign w:val="center"/>')
    if($ri -eq 0){[void]$body.Append('<w:shd w:fill="E8ECF0"/>')}
    [void]$body.Append('</w:tcPr>')
    $style=if($ri -eq 0){'TableHeader'}else{'TableText'}
    [void]$body.Append((Para $rows[$ri][$ci] $style))
    [void]$body.Append('</w:tc>')
   }
   [void]$body.Append('</w:tr>')
  }
  [void]$body.Append('</w:tbl><w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="80" w:lineRule="exact"/></w:pPr></w:p>')
  continue
 }
 if($line.Trim()) {
  $style='Normal'; $text=$line
  if($line -match '^(#{1,4})\s+(.+)$') { $style=switch($Matches[1].Length){1{'Title'} 2{'Heading1'} 3{'Heading2'} 4{'Heading3'}}; $text=$Matches[2] }
  [void]$body.Append((Para $text $style))
 }
 $i++
}
$document='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+$body.ToString()+'<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567"/><w:docGrid w:linePitch="312"/></w:sectPr></w:body></w:document>'
$styles=@'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="Microsoft YaHei"/><w:color w:val="000000"/><w:sz w:val="22"/><w:lang w:val="en-US" w:eastAsia="zh-CN"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="288" w:lineRule="auto"/><w:widowControl/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="0" w:after="140"/></w:pPr><w:rPr><w:b/><w:sz w:val="36"/><w:color w:val="000000"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="240" w:after="130"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="30"/><w:color w:val="000000"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="180" w:after="90"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:sz w:val="25"/><w:color w:val="000000"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="130" w:after="70"/><w:outlineLvl w:val="2"/></w:pPr><w:rPr><w:b/><w:sz w:val="22"/><w:color w:val="000000"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="TableText"><w:name w:val="Table Text"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="0" w:after="0" w:line="264" w:lineRule="auto"/></w:pPr><w:rPr><w:sz w:val="20"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="TableHeader"><w:name w:val="Table Header"/><w:basedOn w:val="TableText"/><w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:b/></w:rPr></w:style>
</w:styles>
'@
$types='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>'
$rels='<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>'
$docRels='<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'
$core='<?xml version="1.0" encoding="UTF-8"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>户外健身活动与共享装备协同调度平台软件需求规格说明书</dc:title><dc:subject>Week 8 Lab SRS</dc:subject></cp:coreProperties>'
$files=@{'[Content_Types].xml'=$types; '_rels/.rels'=$rels; 'word/document.xml'=$document; 'word/styles.xml'=$styles; 'word/_rels/document.xml.rels'=$docRels; 'docProps/core.xml'=$core}
$stream=[System.IO.File]::Open($target,[System.IO.FileMode]::Create)
$zip=[System.IO.Compression.ZipArchive]::new($stream,[System.IO.Compression.ZipArchiveMode]::Create)
try { foreach($name in $files.Keys) { [xml]$check=$files[$name]; $entry=$zip.CreateEntry($name); $writer=[System.IO.StreamWriter]::new($entry.Open(),$utf8); $writer.Write($files[$name]); $writer.Dispose() } } finally {$zip.Dispose();$stream.Dispose()}
Write-Output $target
Write-Output ('Text characters: '+(($lines -join "`n").Length))
