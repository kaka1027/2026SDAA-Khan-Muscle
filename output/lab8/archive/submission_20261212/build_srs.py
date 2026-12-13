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
这份说明书把平台里的用户角色、核心功能、业务规则、外部接口和验收标准定清楚，作为整个团队开发与测试的共同依据。课程项目最终会交付满足全部 P0 和 P1 需求的完整可运行系统，以及配套的设计、测试和用户文档。

## 1.2 Document conventions 文档约定
文档里用 FR 表示功能需求，用 NFR 表示非功能需求。P0 是必须先做扎实的核心能力，P1 是配套增强能力，这两类都在最终交付范围内。正文按功能模块概括要点，附录 D 则按原编号逐条展开；凡是引用父编号的地方，都自动包含它下面的全部子项。

## 1.3 Intended audience 预期读者
这份文档主要给指导教师、项目小组成员、用户代表、领队和管理员看。想了解产品定位和具体功能，重点看第 2 章和第 4 章；核对接口细节、非功能约束和验收标准，则看第 3 章、第 5 章以及后面的四个附录。

## 1.4 Additional information 补充信息
平台服务于自己存有一批公共装备、平时常组织户外活动的社团、高校户外队和本地运动组织。参与者在线上完成活动报名和装备预约，领队在线下核对实物并办理交接。项目只管组织自己持有的公共装备和内部活动流程。

## 1.5 Contact information/SRS team members 联系方式与 SRS 团队成员
项目小组一共五人，分别负责需求统筹、问题陈述与用例、架构与部署、核心业务流程，以及领域模型与数据库。组内由文档负责人统一维护最新基线，每位成员对照各自负责的部分核对需求，并留好个人贡献记录。

## 1.6 References 参考资料
[R1] M Faizan Khan，《Software Architecture and Design Lab Manual》，Week_8_Lab.pdf 第 5 至 6 页。手册正文写的是 Week 10，本报告按文件名沿用 Lab 8。

[R2] 课程课件《Lecture 2》，软件质量属性与模块化设计原则。

[R3] 同项目《选题说明与问题陈述》（Lab 6）、《4+1 架构设计》（Lab 7）和《数据库设计》（Lab 9）。

# 2 Overall Description 总体描述

## 2.1 Product perspective 产品背景
平台通过网页端把活动名额、公共装备档期和线下交接责任串到一起。每件公共装备在系统里都有唯一的资产编号；用户一次可以提交包含多件装备的预约单，单子里的每一条预约明细都对应一件具体实物和一段明确约定好的借期。

## 2.2 Product functions 产品功能
平台支持账号权限与领队责任移交、活动发起审核与报名、公共装备台账与借还验收、活动与装备取消联动、违规认定与申诉、消息通知与操作审计，以及基础统计和角色工作台。个人私人物品外借、商业租赁、在线支付押金、快递物流、GPS 定位、智能硬件、自动路线规划和跨机构商业结算，都不在项目范围内。

## 2.3 User classes and characteristics 用户类别与特征
普通用户用来报名活动、预约装备并查看自己的记录和消息。领队在拥有普通用户功能的同时，还负责带自己的活动、管自己名下的公共装备。管理员负责活动与装备审核、角色授权、例外和申诉裁定以及审计核查。同一个账号不能既是领队又是管理员，也不能给自己审核；领队和管理员以参与者身份报名活动时，照常占名额。

## 2.4 Operating environment 运行环境
系统提供中文网页界面，支持 Windows 11 上的 Chrome 和 Edge、Android 12 及以上的 Chrome 和 Edge，以及 iOS 16 及以上的 Safari。验收时采用厂商仍在维护的最新稳定版及上一个稳定主版本。所有核心操作适配 360、768 和 1440 像素宽度，不依赖鼠标悬停。

## 2.5 User environment 用户环境
大家用普通联网的手机或电脑就能操作。线下交接时，由装备的管辖领队当面核对借用人和实物状态后在系统里登记。如果提交过程中断网了，用户可以查回原请求的处理结果，重复点提交也不会把同一件事办两遍。

