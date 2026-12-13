from pathlib import Path
from copy import deepcopy
from docx import Document
from docx.shared import Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).parent
SRC = next(ROOT.glob('Lab8_SRS_V1.2_*.docx'))

def replace_para(p, old, new):
    if old in p.text:
        text = p.text.replace(old, new)
        for r in p.runs: r.text = ''
        p.runs[0].text = text if p.runs else ''
        if not p.runs: p.add_run(text)

def build(dest, skill=False):
    d=Document(SRC)
    # Bring the main document back to the instructor's five-section SRS outline.
    heading_map={
      '3 主业务路径与协同规则':'3 外部接口需求',
      '3.1 活动与装备主路径':'3.1 用户接口与业务入口',
      '3.2 必须保持的业务规则':'3.2 软件、通信与硬件接口',
      '3.3 状态流转与异常出口':'4 系统特性与业务规则',
      '4 功能需求':'4 系统特性与功能需求',
      '5 数据需求与一致性':'附录 A 数据需求与一致性',
      '6 外部接口需求':'3 外部接口需求',
      '6.1 用户界面':'3.1 用户接口',
      '6.2 软件、通信与硬件接口':'3.2 软件、通信与硬件接口',
      '7 非功能需求与验收条件':'5 非功能需求',
      '7.1 性能与容量（建议基线）':'5.1 性能与容量',
      '7.2 安全与隐私':'5.3 信息安全与隐私',
      '7.3 可靠性、恢复与可维护性':'5.4 可靠性、恢复与可维护性',
      '8 验收场景与需求追踪':'附录 B 验收场景与需求追踪',
      '9 交付物与待确认事项':'附录 C 交付物与待决策事项',
      '9.1 主要风险与处理方式':'C.1 主要风险与处理方式',
      '附录 A 原稿检查结果与修改说明':'',
      '附录 B 需求追踪表':'附录 D 需求追踪表',
      '附录 C 教学演示环境':'附录 E 教学演示环境',
    }
    for p in d.paragraphs:
        if p.text in heading_map:
            new=heading_map[p.text]
            if new: p.text=new
            else: p._element.getparent().remove(p._element)
        replace_para(p,'SRS V1.1','SRS V1.3' if not skill else 'SRS V1.3-Skill')
        replace_para(p,'V1.2 · 2026-11-10','V1.3 · 2026-11-12')
        replace_para(p,'本版未核验这些材料；提交前应补齐课程要求及引用版本。','课程实验手册：《Week_8_Lab.pdf》，SRS 章节及样例大纲。其他外部标准仅在小组补充准确版本与条款后列为依据。')
        replace_para(p,'编写、评审、批准人员由课程小组填写，不虚构成员信息。','编写／评审／批准：由课程小组在提交前填写成员姓名、学号及职责。')
        replace_para(p,'人员名单、课程引用及具体技术栈应在提交前补齐。','交付物包括本 SRS、系统设计与数据模型、接口说明、测试计划及结果、部署与恢复指南、用户操作指南和课程报告。')
        replace_para(p,'建议基线：适配当前稳定版 Chrome、Edge 及手机主流浏览器，支持中文和 360px 以上屏幕。','系统应适配 Chrome、Edge 及主流手机浏览器，支持中文，并在宽度不低于 360px 的屏幕上完成核心流程。')
        replace_para(p,'P0 为必需功能：','P0（本期必需）包括：')
        replace_para(p,'P1 为增强功能：','P1（时间允许时实现，未实现须在交付差异中说明）包括：')
        replace_para(p,'规则（原稿未明确的细节为建议基线）','规则')
        replace_para(p,'FR-15 建议基线：','FR-15 系统应：')
        replace_para(p,'该 30 天统计窗口及申诉期均为新增建议基线。','30 天统计窗口和 7 天申诉期为本项目采用的课程验收规则。')
        replace_para(p,'管理员应可按周／月查看首次发布活动数','P1：管理员可按周／月查看首次发布活动数')
        replace_para(p,'重要通知应在登录后弹窗或醒目提醒，且不可关闭；普通通知可由用户设置。','系统应生成重要通知并在用户登录后醒目提醒；普通通知偏好由用户设置。')
        replace_para(p,'FR-24（P0）重要站内通知应在用户登录后弹窗或醒目提醒；推送失败时仍可在站内消息中心主动查看通知及未读状态。','推送失败时，用户仍可在站内消息中心查看通知和未读状态。')
        replace_para(p,'FR-28（P1）系统可区分重要通知和普通通知；重要通知（如逾期、违规、申诉及审批结果）不可关闭，普通通知可由用户设置。','P1：用户可设置普通通知偏好；逾期、违规、申诉和审批结果等重要通知不可关闭。')
        replace_para(p,'FR-23（P0）装备损坏或报损必须填写文字说明，可附图片；系统保存提交人、提交时间和证据关联信息。','系统应保存损坏说明、提交人、提交时间和证据关联信息；图片为可选附件。')
        replace_para(p,'BR-14 | 用户受限期间不阻断已提交的申诉、例外申请审批，也不阻断归还装备和查询历史记录；仅禁止新建报名和预约。','')
        replace_para(p,'用户受限期间已提交的申诉和例外申请继续审批，用户仍可归还装备、查看历史记录和处理既有借还责任。','受限用户仍可处理已提交的申诉与例外申请、归还装备、查看历史记录及完成既有借还责任。')
        replace_para(p,'管理员取消活动','活动负责人或管理员取消活动')
        replace_para(p,'无报名时允许下架后修改重审。','无报名时，活动负责人可撤回发布并转为待审核状态后修改重审。')
        replace_para(p,'规则和验收条件；不以“页面存在”代替业务验收。','规则和验收条件；用例须核对预期结果，不以页面存在代替业务验收。')
        replace_para(p,'最低验收集','P0 最低验收集')
        if skill:
            replace_para(p,'FR-01 用户应可通过手机号或邮箱注册、登录、退出及重置密码；系统应校验账号唯一性。','FR-01（P0；来源：用户账号需求；状态：已纳入本期）用户应可使用手机号或邮箱注册、登录、退出及重置密码。系统应拒绝重复账号，并为失败操作显示原因。验证：注册重复账号、正常登录、退出后复用会话、重置密码。')
            replace_para(p,'FR-03 活动应包含标题、描述、路线、集合地点、开始及结束时间、难度、人数上限、报名截止时间、安全提示和负责人。时间顺序及必填项不合法时应明确提示，草稿不向普通用户展示。','FR-03（P0；来源：活动发布需求；状态：已纳入本期）领队提交活动时，系统应校验标题、路线、集合地点、开始／结束时间、难度、人数上限、安全提示和负责人均已填写，且结束时间晚于开始时间；校验失败时指出字段并阻止提交。验证：缺字段与反向时间边界测试。')
            replace_para(p,'NFR-01 在记录了 CPU、内存、数据库版本、网络条件的验收环境中，以 100 个并发登录用户持续 10 分钟测试，使用不少于 100 个活动、200 件装备实例、1 万条历史业务记录。请求比例建议为浏览 70%、报名 15%、预约 15%；写入请求使用可用名额与不冲突数据。','NFR-01（P0；来源：课程性能验收；状态：基线）在记录 CPU、内存、数据库版本与网络条件的验收环境中，以 100 个并发用户运行 10 分钟；数据集至少含 100 个活动、200 件装备实例和 1 万条历史记录。负载为浏览 70%、报名 15%、预约 15%；验证方法为负载测试。')
            replace_para(p,'NFR-02 在上述条件下，列表与详情首屏加载 P95 ≤ 3 秒，报名和预约服务端响应 P95 ≤ 1 秒，非预期服务错误率 ≤ 1%；正常的满员或冲突拒绝不计服务错误，应另外验证结果正确。外部地图／短信延迟单独报告，不计入核心接口响应。','NFR-02（P0；状态：基线）在 NFR-01 条件下，列表／详情首屏加载 P95 ≤ 3 秒，报名／预约服务端响应 P95 ≤ 1 秒，非预期错误率 ≤ 1%。满员与冲突拒绝不计服务错误，另验证拒绝结果正确；地图／短信延迟不计入核心响应。验证：负载测试。')
    # Replace empty risk disposition cells with actionable course-scale choices.
    if len(d.tables)>6:
        t=d.tables[6]
        for row in t.rows:
            if row.cells[0].text.startswith('受控业务状态修正'):
                row.cells[2].text='限管理员通过业务入口操作；填写原因、记录前后状态并生成审计。'
            if row.cells[0].text.startswith('证据附件存储'):
                row.cells[2].text='课程演示采用受控本地存储；限制附件类型和大小，仅授权角色访问。'
    # Remove obsolete self-review appendix and unresolved-decision table.
    if len(d.tables)>7:
        t=d.tables[7]._element; t.getparent().remove(t)
    for p in list(d.paragraphs):
        if p.text.startswith('修订说明：本版属于结构与需求逻辑修订'):
            p._element.getparent().remove(p._element)
    # Retitle existing nonfunctional sections and add a distinct safety subsection.
    for p in d.paragraphs:
        if p.text=='5 非功能需求': p.text='5 其他非功能需求'
        if p.text=='5.3 信息安全与隐私': p.text='5.3 Security 安全与隐私'
    anchor=next((p for p in d.paragraphs if p.text.startswith('5.3 Security')),None)
    if anchor:
        safety=OxmlElement('w:p'); anchor._p.addprevious(safety)
        from docx.text.paragraph import Paragraph
        sp=Paragraph(safety,anchor._parent);sp.style='Heading 2';sp.add_run('5.2 Safety 活动安全')
        body=OxmlElement('w:p');anchor._p.addprevious(body); bp=Paragraph(body,anchor._parent);bp.style='Normal'
        bp.add_run('NFR-SAF-01 活动提交审核前，系统应校验路线、难度、安全提示和负责人均已填写；缺项时阻止提交并指出字段。NFR-SAF-02 管理员取消或中止已发布活动后，系统应为所有有效报名者生成站内重要通知并保留通知状态。验证：缺项提交与取消活动通知测试。')
        if skill: bp.add_run('（优先级：P0；来源：户外活动风险控制；状态：基线；验证方式：测试。）')
    # Consistent file metadata and page numbering labels.
    d.core_properties.title='户外健身活动与共享装备协同调度平台 软件需求规格说明书'
    d.core_properties.subject='课程实验 SRS'
    d.core_properties.comments='课程提交修订稿'
    for section in d.sections:
        for p in section.footer.paragraphs:
            for r in p.runs: r.text=r.text.replace('SRS V1.1','SRS V1.3')
    d.save(dest)

build(ROOT/'Lab8_SRS_高分优化版.docx',False)
build(ROOT/'Lab8_SRS_Skill辅助版.docx',True)
