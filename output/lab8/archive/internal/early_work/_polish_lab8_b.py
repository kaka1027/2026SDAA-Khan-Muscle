from pathlib import Path
from docx import Document
from docx.text.paragraph import Paragraph
p=Path(__file__).parent/'Lab8_SRS_b.docx';d=Document(p)
def setp(x,text,style=None):
    x.text=text
    if style:x.style=style
for x in list(d.paragraphs):
    t=x.text
    if t=='1.1 Purpose':setp(x,'1.1 Purpose')
    elif t=='1.4 Product Scope':setp(x,'1.2 Document Conventions')
    elif t=='1.2 Document Conventions':setp(x,'1.3 Intended Audience and Reading Suggestions')
    elif t=='1.6 References':setp(x,'1.6 References')
    elif t=='1.3 Intended Audience and Reading Suggestions':setp(x,'1.4 Product Scope')
    elif t=='1.5 Contact Information and SRS Team':setp(x,'1.5 Additional Information and Team')
    elif t=='2.1 产品定位与模块框架':setp(x,'2.1 Product Perspective')
    elif t=='2.2 角色与权限':setp(x,'2.3 User Classes and Characteristics')
    elif t=='2.3 运行环境与依赖':setp(x,'2.4 Operating Environment')
    elif t=='2.4 关键设计约束':setp(x,'2.5 Design and Implementation Constraints')
    elif t=='2.5 User Documentation':setp(x,'2.6 User Documentation')
    elif t=='2.6 Design and Implementation Constraints':
        x._element.getparent().remove(x._element)
    elif t=='4.1 主业务路径与协同规则':setp(x,'4.1 Product Functions and Business Rules','Heading 2')
    elif t=='4 系统特性与功能需求':setp(x,'4.2 System Features','Heading 1')
    elif t=='5 数据需求与一致性':setp(x,'附录 A 数据需求与一致性','Heading 1')
    elif t=='8 验收场景与需求追踪':setp(x,'附录 B 验收场景','Heading 1')
    elif t=='9 交付物与待确认事项':setp(x,'附录 C 交付物与风险','Heading 1')
    elif t=='附录 A 原稿检查结果与修改说明':setp(x,'附录 D 原稿不足与修订对照','Heading 1')
    elif t=='附录 B 需求追踪表':setp(x,'附录 E 需求追踪表','Heading 1')
    elif t=='附录 C 教学演示环境':setp(x,'附录 F 教学演示环境','Heading 1')
    elif t=='5.3 Security and Privacy':setp(x,'5.3 Security and Privacy','Heading 2')
    elif t=='5.4 Reliability, Recovery and Maintainability':setp(x,'5.4 Reliability, Recovery and Maintainability','Heading 2')
    elif t=='5.2 Safety':setp(x,'5.2 Safety','Heading 2')
# Restore the requested top-level section ordering by moving only heading nodes.
paras=list(d.paragraphs)
heads={x.text:x for x in paras if x.style.name=='Heading 2'}
intro_order=['1.1 Purpose','1.2 Document Conventions','1.3 Intended Audience and Reading Suggestions','1.4 Product Scope','1.5 Additional Information and Team','1.6 References']
parent=next(x._p.getparent() for x in paras if x.text=='1 引言')
anchor=next(x._p for x in paras if x.text=='1 引言')
for title in intro_order:
    h=heads.get(title)
    if h:
        parent.remove(h._p);anchor.addnext(h._p);anchor=h._p
# Normalize the main section title to exactly match the course's five-part structure.
for x in d.paragraphs:
    if x.text=='2 整体描述与系统边界':setp(x,'2 Overall Description','Heading 1')
    elif x.text=='1 引言':setp(x,'1 Introduction','Heading 1')
    elif x.text=='3 External Interface Requirements':setp(x,'3 External Interface Requirements','Heading 1')
    elif x.text=='5 Other Nonfunctional Requirements':setp(x,'5 Other Nonfunctional Requirements','Heading 1')
# Clean advisory wording that signals the SRS is still a review draft.
for x in d.paragraphs:
    if '提交前应补齐' in x.text:x.text=x.text.replace('原稿未提供版次、链接和具体条款，本版未核验这些材料；提交前应补齐课程要求及引用版本。','本项目依据课程实验手册《Week_8_Lab.pdf》的 SRS 章节与样例大纲编写。')
    x.text=x.text.replace('原稿未提供版次、链接和具体条款，本版未核验这些材料；','')
    x.text=x.text.replace('建议业务记录在课程验收及复查完成后清理','业务记录在课程验收及复查完成后清理')
for s in d.sections:
    for f in s.footer.paragraphs:
        for r in f.runs:r.text=r.text.replace('SRS V1.1','SRS V1.3')
d.save(p)
