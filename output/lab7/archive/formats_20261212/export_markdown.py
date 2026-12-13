from pathlib import Path
import re

from lxml import html


LAB = Path(__file__).resolve().parents[2]
SOURCE = LAB / 'archive' / '20261212' / 'report.html'
TARGET = LAB / 'Lab7_4plus1_Architecture.md'


def plain_text(element):
    return re.sub(r'[ \t\r\n]+', ' ', element.text_content()).strip()


def table_markdown(element):
    rows = [
        [plain_text(cell).replace('|', r'\|') for cell in row.xpath('./th|./td')]
        for row in element.xpath('./thead/tr|./tbody/tr')
    ]
    assert rows and all(len(row) == len(rows[0]) for row in rows)
    rows.insert(1, ['---'] * len(rows[0]))
    return '\n'.join('| ' + ' | '.join(row) + ' |' for row in rows)


def figure_markdown(element):
    image, = element.xpath('./img')
    caption, = element.xpath('./figcaption')
    source = (SOURCE.parent / image.get('src')).with_suffix('.puml')
    code = source.read_text(encoding='utf-8').removesuffix('\n')
    assert code.startswith('@startuml\n') and code.endswith('\n@enduml')
    assert '```' not in code, source
    return f'**{plain_text(caption)}**\n\n```plantuml\n{code}\n```'


def convert(element):
    tag = element.tag
    if tag in ('h1', 'h2', 'h3'):
        return '#' * int(tag[1:]) + ' ' + plain_text(element)
    if tag == 'div' and element.get('class') in ('eyebrow', 'project'):
        return f'**{plain_text(element)}**'
    if tag == 'p':
        value = plain_text(element)
        return re.sub(r'^(\d+)\. ', r'\1\. ', value) if re.match(r'^\d+\. ', value) else value
    if tag == 'ul':
        return '\n'.join(f'- {plain_text(item)}' for item in element.xpath('./li'))
    if tag == 'table':
        return table_markdown(element)
    if tag == 'figure':
        return figure_markdown(element)
    raise ValueError(f'Unexpected report element {tag!r}')


def main():
    report = html.fromstring(SOURCE.read_text(encoding='utf-8'))
    sections = report.xpath('//body/section')
    markdown = '\n\n'.join(convert(element) for section in sections for element in section) + '\n'
    diagrams = re.findall(r'^```plantuml\n(.*?)\n```$', markdown, re.MULTILINE | re.DOTALL)
    images = report.xpath('//body//figure/img')
    assert len(diagrams) == len(images) == 12
    for diagram, image in zip(diagrams, images, strict=True):
        source = (SOURCE.parent / image.get('src')).with_suffix('.puml')
        assert diagram + '\n' == source.read_text(encoding='utf-8'), source
    TARGET.write_text(markdown, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
