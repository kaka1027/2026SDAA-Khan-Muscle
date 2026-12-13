"""Check every numbered requirement and prepare inspection images."""

from collections import Counter
from pathlib import Path
import re

import fitz
from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
PDF = HERE / 'Lab8_SRS_proof.pdf'
VISUAL = HERE / 'visual'
REQUIREMENT = re.compile(r'(?m)^((?:FR-\d+|NFR-(?:SAF-)?\d+)(?:\.\d+)*【P[01]】)')


def verify():
    source = (HERE / 'submission_source.md').read_text(encoding='utf-8')
    source_ids = Counter(REQUIREMENT.findall(source))
    VISUAL.mkdir(exist_ok=True)
    with fitz.open(PDF) as document:
        assert 10 <= len(document) <= 17
        extracted = []
        for index, page in enumerate(document, start=1):
            assert abs(page.rect.width - 595.28) < 2
            assert abs(page.rect.height - 841.89) < 2
            text = page.get_text()
            extracted.append(text)
            assert f'{index} / {len(document)}' in text
            assert len(text.splitlines()) > 12
            assert '\ufffd' not in text
            for x0, y0, x1, y1, *_ in page.get_text('blocks'):
                assert 47 < x0 < x1 < page.rect.width - 47 and 38 < y0 < y1 < page.rect.height - 12
            page.get_pixmap(matrix=fitz.Matrix(1.6, 1.6), alpha=False).save(VISUAL / f'page-{index:02}.png')
        text = '\n'.join(extracted)
        assert len(source_ids) == 95
        pdf_ids = Counter(REQUIREMENT.findall(text))
        assert pdf_ids == source_ids, (source_ids - pdf_ids, pdf_ids - source_ids)
        assert not any(value in text for value in ('output/lab8/archive', '待填写', '不要求交付完整软件'))
        for heading in ('Introduction', 'Overall Description', 'External Interface Requirements', 'System Features', 'Other Nonfunctional Requirements'):
            assert heading in text
        (VISUAL / 'extracted.txt').write_text(text, encoding='utf-8')
        for start in range(0, len(document), 4):
            overview = Image.new('RGB', (1000, 1420), '#dce2e4')
            draw = ImageDraw.Draw(overview)
            for offset in range(min(4, len(document) - start)):
                number = start + offset + 1
                with Image.open(VISUAL / f'page-{number:02}.png') as image:
                    image.thumbnail((484, 686))
                    x, y = (offset % 2) * 500 + 8, (offset // 2) * 710 + 6
                    overview.paste(image, (x, y))
                    draw.text((x, y + 690), str(number), fill='black')
            overview.save(VISUAL / f'contact-{start + 1:02}.png')
        print(f'Lab 8 verified: {len(document)} A4 pages, {len(pdf_ids)} numbered requirements.')


if __name__ == '__main__':
    verify()
