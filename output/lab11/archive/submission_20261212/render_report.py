"""Print the reviewed HTML and render its PDF for visual inspection."""
from pathlib import Path

import fitz
from PIL import Image, ImageOps
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parent
QA = ROOT / 'qa'
REPORT = ROOT / 'Lab11_GUI_MVC_Implementation.pdf'


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge', headless=True)
        page = browser.new_page()
        page.goto((ROOT / 'lab11.html').as_uri(), wait_until='load')
        assert page.locator('img').evaluate_all('imgs => imgs.every(img => img.complete && img.naturalWidth > 0)')
        page.pdf(path=str(REPORT), print_background=True, prefer_css_page_size=True)
        browser.close()

    with fitz.open(REPORT) as report:
        assert len(report) == 5, f'Unexpected page count: {len(report)}'
        assert '图形界面与 MVC 实现' in report[0].get_text()
        assert '复验结果与需求差异' in report[4].get_text()
        preview = Image.new('RGB', (360 * len(report), 530), '#e5ebe7')
        for index, page in enumerate(report):
            number = index + 1
            assert f'{number} / {len(report)}' in page.get_text()
            assert '\ufffd' not in page.get_text()
            for block in page.get_text('blocks'):
                assert page.rect.contains(fitz.Rect(*block[:4])), (number, block)
            path = QA / f'report-page-{number:02}.png'
            page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False).save(path)
            with Image.open(path) as image:
                thumb = ImageOps.contain(image, (346, 510))
                preview.paste(thumb, (7 + 360 * index, 10))
        preview.save(QA / 'report-contact.png')
    print(f'{REPORT.name}: 5 pages printed and checked for text bounds and page labels.')


if __name__ == '__main__':
    main()
