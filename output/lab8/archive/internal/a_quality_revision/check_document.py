from pathlib import Path
import re, json, zipfile, hashlib
import xml.etree.ElementTree as ET

root=Path(__file__).resolve().parents[2]
source=root/'source/a/content.md'
docx=root/'final/a/Lab8_SRS_a_baseline.docx'
s=source.read_text(encoding='utf-8-sig')
pattern=r'^(FR-\d+(?:\.\d+)?|NFR-(?:SAF-)?\d+(?:\.\d+)?)\u3010P[01]\u3011'
ids=re.findall(pattern,s,re.M)
base=lambda t:t.split('.')[0]
expected={f'FR-{i:02}' for i in range(1,31)}|{f'NFR-{i:02}' for i in range(1,10)}|{'NFR-SAF-01','NFR-SAF-02'}
known=set(ids)|set(map(base,ids))
refs=set(re.findall(r'\b(?:FR-\d+(?:\.\d+)?|NFR-(?:SAF-)?\d+(?:\.\d+)?)\b',s))
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
with zipfile.ZipFile(docx) as z:
    for name in z.namelist():
        if name.endswith('.xml'):ET.fromstring(z.read(name))
    body=ET.fromstring(z.read('word/document.xml'))
    out=[''.join(t.text or '' for t in p.findall('.//w:t',ns)) for p in body.findall('.//w:p',ns)]
missing=[]
for line in s.splitlines():
    line=line.strip()
    if not line or re.fullmatch(r'[| :\-]+',line):continue
    parts=([v.strip() for v in line.strip('|').split('|')] if line.startswith('|') else [re.sub(r'^(?:@title |@subtitle |#{1,3} )','',line)])
    missing.extend(x for x in parts if x not in out)
trace=s.split('# \u9644\u5f55 B')[1]
traceids=set(re.findall(r'\b(?:FR-\d+|NFR-(?:SAF-)?\d+)\b',trace))
report={
    'main_requirement_count':len(set(map(base,ids))),
    'requirement_definition_count':len(ids),
    'duplicate_definitions':sorted(v for v in set(ids) if ids.count(v)>1),
    'missing_main_ids':sorted(expected-set(map(base,ids))),
    'undefined_references':sorted(refs-known),
    'unmapped_main_ids':sorted(expected-traceids),
    'source_text_not_in_docx':missing,
    'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
    'docx_sha256':hashlib.sha256(docx.read_bytes()).hexdigest(),
}
(Path(__file__).parent/'structural_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=True,indent=2))
assert all(not report[x] for x in ['duplicate_definitions','missing_main_ids','undefined_references','unmapped_main_ids','source_text_not_in_docx'])
