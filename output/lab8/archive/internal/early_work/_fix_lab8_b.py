from pathlib import Path
from docx import Document
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph

path=Path(__file__).parent/'Lab8_SRS_b.docx'
d=Document(path)
body=d._element.body
nodes=list(body)
def txt(n):
    return ''.join(n.xpath('.//w:t/text()')) if n.tag.endswith('}p') else ''
def heading(s): return s in txt(n) if False else False

starts={
 'intro':'1 引言','overall':'2 整体描述与系统边界','business':'3 主业务路径与协同规则',
 'features':'4 功能需求','data':'5 数据需求与一致性','interfaces':'6 外部接口需求',
 'nfr':'7 非功能需求与验收条件','acceptance':'8 验收场景与需求追踪',
 'risks':'9 交付物与待确认事项','compare':'附录 A 原稿检查结果与修改说明',
 'trace':'附录 B 需求追踪表','demo':'附录 C 教学演示环境'}
positions={}
for i,n in enumerate(nodes):
    t=txt(n)
    for k,v in starts.items():
        if t==v: positions[k]=i
keys=list(starts)
assert len(positions)==len(keys),positions
ordered=sorted(positions.items(),key=lambda x:x[1])
segments={}
for ix,(k,start) in enumerate(ordered):
    end=ordered[ix+1][1] if ix+1<len(ordered) else next(i for i,n in enumerate(nodes) if n.tag.endswith('}sectPr'))
    segments[k]=nodes[start:end]

def ptext(n): return txt(n).strip()
def set_text(n,s):
    p=Paragraph(n,d._body)
    for r in p.runs:r.text=''
    p.add_run(s)
def findp(segment,exact):
    return next(n for n in segment if n.tag.endswith('}p') and ptext(n)==exact)
def set_heading(segment,old,new):
    n=findp(segment,old); p=Paragraph(n,d._body);p.text=new;p.style='Heading 1' if new.split()[0].count('.')==0 else 'Heading 2'
def add_para(text,style='Normal'):
    p=d.add_paragraph(text,style=style); n=p._p;p._element.getparent().remove(n);return n

# Normalize the Introduction against the course template while retaining its content.
intro=segments['intro']
rename={'1.1 目的与读者':'1.1 Purpose','1.2 范围与优先级':'1.4 Product Scope','1.3 术语与文档约定':'1.2 Document Conventions','1.4 参考资料与维护信息':'1.6 References'}
for old,new in rename.items():
    n=findp(intro,old);p=Paragraph(n,d._body);p.text=new;p.style='Heading 2'
# Add explicit audience / additional information / team contact entries.
intro.extend([add_para('1.3 Intended Audience and Reading Suggestions','Heading 2'),
              add_para('读者包括课程指导老师、开发与测试成员、活动领队及运营管理员。建议先阅读范围、角色与假设，再阅读系统特性和验收场景。'),
              add_para('1.5 Contact Information and SRS Team','Heading 2'),
              add_para('编写、评审及批准人员：由课程小组填写成员姓名、学号与职责。')])
# Put the terminology table under document conventions, before product scope.
term_table=next(n for n in intro if n.tag.endswith('}tbl'))
intro.remove(term_table)
conv=findp(intro,'1.2 Document Conventions')
intro.insert(intro.index(conv)+1,term_table)

overall=segments['overall']
overall.extend([add_para('2.5 User Documentation','Heading 2'),
                add_para('系统应提供普通用户、活动领队、装备管辖领队及公司管理员的操作指南；课程交付包括演示账号准备说明。'),
                add_para('2.6 Design and Implementation Constraints','Heading 2'),
                add_para('系统采用浏览器访问；服务器统一使用 Asia/Shanghai（UTC+8）解释业务截止时间。具体技术栈在系统设计阶段确定。'),
                add_para('2.7 Assumptions and Dependencies','Heading 2'),
                add_para('以下为本期需求基线采用的项目假设，后续若课程组决定变更，应同步更新相关 FR、BR 与验收用例。')])
assumption_rows=[
 ('ASM-01 违规累计','在任意连续 30 天内发生 3 次有效违规时，暂停新增报名和预约 30 天；停权期内新增违规不延长本轮停权。'),
 ('ASM-02 活动变更','已存在有效报名的活动如需变更时间、地点、路线或难度，取消原活动并复制为新草稿重新审核，用户重新报名；原活动记录保留。'),
 ('ASM-03 预约履约','预约取用后 2 小时仍未确认借出时自动取消；若应还时间更早，则以应还时间为截止。'),
 ('ASM-04 申诉与演示数据','用户在收到违规通知后 7 天内可申诉；课程演示审计记录保留至少 90 天，课程验收复查完成后清理或脱敏测试业务数据。'),
 ('ASM-05 装备管理','装备按唯一实物实例管理，不以同类装备数量池预约；每个实例独立检查占用、借还及损坏状态。'),
 ('ASM-06 外部依赖','核心流程仅依赖站内通知和互联网连接；地图与短信为可选服务。未接入短信时，账号验证使用邮箱或受限教学验证通道。'),
 ('ASM-07 性能验收环境','性能验收采用 100 个并发用户、10 分钟、100 个活动、200 件装备实例和 1 万条历史记录作为基线，记录测试环境并按 NFR-01、NFR-02 判定。'),
 ('ASM-08 备份恢复','演示环境每日备份数据库；验收前完成一次恢复演练，目标恢复点不超过 24 小时、恢复耗时不超过 2 小时。')]
