"""Build the printable Lab 8 SRS from the team's numbered requirements."""

import html
import re
from pathlib import Path


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'source' / 'a_concise' / 'content.md'
DETAILED = HERE.parent / 'heading_alignment_20261119' / 'SRS_draft.md'
PROJECT = '户外健身活动与共享装备协同调度平台'

OVERVIEW = """# 1 Introduction 引言

## 1.1 Purpose 目的
本说明书定义平台的用户角色、系统功能、业务规则、外部接口和验收要求。课程项目最终交付满足全部 P0、P1 需求的完整可运行系统，以及配套设计、测试与用户文档。

## 1.2 Document conventions 文档约定
FR 表示功能需求，NFR 表示非功能需求。P0 为核心，P1 为增强，两类均纳入交付范围。正文按功能概括要求，附录 D 按原编号展开。引用父编号时同时涵盖其子项。

## 1.3 Intended audience 预期读者
本说明书供指导教师、项目成员、用户代表、领队和管理员使用。第 2、4 章说明产品和功能，第 3、5 章及附录提供接口、约束和验收依据。

## 1.4 Additional information 补充信息
平台服务持有公共装备并组织户外活动的社团、学校户外队及本地组织。用户在线报名和预约，领队在线下交接。项目范围限于组织持有的公共装备和组织内部业务。

## 1.5 Contact information/SRS team members 联系方式与 SRS 团队成员
项目小组共五人，分别承担需求统筹、问题陈述与用例、架构与部署、核心业务流程、领域模型与数据库。组内由文档负责人维护统一版本，各成员按职责核对需求并记录贡献。

## 1.6 References 参考资料
[R1] M Faizan Khan，《Software Architecture and Design Lab Manual》，Week_8_Lab.pdf 第 5–6 页。手册正文标为 Week 10，本报告沿用文件编号 Lab 8。

[R2] 课程课件《Lecture 2》，软件质量属性与模块化设计原则。

[R3] 同项目《选题说明与问题陈述》（Lab 6）、《4+1 架构设计》（Lab 7）及《数据库设计》（Lab 9）。

# 2 Overall Description 总体描述

## 2.1 Product perspective 产品背景
平台通过浏览器协调活动名额、装备占用和交接责任。装备实例是有唯一资产编号的实物。预约可包含多条预约明细，每条对应一件装备和一段约定借期。

## 2.2 Product functions 产品功能
平台支持账号与责任交接、活动组织和参与、公共装备预约借还、取消联动、违规申诉、通知审计及统计待办。个人物品外借、商业租赁、支付押金、物流、GPS 跟踪、智能硬件、自动路线规划及跨机构商业结算均在项目范围外。

## 2.3 User classes and characteristics 用户类别与特征
普通用户处理本人业务。领队同时具备普通用户能力，并管理本人活动和管辖装备。管理员负责审核、授权、裁定及审计。领队和管理员互斥，按账号禁止自审。两类管理角色作为参与者报名时照常占名额。

## 2.4 Operating environment 运行环境
系统提供中文网页，覆盖 Windows 11 的 Chrome、Edge，Android 12 及以上的 Chrome、Edge，以及 iOS 16 及以上的 Safari。验收采用厂商支持的组合，固定最新及上一稳定主版本。核心操作适配 360、768、1440 像素视口，无需悬停。

## 2.5 User environment 用户环境
用户通过联网设备使用平台。管辖领队核验人员和实物并登记交接。网络中断后，用户可查询原请求结果，重试不得重复办理。

## 2.6 Design/implementation constraints 设计与实现约束
系统以服务器时间判断期限，以 Asia/Shanghai（UTC+8）显示时间，接口传递含时区的时间。期限按 24 小时计算，统计按当地日历周月。按 Lab 9 要求，全项目使用一个集中数据库。

## 2.7 Assumptions and dependencies 假设与依赖
平台依赖网络、准确的服务器时间和线下履约。短信、邮件用于对应渠道的身份验证，地图为可选服务。报名成功后仍需单独确认装备。参数变更留痕，既有预约承诺和已提交申请期限仍按原规则处理。

# 3 External Interface Requirements 外部接口需求

## 3.1 User interfaces 用户接口
普通用户使用账号、活动、装备、个人记录和消息页面。领队及管理员按角色使用工作台。提交前显示相关时段和取消条件，失败时显示原因和原请求查询入口。

## 3.2 Hardware interfaces 硬件接口
普通手机或电脑即可访问。管辖领队现场核对身份、实物和完好情况后录入结果。专用扫码器、定位设备和智能柜不属于本项目的接入范围。

## 3.3 Software interfaces 软件接口
地图仅接收必要的地点信息，故障时显示文字地址。验证服务故障时，仅可使用已绑定并验证的另一渠道找回密码。无可用渠道时提示等待恢复或稍后重试，系统不提供管理员人工找回。模拟验证仅用于虚构演示账号，正式环境禁用。

## 3.4 Communication protocols and interfaces 通信协议与接口
正式部署采用 HTTPS，本机调试可用 HTTP。接口以 JSON 交换数据，返回请求编号、业务码和提示，区分未登录、越权、参数错误、冲突及服务异常。服务凭据留在服务端，错误响应不暴露堆栈或密钥。
"""

