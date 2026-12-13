"""Build A SRS from the maintained Markdown using the selected Codex runtime."""
from pathlib import Path
import re
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = HERE / 'content.md'
TARGET = ROOT / 'final/a/Lab8_SRS_a_concise.docx'

def node(tag, **attrs):
    el = OxmlElement('w:' + tag)
    for key, value in attrs.items():
        el.set(qn('w:' + key), str(value))
    return el

def font(style, size, east='宋体', bold=False):
    style.font.name = 'Calibri'
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.element.get_or_add_rPr().append(node('rFonts', ascii='Calibri', hAnsi='Calibri', eastAsia=east))

doc = Document()
sec = doc.sections[0]
# Preserve the existing A baseline's A4 page size and 20 mm margins.
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Cm(2)
sec.header_distance = sec.footer_distance = Cm(1)
normal = doc.styles['Normal']
font(normal, 11)
normal.paragraph_format.space_after = Pt(3)
normal.paragraph_format.line_spacing = 1.12
normal.paragraph_format.widow_control = True
for name, size, before, after in [('Title',17,0,7),('Subtitle',13,0,10),('Heading 1',14,11,5),('Heading 2',12,8,4),('Heading 3',11,5,3)]:
    style=doc.styles[name]
    font(style,size,'黑体' if name != 'Subtitle' else '宋体',name != 'Subtitle')
    style.font.italic=False
    style.font.underline=False
    for border in list(style.element.iter(qn('w:pBdr'))):
        border.getparent().remove(border)
    style.paragraph_format.space_before=Pt(before)
    style.paragraph_format.space_after=Pt(after)
    style.paragraph_format.keep_with_next=True
    style.paragraph_format.keep_together=True

def paragraph(text, style=None):
    p=doc.add_paragraph(style=style)
    m=re.match(r'^((?:FR-\d+|NFR-(?:SAF-)?\d+)(?:\.\d+)*【P[01]】)(.*)$',text)
    if m:
        p.add_run(m[1]).bold=True
        p.add_run(m[2])
    else:p.add_run(text)
    return p

def table(lines):
    rows=[[c.strip() for c in line.strip().strip('|').split('|')] for line in lines if not re.fullmatch(r'[| :\-]+',line)]
    n=len(rows[0])
    ratios=([.23,.77] if n==2 else [.26,.23,.51] if n==3 else [1/n]*n)
    # State tables need enough room for source and target states.
    if n==3 and ('转换' in rows[0][0] or '状态' in rows[0][0]):ratios=[.27,.43,.30]
    t=doc.add_table(rows=0,cols=n)
    t.alignment=WD_TABLE_ALIGNMENT.CENTER
    t.autofit=False
    pr=t._tbl.tblPr
    pr.append(node('tblLayout',type='fixed'))
    borders=node('tblBorders')
    for edge in ['top','left','bottom','right','insideH','insideV']:
        borders.append(node(edge,val='single',sz='4',color='D9D9D9'))
    pr.append(borders)
    margins=node('tblCellMar')
    for edge in ['top','bottom']:margins.append(node(edge,w='70',type='dxa'))
    for edge in ['left','right']:margins.append(node(edge,w='95',type='dxa'))
    pr.append(margins)
    for col,ratio in zip(t.columns,ratios):col.width=Cm(17*ratio)
    for ri,values in enumerate(rows):
        cells=t.add_row().cells
        trpr=cells[0]._tc.getparent().get_or_add_trPr()
        trpr.append(node('cantSplit'))
        if ri==0:trpr.append(node('tblHeader'))
        for ci,(cell,value) in enumerate(zip(cells,values)):
            cell.width=Cm(17*ratios[ci])
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if ri==0:cell._tc.get_or_add_tcPr().append(node('shd',fill='E7EEF4'))
            p=cell.paragraphs[0]
            p.paragraph_format.space_after=Pt(0)
            p.paragraph_format.line_spacing=1.08
            run=p.add_run(value)
            run.font.size=Pt(10.5)
            run.bold=(ri==0)
    p=doc.add_paragraph()
    p.paragraph_format.space_after=Pt(1)
    p.paragraph_format.line_spacing=Pt(2)
    p.add_run().font.size=Pt(2)

lines=SOURCE.read_text(encoding='utf-8-sig').splitlines()
i=0
while i<len(lines):
    line=lines[i].strip()
    if not line:i+=1;continue
    if line.startswith('|'):
        block=[]
        while i<len(lines) and lines[i].strip().startswith('|'):
            block.append(lines[i].strip());i+=1
        table(block);continue
    if line.startswith('@title '):paragraph(line[7:],'Title')
    elif line.startswith('@subtitle '):paragraph(line[10:],'Subtitle')
    elif line.startswith('@meta '):paragraph(line[6:])
    elif line.startswith('#'):
        m=re.match(r'^(#{1,3}) (.*)',line)
        paragraph(m[2],'Heading '+str(len(m[1])))
    else:paragraph(line)
    i+=1
footer=sec.footer.paragraphs[0]
footer.alignment=1
field=node('fldSimple',instr='PAGE')
footer._p.append(field)
doc.core_properties.title='户外健身活动与共享装备协同调度平台 软件需求规格说明书'
doc.core_properties.subject='A v1.1 精简版'
doc.core_properties.author=''
doc.core_properties.language='zh-CN'
TARGET.parent.mkdir(parents=True,exist_ok=True)
doc.save(TARGET)
print(TARGET)
