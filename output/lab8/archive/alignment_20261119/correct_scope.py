from pathlib import Path
import shutil, re, json

root=Path('D:/unSAD')
work=root/'output/lab8/archive/alignment_20261119'
fix=work/'scope_correction'
before=fix/'before'
before.mkdir(parents=True,exist_ok=True)
src=root/'output/lab8/archive/source/a_concise/content.md'
md=Path('C:/Users/Valerie/Downloads/SRS_draft.md')
doc=root/'output/lab8/Lab8_SRS_a_concise.docx'
build=src.parent/'build.py'
files=[src,md,doc,build,root/'README.md']+list(work.glob('*.md'))+list(work.glob('*validation.json'))
for i,p in enumerate(files):
    dest=before/f'{i:02}_{p.name}'
    assert not dest.exists(), dest
    shutil.copy2(p,dest)
(fix/'backup_manifest.json').write_text(json.dumps([str(p) for p in files],ensure_ascii=False,indent=2),encoding='utf-8')

purpose='规定平台功能、业务规则、接口与质量要求，作为设计、开发和验收的共同依据。本项目交付满足本 SRS 范围内 P0、P1 要求的完整可运行系统，以及配套设计、测试与用户文档。两版 SRS 描述同一系统和交付范围，精简版概括需求，Markdown 详细展开业务规则与验收场景；验证须如实记录，未执行不得记通过。'
project='交付完整可运行系统及配套 SRS、图、数据库设计、接口说明、测试计划与结果、部署配置及恢复指南；需求、设计、实现与验证按编号关联。验证记录环境、预期、实际和差异，未执行不得记通过；验证索引见附录 C。'
def replace_section(s,heading,body):
    pat=r'(?m)(^## '+re.escape(heading)+r'[^\n]*\n).*?(?=^#{1,3} |\Z)'
    s,n=re.subn(pat,lambda match:match[1]+body+'\n\n',s,count=1,flags=re.S)
    assert n==1,heading
    return s
for p in [src,md]:
    s=p.read_text(encoding='utf-8')
    s=replace_section(s,'1.1 ',purpose)
    s=replace_section(s,'5.5 ',project)
    s=s.replace('A v1.2','A v1.2.1')
    s=s.replace('精简版保留业务约束，详细稿展开流程与验收；','两版均要求交付完整系统，精简版概括需求，详细稿展开流程与验收；')
    p.write_text(s,encoding='utf-8')
(work/'SRS_draft.md').write_bytes(md.read_bytes())
build.write_text(build.read_text(encoding='utf-8').replace('A v1.2','A v1.2.1'),encoding='utf-8')

note='> 范围勘误（用户澄清，A v1.2.1）：两版 SRS 均要求交付完整系统，差别仅为详细程度。此前把“精简版用于提交”解释为“只交文档、不交完整系统”是审查者误解；相关范围裁定撤回。本注修正范围判断，不表示原代理重新审查了勘误版本。详见 [范围勘误记录](scope_correction/correction.md)。\n\n'
for name in ['concise_issues.md','md_issues.md','alignment_before.md','alignment_review_round2.md','md_review_round2.md']:
    p=work/name;s=p.read_text(encoding='utf-8')
    s=s.replace('\n\n','\n\n'+note,1)
    lines=s.splitlines()
    for i,l in enumerate(lines):
        if name=='md_issues.md' and l.startswith('| M01 |'):
            if '已修订并复查关闭' in l:
                lines[i]='| M01 | 已修订并复查关闭 | 1.1、1.2、5.5 | 原“MD 扩大交付范围”判断撤回；两版统一要求完整可运行系统及配套文档。 |'
            else:
                lines[i]='| M01 | 原 MD 1.1 明确交付完整软件；原精简稿仅承诺设计文档 | 两稿存在范围冲突，但原 MD 的完整系统范围符合用户意图；此前要求缩减 MD 范围属于审查错误 | 修正精简稿并恢复 MD：两版均交付完整系统，仅详略不同 | 已按用户澄清纠正 |'
        elif name=='concise_issues.md' and l.startswith('| C01 |'):
            if '已修订并复查关闭' in l:
                lines[i]='| C01 | 已修订并复查关闭 | 1.1、1.2、5.5 | 两版均规定完整系统及配套文档交付；精简稿概括、MD 详细展开。 |'
            else:
                lines[i]='| C01 | 交付范围；1.1、1.2 | 原精简稿称不要求完整软件，与用户意图不符 | 错将精简文档理解为缩减系统交付范围 | 两版均要求完整可运行系统及配套文档，区别仅为详略 | 已按用户澄清纠正 |'
        elif name=='alignment_before.md' and l.startswith('| A-01 |'):
            lines[i]='| A-01 | 直接冲突；1.1 | 原精简稿称不要求完整软件，MD 要求完整软件；用户确认两版均应交付完整系统。 | 原建议方向撤回：应修正精简稿并保留 MD 的完整系统范围，仅区分详略。 |'
        elif name=='alignment_review_round2.md' and l.startswith('| C01 '):
            lines[i]='| C01 文档关系／范围 | 原范围结论撤回，已由主审勘误 | A v1.2.1 两稿 1.1、1.2、5.5 均要求完整系统及配套文档；详略不同不缩减范围。 |'
        elif name=='alignment_review_round2.md' and l.startswith('| A-01 '):
            lines[i]='| A-01 交付范围 | 原范围结论撤回，已由主审勘误 | 原“MD 不再要求完整软件”修订方向错误；现已恢复两版均交付完整系统。 |'
        elif name=='md_review_round2.md' and l.startswith('| M01 '):
            lines[i]='| M01 交付范围不一致 | 原范围结论撤回，已由主审勘误 | 原 MD 的完整系统交付目标符合用户意图；A v1.2.1 两稿 1.1、1.2、5.5 已统一要求完整系统及配套文档。 |'
    p.write_text('\n'.join(lines)+'\n',encoding='utf-8')

