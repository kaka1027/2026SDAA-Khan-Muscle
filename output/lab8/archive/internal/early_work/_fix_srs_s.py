from pathlib import Path
from docx import Document
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph

p=Path(__file__).parent/'Lab8_SRS_s.docx'
d=Document(p)
heads=[x for x in d.paragraphs if x.style.name.startswith('Heading')]
# Restore the course outline and move business content out of the interface section.
heads[10].text='2.5 '+heads[10].text[2:]
heads[11].text='2.5.1 '+heads[11].text[4:]
heads[12].text='3 '+heads[12].text[2:]
heads[13].text='4.1 '+heads[13].text[2:]
heads[14].text='4 系统特性'
heads[15].text='4.2 功能需求'
for ix in range(16,22):
    old=heads[ix].text
    # 4.1-4.7 feature headings become 4.2.1-4.2.7.
    n=int(old.split()[0].split('.')[1])
    heads[ix].text=f'4.2.{n} '+old.split(' ',1)[1]
# The second copy of section 3 is retained as the actual interface section;
# the initial business flow text is explicitly classified under section 2.
heads[23].text='3 外部接口需求'
heads[24].text='3.1 '+heads[24].text[4:]
heads[25].text='3.2 '+heads[25].text[4:]
heads[22].text='附录 A 数据需求与一致性'
heads[26].text='5 其他非功能需求'
heads[27].text='5.1 '+heads[27].text[4:]
heads[28].text='5.2 Safety 活动安全'
heads[29].text='5.3 Security 安全与隐私'
heads[30].text='5.4 '+heads[30].text[4:]

# Add missing template subsections 1.5 and 1.6, plus assumptions/dependencies 2.7.
def add_before(ref, text, style):
    el=OxmlElement('w:p'); ref._p.addprevious(el)
    para=Paragraph(el,ref._parent); para.style=style; para.add_run(text)
    return para
sec2=next(x for x in d.paragraphs if x.style.name=='Heading 1' and x.text.startswith('2 '))
add_before(sec2,'1.5 '+chr(38468)+chr(21152)+chr(20449)+chr(24687),'Heading 2')
add_before(sec2,'本文说明本期需求范围及验收边界；技术方案由后续设计文档说明。','Normal')
add_before(sec2,'1.6 '+chr(32852)+chr(31995)+chr(20449)+chr(24687),'Heading 2')
add_before(sec2,'项目成员姓名、学号、负责人及联系信息由课程小组填写。','Normal')
sec3=next(x for x in d.paragraphs if x.style.name=='Heading 1' and x.text.startswith('3 '))
add_before(sec3,'2.6 '+chr(29992)+chr(25143)+chr(25991)+chr(26723),'Heading 2')
add_before(sec3,'项目交付用户操作指南和课程演示说明，覆盖报名预约、审核交接及申诉审计操作。','Normal')
add_before(sec3,'2.7 Assumptions and Dependencies 假设与依赖','Heading 2')
add_before(sec3,'课程设计假设本期服务单一户外徒步社群及运营机构，采用一个集中式业务数据库，装备在线预约并线下交接。用户通过互联网和支持中文的桌面或手机浏览器访问。站内通知为核心能力；地图与短信为可选服务，未接入时以文字地址及邮箱或教学验证通道完成流程。所有业务时间按 Asia/Shanghai（UTC+8）解释。30天违规统计窗口、7天申诉期限及性能目标为本项目课程验收基线。','Normal')

# Make the BR table an explicit section deliverable and avoid review-only language.
for t in d.tables:
    if t.rows and t.rows[0].cells[0].text=='编号' and t.rows[0].cells[1].text.startswith('规则'):
        t.rows[0].cells[1].text='业务规则（BR）'
for q in d.paragraphs:
    if q.text.startswith('附录 C 交付物与待决策事项'):
        q.text='附录 C 交付物与项目风险'
    if q.text.startswith('交付物：'):
        q.text='交付物包括本 SRS、系统设计与数据模型、接口说明、测试计划及结果、部署与恢复指南、用户操作指南和课程报告。项目演示使用虚构账号和测试数据。'
    if '原稿列出的' in q.text:
        q.text='主要依据：课程实验手册《Week_8_Lab.pdf》中的 SRS 说明与样例大纲。'

d.core_properties.title='户外健身活动与共享装备协同调度平台 软件需求规格说明书'
d.save(p)
print(p)
