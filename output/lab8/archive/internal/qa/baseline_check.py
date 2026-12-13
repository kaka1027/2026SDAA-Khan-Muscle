from pathlib import Path
from zipfile import ZipFile
from lxml import etree
import json, re, hashlib

root = Path(r'D:\unSAD\output\srs')
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
results = {}
for v in ('a','b','s'):
    path = root/'final'/v/f'Lab8_SRS_{v}_baseline.docx'
    with ZipFile(path) as z:
        xml = etree.fromstring(z.read('word/document.xml'))
        styles = etree.fromstring(z.read('word/styles.xml'))
    paras = [''.join(p.xpath('.//w:t/text()', namespaces=ns)) for p in xml.xpath('.//w:p', namespaces=ns)]
    defs=[]
    active=False
    for p in xml.xpath('./w:body/w:p',namespaces=ns):
        txt=''.join(p.xpath('.//w:t/text()',namespaces=ns))
        sty=p.xpath('./w:pPr/w:pStyle/@w:val',namespaces=ns)
        if sty and sty[0].lower().startswith('heading'):
            active='Functional requirements' in txt
        elif active:
            defs.extend(re.findall(r'(?<![\w-])FR-(\d+)\s*[【（(]',txt) if v in ('a','b') else re.findall(r'^FR-(\d+)\b',txt))
    expected={f'{n:02}' for n in range(1,32 if v=='b' else 31)}
    required=[f'{c}.{s}' for c,n in ((1,6),(2,7),(3,4),(5,6)) for s in range(1,n+1)]
    missing=[h for h in required if not any(re.match(re.escape(h)+r'\s',p) for p in paras)]
    source=(root/'source'/v/'content.md').read_text(encoding='utf-8-sig')
    clean=[]
    for line in source.splitlines():
        if not line.strip():continue
        if line.startswith('|'):
            if re.match(r'^\|[\s:|\-]+$',line):continue
            clean.extend(c.strip() for c in line.strip('|').split('|'))
        else:
            clean.append(re.sub(r'^(?:#{1,4}\s+|@title |@subtitle )','',line))
    missing_source=[t for t in clean if t not in paras]
    flags=[p for p in paras if re.search(r'待决|尚未确认|尚待确认|未获.*批准|决策清单|G0[1-7]|D-B0',p)]
    results[v]={'missing_template_sections':missing,'FR_count':len(defs),
        'missing_FR':sorted(expected-set(defs)),
        'duplicate_FR':sorted({n for n in defs if defs.count(n)>1}),
        'missing_source_text':missing_source,'review_flags':flags,
        'east_asian_fonts':sorted(set(styles.xpath('//w:rFonts/@w:eastAsia',namespaces=ns))),
        'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    assert not missing and not missing_source and set(defs)==expected and len(defs)==len(expected), results[v]
originals=json.loads((root/'internal/qa/baseline_input_hashes.json').read_text(encoding='utf-8-sig'))
results['all_prior_docx_unchanged']=all(hashlib.sha256(Path(x['Path']).read_bytes()).hexdigest().upper()==x['Hash'] for x in originals)
assert results['all_prior_docx_unchanged']
(root/'internal/qa/baseline_check.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(results,ensure_ascii=False,indent=2))
