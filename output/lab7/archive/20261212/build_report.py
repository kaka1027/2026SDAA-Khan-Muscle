from pathlib import Path

import fitz
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
DRAFT = ROOT / 'Lab7_4plus1_Architecture.pdf'
RENDER = ROOT / 'render'
RENDER.mkdir(exist_ok=True)
CHROME = Path('C:/Program Files/Google/Chrome/Application/chrome.exe')

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=str(CHROME))
    page = browser.new_page()
    page.goto((ROOT / 'report.html').as_uri())
    page.evaluate('document.fonts.ready')
    missing = page.locator('img').evaluate_all('(images) => images.filter(i => !i.complete || !i.naturalWidth).map(i => i.src)')
    if missing:
        raise RuntimeError(f'Missing diagram: {missing}')
    page.pdf(
        path=DRAFT, format='A4', print_background=True, prefer_css_page_size=True,
        margin={'top': '16mm', 'bottom': '17mm', 'left': '17mm', 'right': '17mm'},
        display_header_footer=True, header_template='<div></div>',
        footer_template='<div style="box-sizing:border-box;width:100%;padding:0 17mm;color:#50626f;'
        'font:9pt Microsoft YaHei;display:flex;justify-content:space-between"><span>Lab 7　4+1 架构设计</span>'
        '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>',
    )
    browser.close()

with fitz.open(DRAFT) as document:
    contact = Image.new('RGB', (1200, ((len(document) + 3) // 4) * 437), '#e5e9ec')
    draw = ImageDraw.Draw(contact)
    for index, page in enumerate(document, 1):
        page_text = page.get_text().strip()
        pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
        pix.save(RENDER / f'page-{index:02d}.png')
        thumb = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
        thumb.thumbnail((292, 421))
        x, y = (index - 1) % 4 * 300, (index - 1) // 4 * 437
        contact.paste(thumb, (x + 4, y + 14))
        draw.text((x + 4, y), str(index), fill='black')
        print(f'{index:02d}: {len(page_text)} characters | {page_text.splitlines()[:3]}')
    contact.save(RENDER / 'contact.png')