FEATURES = [
    ('账号和责任交接',
     'P0 涵盖身份验证、权限及责任移交。专用移交页面是 P1。',
     '正常账号按权限办理业务。停用账号保留必要的查询、申诉和归还入口。未完成的领队责任由接收人确认、管理员批准后整体转移。',
     'FR-01、FR-02、FR-26 覆盖注册登录、验证渠道、角色互斥、账号状态、移交复核及生效。'),
    ('活动组织和参与',
     'P0 涵盖活动审核、报名与取消、签到和完成确认。名单导出与例外申请图片是 P1。',
     '领队提交活动，管理员批准后可开放报名。系统控制名额和截止时间，区分直接取消、例外审批、正常结束和中止，并保留参与事实。',
     'FR-03 至 FR-06、FR-22 覆盖活动资料、审核、名额调整、重新报名、签到更正及例外申请。'),
    ('装备预约与借还',
     'P0 涵盖实物登记、资料审核、预约、交接和报损。独立借期设置及临时锁定是 P1。',
     '预约成功才占用指定实例的时段。管辖领队核验借出、实际交回及验收。批量提交整体成败，成功后按明细办理。',
     'FR-07 至 FR-10、FR-21、FR-23、FR-27、FR-30 覆盖资料版本、时段冲突、单件取消、换装、待验收、证据及锁定。'),
    ('活动与装备协同',
     'P0 涵盖活动与装备关联、时间覆盖和取消联动。',
     '关联预约绑定借用人自己的有效报名。取消时释放未借出明细的占用，保留独立预约和已借出装备的归还责任。',
     'FR-11 至 FR-13 覆盖活动时间、个人记录及领队视图，以及报名、名额和装备占用的一致更新。'),
    ('违规处理和申诉',
     'P0 涵盖违规核定、限制和申诉。严重程度分类是 P1。',
     '系统按实际交回时间判断迟还，管理员据证核定缺席和损坏。达到门槛时固定本轮依据，撤销违规后按原依据重新判断是否解除限制。',
     'FR-14 至 FR-16、FR-25 定义事件来源、去重、窗口、首读计时、复核及裁定。'),
    ('通知和操作记录',
     'P0 涵盖站内通知、重要提醒及审计。普通提醒偏好是 P1。',
     '业务成功后生成关联通知和审计。通知失败独立重试。更正历史资料须使用规定入口并保留原始事实。',
     'FR-17、FR-18、FR-24、FR-28 覆盖通知对象、各阶段失败、重试、重要提醒、检索和审计保护。'),
    ('统计和工作台',
     '预约与交接事件记录是 P0。周月统计、工作台和细分预约提示是 P1。',
     '平台按事件时间统计，并按角色和对象归属展示待办。重复提交或重试不增加事件计数。',
     'FR-19、FR-20、FR-29 覆盖首次发布、报名、归还、有效违规、注册计数和管理待办。'),
]

QUALITY = """# 5 Other Nonfunctional Requirements 其他非功能需求

## 5.1 Performance requirements 性能需求
NFR-01、NFR-02 规定负载和抽样口径。达到指定测试规模时，列表和详情首屏各 P95 ≤ 3 秒，报名和预约各 P95 ≤ 1 秒，核心请求错误率 ≤ 1%。测试环境、请求配比和超时归类见附录 D。

## 5.2 Safety requirements 活动安全需求
NFR-SAF-01、NFR-SAF-02 要求校验活动安全必填信息，并在活动取消或中止时通知操作前全部有效报名者。系统保留结果供核对。

## 5.3 Security requirements 信息安全需求
NFR-03 至 NFR-05 规定密码、会话、再验证、越权防护、隐私审计、备份与证据处理。符合条件的证据至少保留 90 天，保留期和清理按附录 D 执行。

## 5.4 Software quality attributes 软件质量属性
NFR-06 至 NFR-09 要求连续 2 小时稳定性测试、每日备份及恢复演练。关键更新必须具备失败一致性和重复请求保护，定时任务延迟时仍即时校验资格。

## 5.5 Project documentation 项目文档
交付 SRS、架构图、数据库设计、接口说明、部署配置、恢复指南以及测试计划和结果。按需求编号关联设计、实现和测试，记录环境、预期、实际及差异，并标明未执行的测试。

## 5.6 User documentation 用户文档
提供普通用户报名和借还、领队工作台、管理员审核及申诉审计的操作说明。说明取消条件、常见错误和处理路径。使用虚构演示身份，避免收集身份证、支付或无关医疗信息。
"""

