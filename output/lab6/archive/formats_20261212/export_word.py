"""Convert the current Lab report HTML into editable Word documents."""

import argparse
import re
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.shared import Mm, Pt, RGBColor
from lxml import html
from PIL import Image


OUTPUT = Path(__file__).resolve().parents[3]
ARCHIVE = 'formats_20261212'
REPORTS = {
    6: ('Lab6_Project_Statement', 'submission_20261212/lab6.html'),
    7: ('Lab7_4plus1_Architecture', '20261212/report.html'),
    8: ('Lab8_Software_Requirements', 'submission_20261212/lab8.html'),
    9: ('Lab9_Database_Design', 'submission_20261212/lab9.html'),
    11: ('Lab11_GUI_MVC_Implementation', 'submission_20261212/lab11.html'),
}
FONT = 'Microsoft YaHei'
MONO = 'Consolas'
INK = '20292D'
MUTED = '475B61'


def xml(tag, **attributes):
    element = OxmlElement(f'w:{tag}')
    for key, value in attributes.items():
        element.set(qn(f'w:{key}'), str(value))
    return element


def set_font(font, properties, name=FONT, size=None, color=None, bold=None):
    font.name = name
    properties.rFonts.set(qn('w:eastAsia'), FONT)
    if size is not None:
        font.size = Pt(size)
    if color is not None:
        font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        font.bold = bold


def field(paragraph, code):
    run = paragraph.add_run()
    run._r.append(xml('fldChar', fldCharType='begin'))
    instruction = xml('instrText')
    instruction.set(qn('xml:space'), 'preserve')
    instruction.text = f' {code} '
    run._r.append(instruction)
    run._r.append(xml('fldChar', fldCharType='end'))


def compact(text):
    return re.sub(r'[\t\r\n ]+', ' ', text or '')


