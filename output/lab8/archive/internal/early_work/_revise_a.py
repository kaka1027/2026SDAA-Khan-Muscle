from pathlib import Path
from copy import deepcopy
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import RGBColor
source=Path('Lab8_SRS_a.docx');output=Path('Lab8_SRS_a_修订版.docx')
doc=Document(source);old=[deepcopy(e) for e in doc.element.body];body=doc.element.body
for e in list(body):
 if e.tag!=qn('w:sectPr'):body.remove(e)
def p(text,style='Normal'):return doc.add_paragraph(text,style)
def h(text,level=2):return p(text,'Heading '+str(level))
def use(i):body.insert(len(body)-1,deepcopy(old[i]))
def block(a,b):
 for i in range(a,b+1):use(i)
use(0);use(1)
h('1 Introduction 引言',1)
h('1.1 目的');p('明确平台范围、角色、业务规则、功能、数据、外部接口和非功能需求，作为设计、实现、测试和课程验收的共同依据。')
h('1.2 文档约定');use(9);p('P0 为本期必须交付的功能；P1 为增强功能，仅在纳入本期实现时验收，未实现部分在交付差异说明中列出。FR 为功能需求，BR 为业务规则，NFR 为非功能需求，AT 为验收场景。')
h('1.3 目标读者');p('读者包括指导老师、开发人员、测试人员、领队和运营管理员。开发与测试人员重点阅读第 4、5 章及附录中的数据和验收要求。')
h('1.4 附加信息与产品范围');block(6,7)
h('1.5 联系信息与团队成员');p('团队成员姓名、学号、分工及联系信息由提交小组按课程登记信息填写。文档负责人负责维护版本与需求变更记录。')
h('1.6 参考资料');p('M Faizan Khan，《Software Architecture and Design Lab Manual》，课程文件 Labs/Week_8_Lab.pdf（内文 Week 10），第 3—6 页：SRS 质量特征、样例大纲与任务要求。')
h('2 Overall Description 整体描述',1)
h('2.1 产品定位');use(14)
h('2.2 产品功能');p('系统提供账号权限、活动发布与审核、报名与签到、装备预约与借还、活动装备协同、违规与申诉、站内通知及审计。统计看板列为 P1 增强功能。')
h('2.3 用户类别与特征');use(16)
h('2.4 运行环境');use(18)
h('2.5 用户环境');p('用户通过联网的手机或 PC 浏览器使用中文界面；装备交接在领队指定地点线下完成，系统记录线上预约和交接确认。')
h('2.6 设计与实现约束');use(21)
h('2.7 Assumptions and dependencies 假设与依赖')
p('AS-01 本期按具有唯一资产编号的装备实例管理库存，不采用同类数量池；活动报名不自动保证装备可用。AS-02 互联网连接、服务器时间和领队线下交接为业务前提。地图与短信为可选依赖，失败不阻断核心业务；地图不可用时显示文字地址，短信未接入时使用邮箱或仅限演示环境的验证通道。')
p('AS-03 课程演示采用连续 30 天内 3 次有效违规触发 30 天限制、7 天申诉期、未取用保留 2 小时且不晚于应还时刻、审计保留不少于 90 天的项目规则。规则的具体判断以 BR 表、FR-15、FR-16 和状态表为准；这些数值是项目采用的教学规则，不作为课程手册规定或外部法律期限。')
p('AS-04 已报名活动的关键安排改变时取消原活动后重建；附件通过受访问控制的文件存储保管，数据库保留元数据。服务器规格、数据库及技术栈在设计文档确定，并在性能测试记录中明确实际环境。')
h('3 External Interface Requirements 外部接口需求',1)
h('3.1 用户接口');use(65)
h('3.2 硬件接口');p('系统通过普通手机或 PC 的浏览器访问；装备采用线下交接，不要求扫码器、定位设备或智能柜等专用硬件。')
h('3.3 软件接口');p('系统可接入地图和短信服务，仅传递必要地点或身份验证信息。地图失败时显示文字地址，短信未接入时使用邮箱或仅限演示环境的验证通道；凭据仅保存在服务端。')
h('3.4 通信协议与接口');use(67);p('可选外部接口应配置超时和失败提示。验证码通道应限制有效期与请求频次；核心业务最终结果应能在重试后查询，不依赖第三方通知成功。')
h('4 System Features 系统特性',1);block(32,58)
h('4.8 主业务流程');block(24,25)
h('4.9 业务规则');use(27)
h('4.10 状态流转与异常出口');block(29,30)
h('5 Other Nonfunctional Requirements 其他非功能需求',1);block(70,82)
h('5.5 项目文档');p('系统交付应包含本 SRS、系统设计与数据模型、接口说明、测试计划及测试结果、部署配置与恢复指南、课程报告。未执行测试的结果标记为待执行，不宣称已通过。')
h('5.6 用户文档');p('提供普通用户报名与借还操作指南、领队工作台说明、管理员审核与申诉处理说明。文档应覆盖正常流程、取消限制、错误提示和异常处理入口。')
block(59,62);block(83,85)
h('附录 C 交付与风险说明',1);p('交付物包括本 SRS、系统设计与数据模型、接口说明、测试计划及结果、部署与恢复指南、用户操作指南和课程报告。演示使用虚构账号和测试数据。');use(89)
h('附录 D 修订对照',1);use(90)
h('附录 E 需求追踪表',1);use(93);use(94)
h('附录 F 教学演示环境',1);block(96,98)
for para in doc.paragraphs:
 if para.text.startswith('FR-15 系统应：'):para.text=para.text.replace('FR-15 系统应：','FR-15 系统应')
 if para.text.startswith('FR-16 '):para.text=para.text.replace('为本项目采用的课程验收规则','为本项目采用的教学业务规则')
 if para.text.startswith('以下是P0 最低验收集'):para.text='下表列出业务验收场景。P0 为本期必验；FR-19、FR-25—FR-30 等明确标记为 P1 的功能，仅在本期纳入实现时执行相关验收，结果按功能分别记录。'
 if para.text.startswith('NFR-01 '):para.text=para.text.replace('请求比例建议为','请求比例为')
 if para.text.startswith('NFR-07 建议每日备份'):para.text=para.text.replace('建议每日备份数据库','演示环境应每日备份数据库')
 if para.text.startswith('教学验收使用虚构用户'):para.text=para.text.replace('建议业务记录在课程验收及复查完成后清理','业务记录应在课程验收及复查完成后清理')