CSS = """
@page {
    size: A4; margin: 17mm 19mm 17mm;
    @bottom-left { content: 'Lab 8 / 软件需求规格说明书'; font: 8.5pt 'Microsoft YaHei'; color: #4e5e62; }
    @bottom-right { content: counter(page) ' / ' counter(pages); font: 8.5pt 'Microsoft YaHei'; color: #4e5e62; }
}
* { box-sizing: border-box; }
html, body { margin: 0; color: #20262a; font: 10.5pt/1.52 'Microsoft YaHei', sans-serif; }
h1, h2, h3 { color: #171b1c; line-height: 1.32; margin: 0; break-after: avoid; }
h1 { font-size: 16pt; margin: 5mm 0 3mm; }
h2 { font-size: 12pt; margin: 3mm 0 1.1mm; }
h3 { font-size: 10.75pt; margin: 2.05mm 0 .65mm; }
p { margin: 0 0 1.6mm; widows: 2; orphans: 2; }
.label { color: #42575d; font-size: 9.5pt; margin-bottom: 3.5mm; }
.title { font-size: 24pt; margin: 0 0 2.5mm; }
.project { font-size: 13pt; font-weight: 650; margin-bottom: 1.8mm; }
.meta { font-size: 9pt; color: #42575d; margin-bottom: 6.5mm; }
.feature { break-inside: avoid; }
.req { margin: 1.2mm 0 .7mm; break-inside: avoid; }
.numbered-details { line-height: 1.45; }
table { border-collapse: collapse; width: 100%; margin: 2mm 0 3mm; font-size: 9.75pt; table-layout: fixed; }
thead { display: table-header-group; }
tr { break-inside: avoid; }
th, td { text-align: left; vertical-align: middle; border: 1px solid #d7dedf; padding: 1.35mm 2.25mm; }
th { background: #e9efee; color: #1c3236; }
td:first-child { font-weight: 600; }
tbody tr:nth-child(even) td { background: #f7f9f9; }
@media screen { main { max-width: 210mm; padding: 17mm 19mm; margin: auto; } }
"""

REQ = re.compile(r'^((?:FR-\d+|NFR-(?:SAF-)?\d+)(?:\.\d+)*【P[01]】)(.*)$')


def expand_block(markdown):
    lines = markdown.splitlines()
    result = []
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        index += 1
        if line.startswith('|'):
            table = [line]
            while index < len(lines) and lines[index].strip().startswith('|'):
                table.append(lines[index].strip())
                index += 1
            rows = [[html.escape(cell.strip()) for cell in row.strip('|').split('|')]
                    for row in table if not re.fullmatch(r'[| :\-]+', row)]
            columns = '<colgroup><col style="width:25%"><col></colgroup>' if len(rows[0]) == 2 else ''
            headings = ''.join(f'<th scope="col">{value}</th>' for value in rows[0])
            values = ''.join('<tr>' + ''.join(f'<td>{value}</td>' for value in row) + '</tr>' for row in rows[1:])
            result.append(f'<table>{columns}<thead><tr>{headings}</tr></thead><tbody>{values}</tbody></table>')
        elif line.startswith('#'):
            heading = re.fullmatch(r'(#{1,3}) (.*)', line)
            level = len(heading[1])
            result.append(f'<h{level}>{html.escape(heading[2])}</h{level}>')
        elif match := REQ.match(line):
            result.append(f'<p class="req"><strong>{html.escape(match[1])}</strong> {html.escape(match[2])}</p>')
        elif line:
            result.append(f'<p>{html.escape(line)}</p>')
    return '\n'.join(result)


