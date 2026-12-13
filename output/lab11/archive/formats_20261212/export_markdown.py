from pathlib import Path
import re

from lxml import html


ARTIFACTS = Path(__file__).resolve().parent
LAB = ARTIFACTS.parents[1]
SOURCE = LAB / 'archive' / 'submission_20261212' / 'lab11.html'
TARGET = LAB / 'Lab11_GUI_MVC_Implementation.md'
SECTION_REFERENCES = {
    '对照第 2 页的调用链路': '对照“从界面操作到数据库写入”一节的调用链路',
    '具体差异列在第 5 页': '具体差异列在“复验结果与需求差异”一节',
}


def inline(element):
    parts = [element.text or '']
    for child in element:
        if child.tag == 'br':
            parts.append('<br>')
        elif child.tag == 'code':
            parts.append(f'`{child.text_content()}`')
        elif child.tag == 'a':
            parts.append(f'[{inline(child)}]({child.attrib["href"]})')
        else:
            raise ValueError(f'Unexpected inline element {child.tag!r}')
        parts.append(child.tail or '')
    value = re.sub(r'[ \t\r\n]+', ' ', ''.join(parts)).strip()
    for original, replacement in SECTION_REFERENCES.items():
        value = value.replace(original, replacement)
    return value


def table(element):
    rows = []
    spans = {}
    for row in element.xpath('./thead/tr|./tbody/tr'):
        cells = []
        source_cells = iter(row.xpath('./th|./td'))
        cell = next(source_cells, None)
        while cell is not None or len(cells) in spans:
            column = len(cells)
            if column in spans:
                value, remaining = spans.pop(column)
                if remaining > 1:
                    spans[column] = (value, remaining - 1)
            else:
                assert cell is not None
                value = inline(cell).replace('|', r'\|')
                remaining = int(cell.get('rowspan', '1')) - 1
                if remaining:
                    spans[column] = (value, remaining)
                cell = next(source_cells, None)
            cells.append(value)
        rows.append(cells)
    assert not spans and all(len(row) == len(rows[0]) for row in rows)
    rows.insert(1, ['---'] * len(rows[0]))
    return '\n'.join('| ' + ' | '.join(row) + ' |' for row in rows)


def figure(element):
    caption, = element.xpath('./figcaption')
    if element.get('class') == 'diagram':
        code = (ARTIFACTS / 'mvc-reservation.puml').read_text(encoding='utf-8').removesuffix('\n')
        diagram = f'```plantuml\n{code}\n```'
    else:
        image, = element.xpath('./img')
        path = (SOURCE.parent / image.attrib['src']).resolve()
        assert path.is_file(), path
        diagram = f'![{image.attrib["alt"]}]({path.relative_to(LAB).as_posix()})'
    return f'{diagram}\n\n**{inline(caption)}**'


def block(element, first_section):
    tag = element.tag
    if tag in ('h1', 'h2'):
        level = int(tag[1:]) + (not first_section)
        return f'{"#" * level} {inline(element)}'
    if tag == 'p':
        value = inline(element)
        return f'**{value}**' if element.get('class') in ('label', 'project') else value
    if tag == 'div':
        return '\n\n'.join(block(child, first_section) for child in element)
    if tag == 'ol':
        return '\n'.join(f'{i}. {inline(child)}' for i, child in enumerate(element.xpath('./li'), 1))
    if tag == 'pre':
        return f'```text\n{element.text_content()}\n```'
    if tag == 'table':
        return table(element)
    if tag == 'figure':
        return figure(element)
    raise ValueError(f'Unexpected report element {tag!r}')


def main():
    report = html.fromstring(SOURCE.read_text(encoding='utf-8'))
    sections = report.xpath('//main/section')
    blocks = [block(element, i == 0) for i, section in enumerate(sections) for element in section]
    markdown = '\n\n'.join(blocks) + '\n'
    assert markdown.count('```plantuml\n') == 1
    assert markdown.count('](archive/submission_20261212/qa/') == 4
    TARGET.write_text(markdown, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