for t in doc.tables:
 for row in t.rows:
  for cell in row.cells:
   text=cell.text
   mapping={'规则（原稿未明确的细节为建议基线）':'本项目采用的业务规则','无报名时允许下架后修改重审':'无报名时允许撤回发布、转草稿后修改重审','管理员取消活动或管理员批准':'活动负责人或管理员取消活动，或管理员批准','第 3 章、4.4 节':'第 4.4、4.8—4.10 节','3.3、4.2':'4.10、4.2','第 3 章、4.5 节':'第 4.5、4.10 节','第 7 章':'第 5 章','7.1、7.3 节':'5.1、5.4 节','第 5、6、8 章及 FR-19':'第 3 章、附录 A、B 及 FR-19'}
   for a,b in mapping.items():text=text.replace(a,b)
   if text!=cell.text:cell.text=text
 trpr=t.rows[0]._tr.get_or_add_trPr();trpr.append(OxmlElement('w:tblHeader'))
 for row in t.rows:row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
for style in doc.styles:
 if style.type==1 and (style.name.startswith('Heading') or style.name in ['Title','Subtitle']):style.font.color.rgb=RGBColor(0,0,0)
for para in doc.paragraphs:
 if para.style.name.startswith('Heading'):
  para.paragraph_format.keep_with_next=True
  para.paragraph_format.page_break_before=False
for section in doc.sections:
 for para in section.footer.paragraphs:
  for run in para.runs:run.text=run.text.replace('SRS V1.1','SRS A 修订版')
doc.core_properties.title='户外健身活动与共享装备协同调度平台 软件需求规格说明书 A修订版'
doc.save(output);print(output.resolve())