## 2.6 Design/implementation constraints 设计与实现约束
所有截止时间和资格判断都以服务器时钟为准，页面统一按 Asia/Shanghai（UTC+8）展示，接口交互携带明确时区。按天算的期限统一按 24 小时计算，周统计和月统计按当地自然周、自然月划分。按照 Lab 9 的要求，整个项目只使用一个集中式数据库。

## 2.7 Assumptions and dependencies 假设与依赖
平台正常运行依赖基本网络、准确的服务器时钟以及线下按规矩交接。短信和邮件用于对应渠道的身份验证，地图只作为可选辅助。报上活动名额不等于自动分到装备，成员仍需单独预约确认。后台参数改动会留痕，已经生效的预约承诺和已提交的申请期限仍按旧规则走。

# 3 External Interface Requirements 外部接口需求

## 3.1 User interfaces 用户接口
普通用户主要使用账号、活动、装备、个人记录和消息中心几个页面，领队和管理员则按各自角色进入对应工作台。提交报名或预约前，页面会把时间段和取消条件写清楚；操作失败时会直接说明原因，并给出原请求的查询入口。

## 3.2 Hardware interfaces 硬件接口
普通手机和电脑即可满足使用需求。管辖领队在现场用肉眼核对身份、装备实物和完好程度，再手动把结果录进系统。专用扫码枪、定位终端和智能装备柜都不在本次接入范围内。

## 3.3 Software interfaces 软件接口
可选的地图服务只接收必要的地点信息，一旦加载失败就退回显示纯文字地址。短信或邮件验证通道出故障时，用户只能换用另一个已绑定且验证过的渠道找回密码；如果实在没有备用渠道，页面会提示等待恢复或稍后再试，系统不提供管理员人工帮改密码。模拟验证只给虚构演示账号用，正式环境一律关闭。