table=d.add_table(rows=0,cols=2)
tbl=table._tbl
tbl.getparent().remove(tbl)
overall.append(tbl)
for row in [('假设编号','项目基线'),*assumption_rows]:
    cells=table.add_row().cells
    for c,v in zip(cells,row): c.text=v

business=segments['business'];features=segments['features']
set_heading(business,'3 主业务路径与协同规则','4.1 主业务路径与协同规则')
for old,new in [('3.1 活动与装备主路径','4.1.1 活动与装备主路径'),('3.2 必须保持的业务规则','4.1.2 业务规则'),('3.3 状态流转与异常出口','4.1.3 状态流转与异常出口')]:
    n=findp(business,old);p=Paragraph(n,d._body);p.text=new;p.style='Heading 2'
set_heading(features,'4 功能需求','4 系统特性与功能需求')
for n in features:
    t=ptext(n)
    if t.startswith('4.') and n.tag.endswith('}p'):
        p=Paragraph(n,d._body);p.style='Heading 2'

interfaces=segments['interfaces'];set_heading(interfaces,'6 外部接口需求','3 External Interface Requirements')
for old,new in [('6.1 用户界面','3.1 User Interfaces'),('6.2 软件、通信与硬件接口','3.2 Software, Hardware and Communication Interfaces')]:
    n=findp(interfaces,old);p=Paragraph(n,d._body);p.text=new;p.style='Heading 2'
nfr=segments['nfr'];set_heading(nfr,'7 非功能需求与验收条件','5 Other Nonfunctional Requirements')
for old,new in [('7.1 性能与容量（建议基线）','5.1 Performance and Capacity'),('7.2 安全与隐私','5.3 Security and Privacy'),('7.3 可靠性、恢复与可维护性','5.4 Reliability, Recovery and Maintainability')]:
    n=findp(nfr,old);p=Paragraph(n,d._body);p.text=new;p.style='Heading 2'
# Safety is required by the course SRS outline and is distinct from security.
nfr.extend([add_para('5.2 Safety','Heading 2'),add_para('NFR-SAF-01 活动提交审核前，系统应检查路线、难度、安全提示和负责人均已填写；缺少任一项时阻止提交并指出字段。NFR-SAF-02 管理员取消或中止已发布活动后，系统应为所有有效报名者生成站内重要通知。')])

# Resolve review-draft language and align priority labels with committed scope.
for n in nodes:
    if n.tag.endswith('}p'):
        t=txt(n)
        t=t.replace('建议基线：','本项目要求：').replace('FR-15 建议基线：','FR-15 系统应：').replace('新增建议基线。','本项目要求。')
        t=t.replace('请求比例建议为','请求比例为').replace('目标数据恢复点','数据恢复点目标')
        t=t.replace('建议每日备份数据库','系统应每日备份数据库')
        # Turn scope decision into normative requirement text.
        t=t.replace('若实现，应在看板旁明确口径、分母及零分母处理','如后续版本实现，应在看板旁明确口径、分母及零分母处理')
        # Remove embedded unresolved/approval language from body text.
        if t!=txt(n):set_text(n,t)

# Reorder into the course's five required sections and appendices.
for n in list(body):
    if n.tag.endswith('}p') or n.tag.endswith('}tbl'): body.remove(n)
new_order=[]
def H(text): return add_para(text,'Heading 1')
new_order+=segments['intro']+segments['overall']
new_order+=segments['interfaces']
new_order+=business+features
new_order+=nfr
new_order += [H('附录 A 数据需求与一致性')]+segments['data']
new_order += [H('附录 B 验收场景')]+segments['acceptance']
new_order += [H('附录 C 交付物与风险')]+segments['risks']
new_order += segments['compare']
new_order += [H('附录 E 需求追踪表')]+segments['trace']
new_order += segments['demo']
sect=next(n for n in nodes if n.tag.endswith('}sectPr'))
for n in new_order: body.insert(body.index(sect),n)

# Remove the unresolved-decision table; its decisions are now in section 2.7.
pending=next((t for t in d.tables if t.rows and t.cell(0,0).text.strip()=='待确认项'),None)
if pending: pending._element.getparent().remove(pending._element)
# Keep original-deficiency comparison table as a clearly titled appendix.
for n in body:
    if txt(n)=='附录 A 原稿检查结果与修改说明':
        p=Paragraph(n,d._body);p.text='附录 D 原稿不足与修订对照';p.style='Heading 1'
# Clean terminology that falsely marks requirements as provisional.
for n in body:
    if n.tag.endswith('}tbl'):
        for cell in n.xpath('.//w:tc'):
            for p in cell.xpath('./w:p'):
                t=txt(p).replace('规则（原稿未明确的细节为建议基线）','规则（本项目基线）')
                for phrase in ['若课程要求终身累计，须同步调整 FR-15、FR-16 与 AT-08。','须核对课程资源和要求。']:
                    t=t.replace(phrase,'')
                if t!=txt(p):set_text(p,t)
for section in d.sections:
    for p in section.footer.paragraphs:
        for r in p.runs:r.text=r.text.replace('SRS V1.1','SRS V1.3')
d.core_properties.title='户外健身活动与共享装备协同调度平台 SRS'
d.core_properties.comments='课程模板对齐版'
d.save(path)
print(path)
