from pathlib import Path
import re

from lxml import html


LAB = Path(__file__).resolve().parents[2]
SOURCE = LAB / 'archive' / 'submission_20261212' / 'lab6.html'
TARGET = LAB / 'Lab6_Project_Statement.md'


def inline(element):
    return re.sub(r'[ \t\r\n]+', ' ', element.text_content()).strip()


def block(element):
    tag = element.tag
    if tag in ('h1', 'h2', 'h3'):
        return f'{"#" * int(tag[1:])} {inline(element)}'
    if tag == 'p':
        value = inline(element)
        return f'**{value}**' if element.get('class') in ('label', 'project') else value
    if tag == 'table':
        rows = [
            [inline(cell).replace('|', r'\|') for cell in row.xpath('./th|./td')]
            for row in element.xpath('./thead/tr|./tbody/tr')
        ]
        assert rows and all(len(row) == len(rows[0]) for row in rows)
        rows.insert(1, ['---'] * len(rows[0]))
        return '\n'.join('| ' + ' | '.join(row) + ' |' for row in rows)
    raise ValueError(f'Unexpected report element {tag!r}')


def main():
    report = html.fromstring(SOURCE.read_text(encoding='utf-8'))
    elements = report.xpath('//main/article/*[not(@class="footer")]')
    markdown = '\n\n'.join(block(element) for element in elements) + '\n'
    TARGET.write_text(markdown, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
