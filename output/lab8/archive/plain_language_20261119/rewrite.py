from pathlib import Path
import re, json
from requirements import TEXT, DETAIL_ONLY, DETAIL_EXTRA
from sections import SECTIONS, MAJOR, PARAMETERS, STATES, TRACE, CASES

ROOT=Path('D:/unSAD')
WORK=Path(__file__).resolve().parent
old=(WORK/'before/content.md').read_text(encoding='utf-8-sig')
oldmd=(WORK/'before/SRS_draft.md').read_text(encoding='utf-8-sig').replace('**','')
rp=r'(?m)^((?:FR-\d+|NFR-(?:SAF-)?\d+)(?:\.\d+)*)【(P[01])】'
priorities=dict(re.findall(rp,old))
mdpriorities=dict(re.findall(rp,oldmd))
assert set(TEXT)==set(priorities),(set(priorities)-set(TEXT),set(TEXT)-set(priorities))
assert set(TEXT)|set(DETAIL_ONLY)==set(mdpriorities)

def paragraphs(s):
    # 用完整句子换段，保留每句文字；不把复杂要求压成一个段落。
    result=[]
    for block in s.split('\n\n'):
        if block.startswith('['):
            result.append(block);continue
        sentences=re.findall(r'.*?[。！？](?:[”"])?|.+$',block)
        out=''
        for sentence in sentences:
            if len(out)+len(sentence)>155 and out:
                result.append(out);out=''
            out+=sentence
        if out:result.append(out)
    return '\n\n'.join(result)

detail_sections={
'1.1':'这份详细版供小组设计、开发和测试时使用。读者可以按编号对照精简版，再通过这里的解释和例子理解边界情况。例子用来说明已有规则，不额外改变用户权限或处罚条件。',
'1.2':'详细稿的维护原件是 C:/Users/Valerie/Downloads/SRS_draft.md。项目 archive 目录中保存同版本快照。修改原件后，要同步快照和精简版中受影响的规则，避免大家拿到不同说法。',
'2.1':'“归还”分两步：用户先把实物交回来，领队再检查装备并完成验收。因此，按时交回与验收完成可能不是同一个时刻。判断迟还看实际交回时间，判断能否再借给别人还要看是否验收完成。',
'2.3':'例如，活动领队可以看自己活动的准备情况，但不因此获得其他领队装备的全部交接资料。账号停用和违规限制也要分开：停用会收窄账号功能，而违规限制只禁止新报名和新预约，具体见 FR-02.1、FR-15.3。',
'2.6':'例如，一段 7 天的期限指连续 7×24 小时，不是只数日历上跨过几个日期。记录时间必须能换算到同一时区，否则不能可靠地比较是否超过截止时间。',
'3.4':'请求编号用来找回某一次操作。JSON 是前后端共同使用的数据格式。业务代码让程序区分失败类型，文字提示则帮助用户理解下一步能怎么做。HTTPS 保护传输中的数据，本机调试例外不能直接带到正式部署。',
}

def requirement(key,detailed):
    body=TEXT.get(key,DETAIL_ONLY.get(key))
    if detailed and key in DETAIL_EXTRA:body+='\n\n'+DETAIL_EXTRA[key]
    p=mdpriorities[key] if detailed else priorities[key]
    mark=f'{key}【{p}】'
    if detailed:mark=f'**{mark}**'
    return mark+paragraphs(body)

blocks=re.split(r'(?m)^(#{1,3} [^\n]+)\n',old)
def compose(detailed=False):
    title='户外健身活动与共享装备协同调度平台'
    kind='详细版' if detailed else '精简版'
    out=([f'# {title}',f'软件需求规格说明书 A v1.3 {kind}','2026年11月19日'] if detailed else [f'@title {title}',f'@subtitle 软件需求规格说明书 A v1.3 {kind}','@meta 2026年11月19日'])
    consumed=[]
    for i in range(1,len(blocks),2):
        heading,body=blocks[i],blocks[i+1]
        if '附录' in heading:break
        h=re.match(r'^(#{1,3}) (\d+(?:\.\d+)*)\s',heading)
        assert h,heading
        level,number=h.groups()
        if number in SECTIONS:
            label,prose=SECTIONS[number]
            if detailed and number in detail_sections:prose+='\n\n'+detail_sections[number]
            if detailed and number=='1.6':
                prose+='\n\n[R6] 原详细稿曾引用飞书文档“列出 SRS 问题清单”：https://my.feishu.cn/docx/OozwdeJkPo8roDxMwWDcbJHYn6g。本轮没有读取核实其中内容，不能据此说其中列出的 B-Q01 至 B-Q14 已经处理。'
            out.extend([f'{level} {number} {label}',paragraphs(prose)])
        elif number in MAJOR:
            out.append(f'{level} {number} {MAJOR[number]}')
            if number=='4':out.append('下面按使用过程介绍功能。每项要求都要遵守第 2 章的角色权限、附录 A 的参数和附录 B 的状态规则。如果一次操作中途失败，或用户重复提交，统一按 NFR-08 处理。')
        elif number.endswith('.3') and number.startswith('4.'):
            out.append(f'{level} {number} 具体要求')
            keys=[k for k,p in re.findall(rp,body)]
            assert keys,number
            for key in keys:
                consumed.append(key);out.append(requirement(key,detailed))
                if detailed and key=='FR-07.1.2':out.append(requirement('FR-07.1.3',True))
                if detailed and key=='FR-10.1.2':out.append(requirement('FR-10.1.3',True))
        else:raise ValueError(number)
        # 第 5 章的需求直接位于二级标题下。
        if number in {'5.1','5.2','5.3','5.4'}:
            for key,p in re.findall(rp,body):
                consumed.append(key);out.append(requirement(key,detailed))
    assert set(consumed)==set(TEXT),(set(TEXT)-set(consumed))
    out.extend([PARAMETERS.strip(),STATES.strip(),TRACE.strip()])
    if detailed:
        out+=['# 附录 D 用实际情况检查规则','下面是准备执行的验收例子。程序完成后，测试人员还要填写实际结果并保存证据，现在不能把这些例子记成测试通过。']
        for name,given,want,refs in CASES:
            out += ['## '+name,'情况：'+given,'系统应该这样处理：'+want,'对应要求：'+refs+'。']
        out+=['其他原有规则也需要测试，例如活动开始后仍可处理按时提交的例外、用户未读时申诉期限不开始计算、已经用于处罚的记录不重复使用，以及独立预约不受活动取消影响。按附录 C 继续展开这些测试。','原稿来源说明：最初的 Markdown 标注含有来自 Doubao Work 的 AI 生成内容。本次重写过程见 [R4]。']
    return '\n\n'.join(out)+'\n'

draft=WORK/'draft'
draft.mkdir(exist_ok=True)
(draft/'concise.md').write_text(compose(),encoding='utf-8')
(draft/'detailed.md').write_text(compose(True),encoding='utf-8')
print(json.dumps({'concise_characters':len(compose()),'detailed_characters':len(compose(True)),'concise_requirements':len(priorities),'detailed_requirements':len(mdpriorities)}))
