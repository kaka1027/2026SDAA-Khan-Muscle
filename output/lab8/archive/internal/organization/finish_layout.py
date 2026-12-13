from pathlib import Path
import re,json,hashlib
root=Path(r'D:\unSAD')
srs=root/'output/srs'
for v in 'abs':
    p=srs/f'source/{v}/build.ps1'
    text=p.read_text(encoding='utf-8-sig')
    text=text.replace(f"'{srs}/source/{v}'".replace('/','\\'),'$PSScriptRoot')
    text=text.replace(f"'{srs}/final/{v}/Lab8_SRS_{v}_baseline.docx'".replace('/','\\'),f"(Join-Path $PSScriptRoot '..\\..\\final\\{v}\\Lab8_SRS_{v}_baseline.docx')")
    if v=='a':text=text.replace("Join-Path $buildDir 'package'","Join-Path $PSScriptRoot '..\\..\\internal\\baseline_a\\package'")
    p.write_text(text,encoding='utf-8-sig')

manifest=json.loads((srs/'internal/organization/move_manifest.json').read_text(encoding='utf-8'))
binary=[e for e in manifest if Path(e['new']).suffix.lower() not in ('.md','.ps1','.py','.json','.txt')]
assert all(hashlib.sha256(Path(e['new']).read_bytes()).hexdigest()==e['sha256'] for e in binary)
broken=[];links=0
for p in [root/'README.md',*srs.rglob('*.md')]:
    text=p.read_text(encoding='utf-8-sig')
    for href in re.findall(r'\[[^\]]*\]\(([^)]+)\)',text):
        href=href.strip('<>')
        if re.match(r'^[a-z]+://|^#',href,re.I):continue
        href=href.split('#')[0]
        if href.startswith('/D:'):href=href[1:]
        target=Path(href) if Path(href).is_absolute() else p.parent/href
        links+=1
        if not target.exists():broken.append({'file':str(p),'link':href})
report={'binary_files_verified_unchanged':len(binary),'markdown_links_checked':links,'broken_links':broken}
(srs/'internal/organization/layout_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