p=work/'decisions.md';s=p.read_text(encoding='utf-8').replace('A v1.2','A v1.2.1')
s=s.replace('精简版用于课程交付，Markdown 用于后续实现细化。','两版 SRS 均规定完整系统及配套文档的交付要求；精简版概括需求，Markdown 提供详细描述。')
s=re.sub(r'(?m)^\| D-01 文档范围 .*$', '| D-01 文档范围 | 按用户澄清，两版均要求交付完整可运行系统及配套设计、测试、用户文档，仅详细程度不同。原“只交设计文档”裁定是审查误解，已撤回。 | 1.1、1.2、5.5；scope_correction/correction.md | C01、M01、A-01 |',s)
p.write_text(s,encoding='utf-8')
p=work/'alignment_after.md';s=p.read_text(encoding='utf-8').replace('A v1.2','A v1.2.1')
s=s.replace('日期：2026-11-19。结论：','日期：2026-11-19。范围勘误：依据用户澄清，两版均要求完整系统交付，原缩减范围的判断已撤回，见 [勘误记录](scope_correction/correction.md)。此前代理复查基于 A v1.2；主审已完成本次范围修正的同步核对。结论：')
s=s.replace('是课程交付稿；','为精简 SRS；')
s=s.replace('允许详略不同，业务变更须同步两稿；','两版均要求完整可运行系统及配套文档交付，允许详略不同，业务变更须同步两稿；')
s=s.replace('- 统一范围、角色互斥','- 按用户澄清统一完整系统交付范围；同步角色互斥')
s=s.replace('11 页渲染图片均逐页查看','原版 11 页渲染图片均逐页查看；本次勘误重新渲染并核对变化页，记录见 `scope_correction/verification.md`。原检查')
p.write_text(s,encoding='utf-8')
p=root/'README.md';s=p.read_text(encoding='utf-8').replace('A v1.2','A v1.2.1')
s=s.replace('Lab 8 当前交付 SRS 精简版','Lab 8 当前精简 SRS')
s=s.replace('**课程交付：[','**精简 SRS：[')
s=s.replace('Lab 8 当前交付与实现依据','Lab 8 当前两版 SRS')
s=s.replace('- 实现依据：','- 详细 SRS：')
s=s.replace('Lab 8 当前两版 SRS（2026-11-19 A v1.2.1）：','Lab 8 当前两版 SRS（2026-11-19 A v1.2.1）：\n\n两版均要求交付完整可运行系统及配套设计、测试与用户文档，区别仅为详细程度。精简版概括需求，Markdown 详细展开规则与验收场景。此前“精简版只要求交文档”的解释已纠正。')
p.write_text(s,encoding='utf-8')
(fix/'correction.md').write_text('''# 完整系统交付范围勘误

用户澄清：两版 SRS 都要求交付完整系统，Markdown 只是更详细。原“精简版仅交设计文档，因此 MD 应缩减完整软件承诺”的判断由审查者错误推断，现明确撤回，不归因于用户变更系统目标。

当前版本 A v1.2.1。两稿 1.1 明确交付范围为满足本 SRS P0、P1 要求的完整可运行系统及配套设计、测试、用户文档；1.2 明确详略不同不缩减范围；5.5 将系统、接口、测试结果、部署与恢复资料列为交付内容。两稿共用业务规则和验收要求。

同步纠正 C01、M01、A-01 及 D-01 的原错误裁定、最终复查报告和根 README。原代理报告加勘误说明，未冒称代理重新复核；勘误前原件保存在本目录 before，清单见 backup_manifest.json。

本次未更改 FR/NFR 条款和附录参数。文档修订及排版核验不代表完整系统已经开发完成或测试通过。
''',encoding='utf-8')
print('Corrected both original SRS files, snapshot, scope decisions, review records and README to A v1.2.1.')