def requirement_details(source):
    functions = source.split('# 4 System Features', 1)[1].split('# 5 Other Nonfunctional Requirements', 1)[0]
    quality = source.split('# 5 Other Nonfunctional Requirements', 1)[1].split('# 附录 A', 1)[0]
    blocks = ['# 附录 D 编号需求与验收条件', '下列编号需求补充第 4、5 章。时间参数见附录 A，业务状态见附录 B。']
    for index, (name, *_rest) in enumerate(FEATURES, start=1):
        detail = functions.split(f'### 4.{index}.3 ', 1)[1].split('\n## ', 1)[0].split('\n', 1)[1].strip()
        blocks.extend([f'## D.{index} {name}', detail])
    for index, name in enumerate(['性能', '活动安全', '信息安全', '软件质量'], start=1):
        detail = quality.split(f'## 5.{index} ', 1)[1].split('\n## ', 1)[0].split('\n', 1)[1].strip()
        blocks.extend([f'## D.{index + 7} {name}', detail])
    return '\n\n'.join(blocks)


def build():
    original = BASE.read_text(encoding='utf-8-sig')
    detailed = DETAILED.read_text(encoding='utf-8-sig')
    source = original.replace('报名截止时间、安全提示和负责人。人数上限必须是正整数。报名截止时间不能晚于开始时间，结束时间必须晚于开始时间。',
        '安全提示和负责人，并确定报名截止时间。未单独设置时，报名截止时间取活动开始时间。人数上限必须是正整数。报名截止时间不能晚于开始时间，结束时间必须晚于开始时间。')
    assert source != original
    for identifier, end in (('FR-07.1.3', 'FR-07.2.1'), ('FR-10.1.3', 'FR-10.2')):
        block = detailed.split(f'**{identifier}【P0】**', 1)[1].split(f'**{end}【P0】**', 1)[0].strip()
        source = source.replace(f'{end}【P0】', f'{identifier}【P0】{block}\n\n{end}【P0】', 1)
    for phrase, before in (('补充提示的数量按当前各件记录计算。', 'FR-09.1.1【P0】'),
                           ('撤销误记、调整限制和关闭相关申诉，要作为同一次完整处理保持一致。', 'FR-14.2【P0】')):
        paragraph = next(line for line in detailed.splitlines() if line.startswith(phrase))
        source = source.replace(before, f'{paragraph}\n\n{before}', 1)
    feature_html = []
    feature_md = ['# 4 System Features 系统功能', '各功能统一遵循角色授权、截止时间、状态变化和重试规则。完整需求见附录 D。']
    for index, (name, priority, result, refs) in enumerate(FEATURES, start=1):
        block = f'''## 4.{index} System feature {chr(64 + index)} {name}
### 4.{index}.1 Description and priority 描述与优先级
{priority}
### 4.{index}.2 Action/result 操作与结果
{result}
### 4.{index}.3 Functional requirements 功能需求
{refs}'''
        feature_heading = expand_block('\n\n'.join(feature_md[:2])) if index == 1 else ''
        feature_html.append(f'<section class="feature">{feature_heading}{expand_block(block)}</section>')
        feature_md.append(block)
    appendix = '# 附录 A' + source.split('# 附录 A', 1)[1]
    appendix = re.sub(r'业务规则的来源见 \[R3\].*?检查过文档不代表程序已经通过测试。',
        '逐项检查正常、拒绝和异常结果，记录输入、环境、预期、实际及证据。下表给出验收时应覆盖的代表场景。', appendix, count=1)
    details = requirement_details(source)
    expected = {match[1] for line in source.splitlines() if (match := REQ.match(line))}
    observed = {match[1] for line in details.splitlines() if (match := REQ.match(line))}
    detailed_ids = {match[1] for line in detailed.splitlines() if (match := REQ.match(line.replace('**', '')))}
    assert expected == observed == detailed_ids and len(expected) == 95, (expected - observed, observed - detailed_ids)
    intro = f'<p class="label">软件架构与设计 / Lab 8</p><h1 class="title">软件需求规格说明书</h1><p class="project">{PROJECT}</p><p class="meta">需求基线 A v1.3 · 2026 年 12 月 12 日</p>'
    sections = [expand_block(OVERVIEW), *feature_html, expand_block(QUALITY), expand_block(appendix),
                f'<section class="numbered-details">{expand_block(details)}</section>']
    content = '\n'.join(sections)
    (HERE / 'lab8.html').write_text(f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>Lab 8 软件需求规格说明书</title><style>{CSS}</style><main>{intro}{content}</main></html>', encoding='utf-8')
    (HERE / 'submission_source.md').write_text(f'# {PROJECT}\n\n软件需求规格说明书 · A v1.3\n\n' + '\n\n'.join([OVERVIEW, *feature_md, QUALITY, appendix, details]), encoding='utf-8')
    print(f'Built Lab 8 HTML with {len(observed)} numbered requirements.')


if __name__ == '__main__':
    build()
