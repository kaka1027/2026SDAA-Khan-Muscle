from pathlib import Path
from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml import OxmlElement
from docx.shared import Pt,RGBColor
from docx.oxml.ns import qn

p=Path(__file__).parent/'Lab8_SRS_s.docx';d=Document(p);b=d._element.body;n=list(b)
def setp(i,text,style='Heading 2'):
    x=Paragraph(n[i],d._body);x.text=text;x.style=style
def newp(text,style='Normal'):
    el=OxmlElement('w:p');q=Paragraph(el,d._body);q.style=style;q.add_run(text);return el
setp(3,'1.1 Purpose 目的')
setp(5,'1.2 Document conventions 文档约定')
setp(8,'1.3 Intended audience 目标读者')
setp(10,'1.4 Additional information 附加信息')
setp(11,'术语表及需求编号说明见附录 A。','Normal')
setp(12,'1.5 Contact information and SRS team members 团队与联系信息')
setp(13,'项目成员姓名、学号、负责人及联系信息由课程小组填写。','Normal')
setp(14,'1.6 References 参考资料')
setp(15,'[R1] M Faizan Khan，Software Architecture and Design Lab Manual，Week_8_Lab.pdf，第 2—6 页（内文标为 Week 10）。[R2] Lecture 3，Architecture representations and 4+1 view model。','Normal')
setp(17,'2.1 Product perspective 产品定位')
setp(19,'2.3 User classes and characteristics 用户类别与特征')
setp(21,'2.4 Operating environment 运行环境')
setp(24,'2.6 Design and implementation constraints 设计与实现约束')
setp(26,'2.5 User environment 用户环境')
setp(27,'用户在户外准备阶段通过手机浏览器浏览及预约，领队和管理员通过手机或电脑完成审核及交接。界面应在 360px 及以上屏幕完成核心流程；网络恢复后允许查询提交的最终结果。','Normal')
setp(69,'2.7 Assumptions and dependencies 假设与依赖')
setp(30,'4.1 业务规则')
setp(32,'4.2 状态流转与异常出口')
setp(35,'4 System Features 系统特性','Heading 1')
setp(36,'4.3.1 账号与身份权限')
for i in [39,44,49,53,57,60]:
    q=Paragraph(n[i],d._body);q.text=q.text.replace('4.2.','4.3.');q.style='Heading 3'
setp(71,'3 External Interface Requirements 外部接口需求','Heading 1')
setp(72,'3.1 User interfaces 用户接口')
setp(74,'3.4 Communication interfaces 通信接口')
setp(77,'5 Other Nonfunctional Requirements 其他非功能需求','Heading 1')
setp(87,'5.4 Software quality attributes 软件质量属性')
setp(100,'附录 D 需求追踪表','Heading 1')
# Keep all original content, only reorganize body elements into a coherent sequence.
seq=[]
seq += n[0:5]
seq += [n[5],newp('FR 为功能需求，BR 为业务规则，NFR 为非功能需求，AT 为验收场景。P0 是本期必需；P1 是增强能力，仅在选入本期交付时验收。来源与状态标签用于需求追踪，不代表系统已实现。')]
seq += [n[8],newp('本文面向开发、测试、指导老师、活动领队及运营管理员。开发与测试重点阅读第 3—5 章及验收附录；领队和管理员重点阅读第 2 章角色说明和第 4 章业务规则。')]
seq += n[10:16]
seq += [n[16],n[17],n[18],newp('2.2 Product functions 产品功能','Heading 2'),n[6],n[7],n[19],n[20],n[21],n[22],n[26],n[27],n[24],n[25],n[69],n[70]]
seq += [n[71],n[72],n[73],newp('3.2 Hardware interfaces 硬件接口','Heading 2'),newp('系统通过普通手机或电脑浏览器使用，无专用扫码器、智能柜或定位硬件接口。'),newp('3.3 Software interfaces 软件接口','Heading 2'),n[23],n[76],n[74],n[75]]
seq += [n[35],newp('系统特性涵盖账号、活动、装备、协同调度、违规申诉、通知审计及统计。P0 采用本章业务规则和附录 B 的核心验收；P1 功能不构成未实现系统的已交付声明。'),newp('4.0 主业务路径','Heading 2'),n[28],n[29],n[30],n[31],n[32],n[33],n[34],newp('4.3 功能需求','Heading 2')]
seq += n[36:63]
seq += n[77:91]
seq += [newp('5.5 Project documentation 项目文档','Heading 2'),newp('应交付系统设计、数据模型、接口说明、测试计划及结果、部署与恢复指南和课程报告，注明版本及对应需求。'),newp('5.6 User documentation 用户文档','Heading 2'),n[68]]
seq += n[63:67]
seq += [newp('A.1 术语与约定','Heading 2'),n[9]]
seq += n[91:99]
seq += [newp('C.2 原稿检查结果与修订说明','Heading 2')]
seq += n[98:107] if False else n[98:107]
# Avoid adding the revision table twice.
seen=set();seq=[x for x in seq if not (id(x) in seen or seen.add(id(x)))]
sect=next((x for x in n if x.tag==qn('w:sectPr')),None)
for x in list(b):b.remove(x)
for x in seq:
    if x.tag!=qn('w:sectPr'):b.append(x)
if sect is not None:b.append(sect)
# References follow the repaired structure.
for t in d.tables:
    for row in t.rows:
        for c in row.cells:
            if '第 3 章、4.4 节' in c.text:c.text=c.text.replace('第 3 章、4.4 节','第 4.0、4.3.4 节')
            if '2.2、4.1 节' in c.text:c.text=c.text.replace('2.2、4.1 节','2.3、4.3.1 节')
            if '3.3、4.2～4.3 节' in c.text:c.text=c.text.replace('3.3、4.2～4.3 节','4.2、4.3.2～4.3.3 节')
    trPr=t.rows[0]._tr.get_or_add_trPr();h=OxmlElement('w:tblHeader');trPr.append(h)
for para in d.paragraphs:
    if para.text.startswith('4.0 '):para.text='4.1 主业务路径'
    elif para.text=='4.1 业务规则':para.text='4.2 业务规则'
    elif para.text=='4.2 状态流转与异常出口':para.text='4.3 状态流转与异常出口'
    elif para.text=='4.3 功能需求':para.text='4.4 功能需求'
    elif para.text.startswith('4.3.'):
        para.text=para.text.replace('4.3.','4.4.',1)
    if para.style.name.startswith('Heading'):
        for r in para.runs:r.font.color.rgb=RGBColor(0,0,0)
d.save(p)
print('saved',p)
