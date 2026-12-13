"""按原始画布比例从 Lab 9 的 SVG 生成 Word 用高清图。"""

import json
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "submission_20261212"
TARGET = ROOT / "images"
SCALE = 3


def render():
    TARGET.mkdir(exist_ok=True)
    figures = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge")
        page = browser.new_page(device_scale_factor=SCALE)
        for number in range(7):
            source = SOURCE / f"er-{number}.svg"
            svg = source.read_text(encoding="utf-8")
            element = ElementTree.fromstring(svg)
            _, _, width, height = map(int, element.get("viewBox").split())
            page.set_viewport_size({"width": width, "height": height})
            page.set_content(
                '<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
                '<style>html,body{margin:0;background:white}svg{display:block}</style>'
                f"<body>{svg}</body></html>"
            )
            page.evaluate("document.fonts.ready")
            assert page.locator("svg").bounding_box() == {
                "x": 0, "y": 0, "width": width, "height": height
            }, source.name
            candidate = TARGET / f"{source.stem}.png"
            page.screenshot(path=candidate, animations="disabled")
            with Image.open(candidate) as image:
                assert image.size == (width * SCALE, height * SCALE)
                assert image.getpixel((0, 0))[:3] == (255, 255, 255)
                figures.append({"file": candidate.name, "width": image.width, "height": image.height})
        browser.close()
    (TARGET / "dimensions.json").write_text(
        json.dumps(figures, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for figure in figures:
        print(f'{figure["file"]}: {figure["width"]} x {figure["height"]}')


if __name__ == "__main__":
    render()