## 3.4 Communication protocols and interfaces 通信协议与接口
正式上线走 HTTPS，本机开发调试允许用 HTTP。前后端接口用 JSON 传数据，响应里带上请求编号、业务码和可读提示，把未登录、越权、参数有误、资源冲突和服务异常分得清清楚楚。外部服务密钥只留在服务端，报错信息绝不把代码堆栈或密钥暴露给前端。
"""

FEATURES = [('账号和责任交接',
  'P0 覆盖注册登录、权限校验和责任移交；专门的移交操作页属于 P1。',
  '正常账号按各自角色办业务；被停用的账号仍保留查记录、提申诉和还装备的必要入口。领队卸任时，未完结的活动和装备责任需由接任人确认、管理员批准后整体转移。',
  'FR-01、FR-02、FR-26 规定了注册登录、验证渠道、角色互斥、账号停用以及责任移交的复核与生效。'),
 ('活动组织和参与',
  'P0 覆盖活动审核、报名取消、现场签到和完成确认；名单导出与例外申请配图属于 P1。',
  '领队把活动草稿送审，管理员批准后才能对外开放报名。系统严格卡住名额上限和截止时间，分清直接取消、例外审批、正常结束和中途叫停，把真实参与事实留下来。',
  'FR-03 至 FR-06、FR-22 规定了活动资料、审核流程、名额调整、重新报名、签到更正和例外取消申请。'),
 ('装备预约与借还',
  'P0 覆盖实物台账、资料审核、预约、线下交接和报损；独立借期配置和临时锁定属于 P1。',
  '预约成功后系统才会锁定对应实物的档期。线下由管辖领队核验借出、实际交回和验收。一次约多件时整单同成同败，约好之后再按明细逐件办理。',
  'FR-07 至 FR-10、FR-21、FR-23、FR-27、FR-30 规定了资料版本、冲突判断、单件取消、换装、待验收状态、报损证据和临时锁定。'),
 ('活动与装备协同',
  'P0 覆盖活动和装备的关联规则、借期覆盖校验以及取消时的同步联动。',
  '关联预约必须挂在借用人自己的有效报名下。退报或活动取消时，系统同步释放还没借出去的关联装备档期，同时保住独立预约以及已借出装备的归还责任。',
  'FR-11 至 FR-13 规定了借期覆盖活动时段、个人与领队准备视图，以及报名、名额和装备占用的一致更新。'),
 ('违规处理和申诉',
  'P0 覆盖违规核定、30 天限制和申诉流程；轻微与严重程度分类属于 P1。',
  '迟还按实际交回时间自动判断，缺席和损坏由管理员看证据核定。满三条有效违规时固定本轮依据并启动限制；如果事后撤销违规导致依据不足，马上解除限制。',
  'FR-14 至 FR-16、FR-25 规定了违规来源、去重规则、30 天窗口、首次阅读起算申诉、复核和裁定。'),
 ('通知和操作记录',
  'P0 覆盖站内通知、重要提醒和操作审计；普通提醒的个人偏好设置属于 P1。',
  '核心业务写库成功后同步生成通知任务和审计记录，通知推送如果失败会单独重试，不影响原业务。更正历史事实时必须走规定入口，原来的记录不能直接覆盖抹掉。',
  'FR-17、FR-18、FR-24、FR-28 规定了通知范围、分阶段失败记录与重试、不可关闭的重要提醒、日志检索和审计防篡改。'),
 ('统计和工作台',
  '预约和交接的事件留痕属于 P0；周月统计、角色工作台和细化预约报错提示属于 P1。',
  '系统按事件实际发生时间做周、月汇总，并按角色和归属关系在工作台列出待办。网络重试或重复提交不会把同一件事算两遍。',
  'FR-19、FR-20、FR-29 规定了首次发布、报名、归还、有效违规和新增用户的统计口径，以及工作台待办视图。')]

QUALITY = """# 5 Other Nonfunctional Requirements 其他非功能需求

## 5.1 Performance requirements 性能需求
NFR-01 和 NFR-02 定好了压测环境和抽样方式。在规定的数据量和 100 人并发规模下，列表页和详情页首屏 P95 不超过 3 秒，报名和预约接口 P95 不超过 1 秒，核心请求错误率不超过 1%。具体测试环境、请求配比和超时算法见附录 D。

## 5.2 Safety requirements 活动安全需求
NFR-SAF-01 和 NFR-SAF-02 要求活动提交时必须填全路线、难度、安全提示和负责人，缺一项就拦住；活动取消或中止时，必须通知操作前所有有效报名者，并把发送结果留下来供核查。

## 5.3 Security requirements 信息安全需求
NFR-03 至 NFR-05 覆盖了密码加盐慢哈希、登录会话失效、管理员敏感操作再验证、越权防护、隐私审计，以及备份和证据管理。符合条件的证据至少保留 90 天，起算和清理方式见附录 D。

## 5.4 Software quality attributes 软件质量属性
NFR-06 至 NFR-09 要求通过连续 2 小时稳定性测试、坚持每日备份并完成恢复演练。涉及名额和占用的关键写入必须做到要么全成功要么全回滚，拦住重复提交；哪怕后台定时任务晚了几秒，业务入口也要当场判清资格。

## 5.5 Project documentation 项目文档
项目需配套提交 SRS、4+1 架构图、数据库设计、接口说明、部署配置、恢复指南，以及测试计划和实测结果。所有文档按需求编号把设计、代码和测试串起来，如实记下环境、预期、实际结果和差异，还没测的项目要明说。

## 5.6 User documentation 用户文档
面向普通用户、领队和管理员分别提供操作指南，覆盖报名借还、带队工作台、活动装备审核以及申诉审计。指南里要把取消条件、常见报错和解决办法写明白，示例统一用虚构账号，不收集身份证号、支付信息或无关医疗隐私。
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
