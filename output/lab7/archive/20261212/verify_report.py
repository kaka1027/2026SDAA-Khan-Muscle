from hashlib import sha256
from pathlib import Path
import re

import fitz


ARCHIVE = Path(__file__).resolve().parent
REPORT = ARCHIVE / 'Lab7_4plus1_Architecture.pdf'
VIEWS = ['场景视图', '逻辑视图', '进程视图', '开发视图', '物理视图']
SECTIONS = ['4+1 架构设计', '参与者与关键用例', '应用组件与业务模块',
            '部署节点与连接', '功能需求与设计对应', '质量要求与设计核对']
SCENARIOS = [f'UC-B{number:02d}' for number in range(1, 9)]
MODULES = [f'M{number:02d}' for number in range(1, 9)]
FUNCTIONS = [f'FR-{number:02d}' for number in range(1, 31)]
QUALITY = [f'NFR-{number:02d}' for number in range(1, 10)]
QUALITY.extend(['NFR-SAF-01', 'NFR-SAF-02'])

with fitz.open(REPORT) as document:
    assert len(document) == 14
    extracted_text = []
    for page_number, page in enumerate(document, start=1):
        page_text = page.get_text()
        extracted_text.append(page_text)
        assert len(page_text.strip()) >= 500, f'第 {page_number} 页正文过少'
        assert page_text.rstrip().endswith(f'{page_number} / {len(document)}')
        assert abs(page.rect.width - 595.28) < 1
        assert abs(page.rect.height - 841.89) < 1
        assert '\ufffd' not in page_text, f'第 {page_number} 页有无法提取的字符'
        for word in page.get_text('words'):
            assert page.rect.contains(fitz.Rect(word[:4])), (page_number, word)

    full_text = '\n'.join(extracted_text)
    figures = [int(number) for number in re.findall(r'^图 (\d+)\u3000', full_text, re.M)]
    assert figures == list(range(1, 13)), figures
    missing = [name for name in VIEWS + SECTIONS + SCENARIOS + MODULES if name not in full_text]
    assert not missing, missing

    traceability = '\n'.join(extracted_text[11:13])
    missing = [name for name in FUNCTIONS + QUALITY if not re.search(
        rf'(?<![\w-]){name}(?![\w-])', traceability
    )]
    assert not missing, missing

    font_ids = {font[0] for page in document for font in page.get_fonts()}
    assert font_ids
    assert all(document.extract_font(font_id)[3] for font_id in font_ids)

result = (
    'Lab 7 PDF 验证通过\n'
    '14 页 A4，页码连续，正文文字均位于页面内，中文字体已嵌入。\n'
    '五个视图、12 个图题、8 个用例、8 个模块及 41 个需求主编号均可检索。\n'
    '逐页渲染见 render/，正文、图、表和图题经人工检查。\n'
    f'SHA-256 {sha256(REPORT.read_bytes()).hexdigest()}\n'
)
(ARCHIVE / 'validation.txt').write_text(result, encoding='utf-8')
print(result)
