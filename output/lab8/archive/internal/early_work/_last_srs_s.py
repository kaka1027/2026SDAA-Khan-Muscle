from pathlib import Path
from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml import OxmlElement
p=Path(__file__).parent/'Lab8_SRS_s.docx';d=Document(p)
for q in d.paragraphs:
    if q.text=='2.2 Product functions 产品功能':q.text='2.2 Product functions 产品功能'
    elif q.text.startswith('平台面向户外徒步社群'):
        q.text='主要功能包括账号与权限、活动审核与报名、装备审核和预约借还、活动与装备协同、违规申诉、通知审计及统计。范围内与范围外功能及优先级见 1.2 节。'
    elif q.text.startswith('FR 为功能需求'):
        q.text='FR 为功能需求，BR 为业务规则，NFR 为非功能需求，AT 为验收场景。P0 表示本期必需，P1 表示增强功能。来源和状态标签供需求追踪使用，不代表功能已经实现。'
    elif q.text.startswith('本文面向开发、测试'):
        q.text='目标读者包括开发人员、测试人员、指导老师、活动领队及运营管理员。开发和测试人员重点阅读第 3 至 5 章及验收附录；领队和管理员重点阅读角色权限、业务规则及相应功能要求。'
    elif q.text.startswith('站内通知为必需能力。地图与短信'):
        q.text='系统应与外部地图或短信服务交互时只传输完成业务所需的数据；外部服务不可用时，地图降级为文字地址，短信验证码降级为邮箱或教学验证通道。'
    elif q.text.startswith('可选地图接口只传必要地点信息'):
        q._p.getparent().remove(q._p)
    elif q.text.startswith('4.4.1 账号与身份权限'):
        q.style='Heading 3'
# Set every feature subgroup at the same heading depth.
for q in d.paragraphs:
    if q.text.startswith(('4.4.2 ','4.4.3 ','4.4.4 ','4.4.5 ','4.4.6 ','4.4.7 ')):q.style='Heading 3'
for t in d.tables:
    if t.rows and t.rows[0].cells[0].text=='编号' and t.rows[0].cells[1].text=='业务规则（BR）':
        # Keep the requirements catalog title explicit in its table heading.
        pass
d.save(p)
print(p)