class Report:
    def __init__(self, lab):
        self.lab = lab
        basename, source = REPORTS[lab]
        self.lab_path = OUTPUT / f'lab{lab}'
        self.resources = self.lab_path / 'archive' / ARCHIVE
        self.source = self.lab_path / 'archive' / source
        self.target = self.lab_path / f'{basename}.docx'
        self.tree = html.fromstring(self.source.read_text(encoding='utf-8-sig'))
        self.root = (self.tree.xpath('//main') or self.tree.xpath('//body'))[0]
        self.title = self.root.xpath('.//h1')[0].text_content().strip()
        self.document = Document()
        self.page_start = False
        self.seen_title = False
        self.er_index = 0
        self.width = 178 if lab in (7, 9) else 174
        self.configure()

    def configure(self):
        doc = self.document
        section = doc.sections[0]
        section.page_width = Mm(210)
        section.page_height = Mm(297)
        section.left_margin = section.right_margin = Mm((210 - self.width) / 2)
        section.top_margin = Mm(16)
        section.bottom_margin = Mm(17)
        section.footer_distance = Mm(8)
        doc.core_properties.title = self.title
        doc.core_properties.subject = f'Lab {self.lab}'
        doc.core_properties.author = ''
        doc.core_properties.keywords = f'Lab {self.lab}'
        doc.settings.element.append(xml('updateFields', val='true'))

        def style(name, size, *, color=INK, bold=False, before=0, after=0, line=1.22,
                  keep=False, font=FONT):
            if name not in doc.styles:
                doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH).base_style = doc.styles['Normal']
            item = doc.styles[name]
            set_font(item.font, item.element.get_or_add_rPr(), font, size, color, bold)
            fmt = item.paragraph_format
            fmt.space_before = Pt(before)
            fmt.space_after = Pt(after)
            fmt.line_spacing = line
            fmt.widow_control = True
            fmt.keep_with_next = keep
            fmt.keep_together = keep
            fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT
            props = item.element.get_or_add_pPr()
            border = props.find(qn('w:pBdr'))
            if border is not None:
                props.remove(border)
            return item

        compact_report = self.lab in (7, 9)
        style('Normal', 10.5 if self.lab in (6, 8) else 10,
              after=4 if compact_report else 5, line=1.14 if compact_report else 1.22)
        style('Title', 25, color='000000', bold=True, after=9, line=1.15, keep=True)
        style('Heading 1', 15, color='000000', bold=True, before=10, after=6, line=1.14, keep=True)
        style('Heading 2', 11.5, color='000000', bold=True, before=8, after=4, line=1.15, keep=True)
        style('Heading 3', 10.5, color='000000', bold=True, before=5, after=2, line=1.15, keep=True)
        style('Report Label', 9, color=MUTED, bold=True, after=6, keep=True)
        style('Report Project', 13, color='000000', bold=True, after=8, keep=True)
        style('Report Small', 9, color=MUTED, after=5)
        style('Report Summary', 10, after=6)
        style('Report Requirement', 10.5, after=5).paragraph_format.keep_together = True
        style('Report Rule', 9.5, after=4, keep=True)
        style('Report Caption', 9, color=MUTED, before=2, after=6, line=1.14)
        style('Report Figure', 9, before=4, after=0, line=1.0, keep=True)
        style('Report Table', 9.3 if self.lab == 7 else 9.5, line=1.10 if compact_report else 1.16)
        style('Report Field', 9, line=1.12)
        style('Report Code', 9.5, before=1, after=6, font=MONO)
        for name, size in (('List Bullet', 10), ('List Number', 10)):
            style(name, size, after=3, line=1.18).paragraph_format.keep_together = True
        style('Footer', 8, color=MUTED, line=1.0)
        footer = section.footer.paragraphs[0]
        footer.style = 'Footer'
        footer.paragraph_format.tab_stops.add_tab_stop(Mm(self.width), WD_TAB_ALIGNMENT.RIGHT)
        footer.add_run(f'Lab {self.lab} / {self.title}\t')
        field(footer, 'PAGE')
        footer.add_run(' / ')
        field(footer, 'NUMPAGES')

    def paragraph(self, style='Normal', parent=None):
        if parent is None:
            paragraph = self.document.add_paragraph(style=style)
            if self.page_start:
                paragraph.paragraph_format.page_break_before = True
                self.page_start = False
            return paragraph
        if len(parent.paragraphs) == 1 and not parent.paragraphs[0].text and not parent.paragraphs[0].runs:
            paragraph = parent.paragraphs[0]
            paragraph.style = style
            return paragraph
        return parent.add_paragraph(style=style)

    def inline(self, node, paragraph, *, bold=False, italic=False, code=False):
        def append(value):
            if not value:
                return
            run = paragraph.add_run(compact(value))
            if bold:
                run.bold = True
            if italic:
                run.italic = True
            if code:
                set_font(run.font, run._r.get_or_add_rPr(), MONO)

        append(node.text.strip('\r\n') if node.text else '')
        for child in node:
            if child.tag == 'br':
                paragraph.add_run().add_break()
            elif child.tag == 'a':
                link = xml('hyperlink')
                link.set(qn('r:id'), paragraph.part.relate_to(
                    child.get('href'), RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
                run = xml('r')
                properties = xml('rPr')
                properties.append(xml('rStyle', val='Hyperlink'))
                properties.append(xml('color', val='265A65'))
                properties.append(xml('u', val='single'))
                run.append(properties)
                value = xml('t')
                value.text = child.text_content()
                run.append(value)
                link.append(run)
                paragraph._p.append(link)
            elif isinstance(child.tag, str):
                self.inline(child, paragraph, bold=bold or child.tag in ('strong', 'b'),
                            italic=italic or child.tag in ('em', 'i'), code=code or child.tag == 'code')
            append(child.tail)

    def table_geometry(self, table, widths, *, border=True, dense=False):
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        for index, width in enumerate(widths):
            table.columns[index].width = Mm(width)
            for cell in table.columns[index].cells:
                cell.width = Mm(width)
        props = table._tbl.tblPr
        margin = xml('tblCellMar')
        vertical_padding = 48 if dense or self.lab == 7 else 74
        for side, twips in (('top', vertical_padding), ('bottom', vertical_padding),
                            ('left', 80 if dense else 105), ('right', 80 if dense else 105)):
            margin.append(xml(side, w=twips, type='dxa'))
        props.append(margin)
        borders = xml('tblBorders')
        for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            borders.append(xml(side, val='single' if border else 'nil', sz=5, color='D0DADD'))
        props.append(borders)
        for row in table.rows:
            row._tr.get_or_add_trPr().append(xml('cantSplit'))

    def table_widths(self, node, columns):
        classes = node.get('class', '').split()
        if 'fields' in classes:
            return [26, 8, 8, 24, 34]
        if 'summary' in classes:
            return [28, 72]
        declared = []
        for col in node.xpath('./colgroup/col'):
            match = re.search(r'width:\s*([\d.]+)%', col.get('style', ''))
            declared.append(float(match[1]) if match else None)
        if len(declared) == columns:
            missing = declared.count(None)
            remaining = 100 - sum(value or 0 for value in declared)
            return [remaining / missing if value is None else value for value in declared]
        if columns == 3 and 'meta' in classes:
            return [24, 44, 32]
        return [100 / columns] * columns

    def table(self, node):
        rows = node.xpath('./thead/tr|./tbody/tr|./tr|./tfoot/tr')
        columns = sum(int(cell.get('colspan', 1)) for cell in rows[0].xpath('./th|./td'))
        classes = node.get('class', '').split()
        dense = 'fields' in classes or 'dense' in classes or self.lab == 11
        table = self.document.add_table(rows=len(rows), cols=columns)
        widths = [self.width * share / 100 for share in self.table_widths(node, columns)]
        self.table_geometry(table, widths, dense=dense or self.lab == 9)
        occupied = set()
        for row_index, row in enumerate(rows):
            header = all(cell.tag == 'th' for cell in row.xpath('./th|./td'))
            if header:
                table.rows[row_index]._tr.get_or_add_trPr().append(xml('tblHeader', val='true'))
            column = 0
            for source in row.xpath('./th|./td'):
                while (row_index, column) in occupied:
                    column += 1
                span_x = int(source.get('colspan', 1))
                span_y = int(source.get('rowspan', 1))
                cell = table.cell(row_index, column)
                if span_x > 1 or span_y > 1:
                    cell = cell.merge(table.cell(row_index + span_y - 1, column + span_x - 1))
                for y in range(row_index, row_index + span_y):
                    for x in range(column, column + span_x):
                        occupied.add((y, x))
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
                properties = cell._tc.get_or_add_tcPr()
                if header or row_index % 2 == 0:
                    properties.append(xml('shd', val='clear', fill='E9F0F1' if header else 'F6F9F9'))
                paragraph = cell.paragraphs[0]
                paragraph.style = 'Report Field' if dense else 'Report Table'
                paragraph.paragraph_format.keep_with_next = header
                paragraph._p.get_or_add_pPr().append(xml('wordWrap', val='false'))
                self.inline(source, paragraph, bold=header or (column == 0 and 'fields' not in classes),
                            code='fields' in classes and not header and column in (0, 1, 3))
                column += span_x
        if 'fields' in classes:
            trailing = self.document.add_paragraph()
            trailing.paragraph_format.space_after = Pt(0)
            trailing.paragraph_format.line_spacing = Pt(3)
            trailing.add_run(' ').font.size = Pt(3)

    def figure(self, node, *, parent=None, max_width=None, max_height=None):
        classes = node.get('class', '').split()
        image = node.find('img')
        if 'diagram' in classes:
            path = self.resources / 'mvc-reservation.png'
            alt = node.find('figcaption').text_content()
        elif node.find('svg') is not None:
            path = self.resources / 'images' / f'er-{self.er_index}.png'
            self.er_index += 1
            alt = node.find('h3').text_content()
            self.block(node.find('h3'))
        else:
            path = self.source.parent / image.get('src')
            if path.suffix == '.svg':
                path = path.with_suffix('.png')
            alt = image.get('alt', '')
        if 'role-shot' in classes:
            max_width, max_height = 144, 86
        height_hint = re.search(r'--figure-height:(\d+)mm', node.get('style', ''))
        if height_hint:
            max_height = int(height_hint[1])
            if path.stem in ('fig04-governance-classes', 'fig07a-reservation-sequence',
                             'fig08-component', 'fig09-deployment'):
                max_height -= 12
        with Image.open(path) as picture:
            pixel_width, pixel_height = picture.size
        width = max_width or self.width
        if max_height:
            width = min(width, max_height * pixel_width / pixel_height)
        paragraph = self.paragraph('Report Figure', parent)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        shape = paragraph.add_run().add_picture(str(path), width=Mm(width))
        shape._inline.docPr.set('descr', alt)
        caption = node.find('figcaption')
        if caption is not None:
            paragraph = self.paragraph('Report Caption', parent)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            self.inline(caption, paragraph)

    def block(self, node, *, container=''):
        tag = node.tag
        classes = node.get('class', '').split()
        if not isinstance(tag, str) or tag == 'footer' or 'footer' in classes:
            return
        if 'new-page' in classes:
            self.page_start = True
        if tag in ('h1', 'h2', 'h3'):
            if not self.seen_title and tag == 'h1':
                style = 'Title'
                self.seen_title = True
            else:
                depth = int(tag[1])
                if self.lab in (6, 7, 9):
                    depth -= 1
                style = f'Heading {max(1, depth)}'
            self.inline(node, self.paragraph(style))
        elif tag == 'figure':
            self.figure(node)
        elif tag == 'table':
            self.table(node)
        elif tag in ('ol', 'ul'):
            for number, item in enumerate(node.xpath('./li'), 1):
                if tag == 'ol':
                    # Explicit starts preserve the numbering of each independent HTML list.
                    paragraph = self.paragraph()
                    paragraph.paragraph_format.left_indent = Mm(6)
                    paragraph.paragraph_format.first_line_indent = Mm(-6)
                    paragraph.paragraph_format.tab_stops.add_tab_stop(Mm(6))
                    paragraph.paragraph_format.space_after = Pt(3)
                    paragraph.paragraph_format.keep_together = True
                    paragraph.add_run(f'{number}.\t')
                else:
                    paragraph = self.paragraph('List Bullet')
                self.inline(item, paragraph)
        elif tag == 'pre':
            paragraph = self.paragraph('Report Code')
            paragraph._p.get_or_add_pPr().append(xml('shd', val='clear', fill='EDF3F4'))
            paragraph.add_run(node.text_content())
        elif 'pair' in classes:
            table = self.document.add_table(rows=1, cols=2)
            self.table_geometry(table, [self.width / 2] * 2, border=False)
            for figure, cell in zip(node.xpath('./figure'), table.rows[0].cells, strict=True):
                self.figure(figure, parent=cell, max_width=self.width / 2 - 6, max_height=109)
        elif tag == 'p' or (tag == 'div' and not len(node)):
            if {'label', 'eyebrow'} & set(classes):
                style = 'Report Label'
            elif 'project' in classes:
                style = 'Report Project'
            elif {'small', 'muted', 'reference', 'references', 'meta'} & set(classes) or container == 'refs':
                style = 'Report Small'
            elif 'req' in classes:
                style = 'Report Requirement'
            elif container == 'dictionary':
                style = 'Report Rule'
            elif container == 'summary':
                style = 'Report Summary'
            else:
                style = 'Normal'
            paragraph = self.paragraph(style)
            if container == 'summary':
                paragraph._p.get_or_add_pPr().append(xml('shd', val='clear', fill='EDF3F4'))
            self.inline(node, paragraph)
        elif tag in ('div', 'article', 'section', 'header'):
            for child in node:
                self.block(child, container=node.get('class', ''))
        else:
            raise ValueError(f'Unprocessed element {tag} in {self.source}')

    def build(self):
        for index, element in enumerate(self.root):
            if index and self.lab in (6, 7, 11) and element.get('class') in ('sheet', 'page'):
                self.page_start = True
            self.block(element)
        self.document.save(self.target)
        print(f'Lab {self.lab}: {self.target.name}, {len(self.document.tables)} tables, '
              f'{len(self.document.inline_shapes)} figures')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('labs', nargs='*', type=int, choices=REPORTS)
    selected = parser.parse_args().labs
    for number in selected or REPORTS:
        Report(number).build()
