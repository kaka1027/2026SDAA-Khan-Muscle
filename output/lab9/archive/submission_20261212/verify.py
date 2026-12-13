from pathlib import Path
import sys

import fitz
from PIL import Image, ImageDraw

from build import read_schema


pdf = Path(sys.argv[1])
document = fitz.open(pdf)
page_text = []
thumbnails = []
for index, page in enumerate(document, start=1):
    text = page.get_text()
    page_text.append(text)
    assert f"{index} / {len(document)}" in text, (index, text[-50:])
    assert len(text) > 120, (index, "Possible blank page")
    assert "\ufffd" not in text, index
    for block in page.get_text("blocks"):
        left, top, right, bottom = block[:4]
        assert 39 <= left < right <= page.rect.width - 39, (index, block)
        assert 39 <= top < bottom <= page.rect.height - 10, (index, block)
    raster = page.get_pixmap(matrix=fitz.Matrix(1.3, 1.3), alpha=False)
    raster.save(pdf.parent / f"page-{index:02d}.png")
    thumb = Image.frombytes("RGB", (raster.width, raster.height), raster.samples)
    thumb.thumbnail((218, 308))
    thumbnails.append(thumb)

full_text = "\n".join(page_text)
for phrase in (
    "集中式关系数据库",
    "实体关系图",
    "数据字典",
    "状态、事务与索引",
    "需求追踪与数据库检查",
    "户外健身活动与共享装备协同调度平台",
    "集中数据库核心关联",
):
    assert phrase in full_text, phrase
for name, table in read_schema().items():
    assert name in full_text, name
    for field in table["fields"]:
        assert field[0] in full_text, (name, field[0])
for number in range(1, 7):
    assert f"图 {number}" in full_text, number

for start in range(0, len(thumbnails), 12):
    batch = thumbnails[start:start + 12]
    sheet = Image.new("RGB", (940, 336 * ((len(batch) + 3) // 4)), "#e5eaeb")
    draw = ImageDraw.Draw(sheet)
    for offset, thumbnail in enumerate(batch):
        x, y = divmod(offset, 4)
        sheet.paste(thumbnail, (235 * y + 8, 336 * x + 8))
        draw.text((235 * y + 8, 336 * x + 317), f"Page {start + offset + 1}", fill="black")
    sheet.save(pdf.parent / f"contact-{start // 12 + 1}.png")

(pdf.parent / "extracted.txt").write_text(full_text, encoding="utf-8")
print(f"Verified {len(document)} pages, 7 ER diagrams and all schema field names.")
