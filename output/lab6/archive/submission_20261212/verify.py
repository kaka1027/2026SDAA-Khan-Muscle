import sys
from pathlib import Path

import fitz


def verify(pdf_path):
    with fitz.open(pdf_path) as document:
        assert len(document) == 3, f"Expected 3 pages, got {len(document)}"
        for page in document:
            index = page.number + 1
            assert abs(page.rect.width - 595.28) <= 2
            assert abs(page.rect.height - 841.89) <= 2
            assert f"{index} / 3" in page.get_text()
            assert "\ufffd" not in page.get_text()

            blocks = [block for block in page.get_text("blocks") if block[6] == 0]
            assert all(48 < block[0] and block[2] < page.rect.width - 48 for block in blocks)
            body_blocks = [block for block in blocks if not block[0] > page.rect.width * .85 and "Lab 6 /" not in block[4]]
            assert max(block[3] for block in body_blocks) < page.rect.height - 42, (
                index, max(block[3] for block in body_blocks)
            )
            page.get_pixmap(matrix=fitz.Matrix(1.55, 1.55), alpha=False).save(
                pdf_path.parent / f"page-{index}.png"
            )

        full_text = "".join(page.get_text() for page in document)
        compact_text = "".join(full_text.split())
        for phrase in (
            "户外健身活动与共享装备协同调度平台", "选题说明", "问题陈述",
            "Ideal", "Reality", "Consequences", "Proposal", "范围外与线下责任",
            "完整可运行系统", "独立预约保留", "管辖领队", "实际交回、录入和验收",
            "再次借出前须完成验收",
            "SRSAv1.3全部P0、P1需求",
        ):
            assert phrase in compact_text, f"Missing expected wording: {phrase}"
        for phrase in ("不要求交付完整软件", "待填写", "SRS_draft_v1"):
            assert phrase not in compact_text

        (pdf_path.parent / "extracted.txt").write_text(full_text, encoding="utf-8")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
