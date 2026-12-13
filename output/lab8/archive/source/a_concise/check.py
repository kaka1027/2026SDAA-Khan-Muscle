from pathlib import Path
import re, json
from collections import Counter
from docx import Document
from docx.oxml.ns import qn
from pypdf import PdfReader

root = Path(__file__).resolve().parents[2]
src = Path(__file__).with_name('content.md').read_text(encoding='utf-8')
old = (root / 'source/a/content.md').read_text(encoding='utf-8-sig')
pattern = r'(?m)^((?:FR-\d+|NFR-(?:SAF-)?\d+)(?:\.\d+)*)【P[01]】'
ids = re.findall(pattern, src)
old_ids = re.findall(pattern, old)
assert len(ids) == len(set(ids)), 'Duplicate requirement IDs'
missing = [x for x in old_ids if not any(y == x or y.startswith(x + '.') for y in ids)]
assert not missing, missing
refs = re.findall(r'(?<![A-Z])(?:FR-\d+|NFR-(?:SAF-)?\d+)(?:\.\d+)*', src)
undefined = sorted({x for x in refs if not any(y == x or y.startswith(x + '.') for y in ids)})
assert not undefined, undefined
for chapter, count in [(1,6),(2,7),(3,4),(5,6)]:
    for section in range(1,count+1):
        assert re.search(rf'^## {chapter}\.{section} ',src,re.M)
for feature in range(1,8):
    for section in range(1,4):
        assert re.search(rf'^### 4\.{feature}\.{section} ',src,re.M)

expected=[]
for line in src.splitlines():
    line=line.strip()
    if not line or re.fullmatch(r'[| :\-]+',line): continue
    if line.startswith('|'):
        expected.extend(x.strip() for x in line.strip('|').split('|'))
    else:
        expected.append(re.sub(r'^(?:@title |@subtitle |@meta |#{1,3} )','',line))
doc=Document(root/'final/a/Lab8_SRS_a_concise.docx')
actual=[]
for block in doc.element.body:
    if block.tag==qn('w:p'):
        txt=''.join(block.itertext()) if False else ''.join(x.text or '' for x in block.iter(qn('w:t')))
        if txt: actual.append(txt)
    elif block.tag==qn('w:tbl'):
        for row in block.findall(qn('w:tr')):
            for cell in row.findall(qn('w:tc')):
                actual.append(''.join(x.text or '' for x in cell.iter(qn('w:t'))))
assert actual == expected, 'DOCX differs from source'
pdf=PdfReader(root/'internal/a_concise/render_final/Lab8_SRS_a_concise.pdf')
report={'requirement_definitions':len(ids),'original_definitions':len(old_ids),'all_original_ids_preserved_or_split':True,'duplicate_ids':False,'undefined_references':undefined,'template_sections_complete':True,'docx_matches_source':True,'original_source_characters':len(old),'concise_source_characters':len(src),'pages':len(pdf.pages)}
(root/'internal/a_concise/structural_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
for i,p in enumerate(pdf.pages,1):
    lines=p.extract_text().splitlines()
    print(f'Page {i}: {lines[:2]} ... {lines[-3:]}')
