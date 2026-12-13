import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

root = Path('D:/unSAD/output/lab8')
with zipfile.ZipFile(root / 'Lab8_SRS_a_concise.docx') as doc:
    tree = ET.fromstring(doc.read('word/document.xml'))
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
paragraphs = [''.join(t.text or '' for t in p.findall('.//w:t', ns)) for p in tree.findall('.//w:p', ns)]
source = (root / 'archive/source/a_concise/content.md').read_text(encoding='utf-8')
requirements = [p for p in paragraphs if p.startswith(('FR-', 'NFR-'))]
missing = [p for p in requirements if p not in source]
print(f'DOCX requirement paragraphs: {len(requirements)}; absent verbatim from source: {len(missing)}')
for p in missing:
    print(p)
(root / 'archive/alignment_20261119/before/concise_docx_audit.txt').write_text('\n'.join(paragraphs), encoding='utf-8')
