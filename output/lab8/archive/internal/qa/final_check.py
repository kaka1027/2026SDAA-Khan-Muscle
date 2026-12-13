from pathlib import Path
from zipfile import ZipFile
from lxml import etree
import json, re

root = Path(r'D:\unSAD\output\srs')
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
results = {}
for variant in ('a', 'b', 's'):
    path = root / f'Lab8_SRS_{variant}_optimized.docx'
    with ZipFile(path) as z:
        xml = etree.fromstring(z.read('word/document.xml'))
    paras = [''.join(p.xpath('.//w:t/text()', namespaces=ns)) for p in xml.xpath('.//w:p', namespaces=ns)]
    text = '\n'.join(paras)
    definitions = []
    in_requirements = False
    for p in xml.xpath('./w:body/w:p', namespaces=ns):
        paragraph = ''.join(p.xpath('.//w:t/text()', namespaces=ns))
        style = p.xpath('./w:pPr/w:pStyle/@w:val', namespaces=ns)
        if style and style[0].lower().startswith('heading'):
            in_requirements = 'Functional requirements' in paragraph
        elif in_requirements:
            definitions.extend(re.findall(r'(?<![\w-])FR-(\d+)\s*[【（(]', paragraph) if variant in ('a','b') else re.findall(r'^FR-(\d+)\b', paragraph))
    required = [f'{chapter}.{section}' for chapter, n in ((1,6),(2,7),(3,4),(5,6)) for section in range(1,n+1)]
    missing = [h for h in required if not any(re.match(re.escape(h)+r'\s', p) for p in paras)]
    expected = {f'{n:02}' for n in range(1,32 if variant=='b' else 31)}
    result = {'xml_valid': True, 'missing_template_sections':missing,
              'missing_FR_definitions': sorted(expected - set(definitions)),
              'functional_requirement_definitions':definitions,
              'duplicate_FR_definitions':sorted({n for n in definitions if definitions.count(n)>1}),
              'tables':len(xml.xpath('.//w:tbl',namespaces=ns)),
              'rendered_pages':len(list((root/f'work_{variant}'/'render').glob('page-*.png')))}
    results[variant] = result
print(json.dumps(results, ensure_ascii=False, indent=2))
(root/'qa'/'final_check.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
