from pathlib import Path
import re, shutil, hashlib, json

ROOT=Path('D:/unSAD')
WORK=Path(__file__).resolve().parent
SOURCE=ROOT/'output/lab8/archive/source/a_concise/content.md'
MD=Path('C:/Users/Valerie/Downloads/SRS_draft.md')
DOCX=ROOT/'output/lab8/Lab8_SRS_a_concise.docx'
before=WORK/'before'
before.mkdir(exist_ok=True)
for p in [SOURCE,MD,DOCX,ROOT/'README.md']:
    target=before/p.name
    if target.exists(): raise RuntimeError(f'Backup already exists: {target}')
    shutil.copy2(p,target)

titles={
'1':'Introduction 引言',
'1.1':'Purpose 目的',
'1.2':'Document conventions 文档约定',
'1.3':'Intended audience 预期读者',
'1.4':'Additional information 补充信息',
'1.5':'Contact information/SRS team members 联系方式与 SRS 团队成员',
'1.6':'References 参考资料',
'2':'Overall Description 总体描述',
'2.1':'Product perspective 产品背景',
'2.2':'Product functions 产品功能',
'2.3':'User classes and characteristics 用户类别与特征',
'2.4':'Operating environment 运行环境',
'2.5':'User environment 用户环境',
'2.6':'Design/implementation constraints 设计与实现约束',
'2.7':'Assumptions and dependencies 假设与依赖',
'3':'External Interface Requirements 外部接口需求',
'3.1':'User interfaces 用户接口',
'3.2':'Hardware interfaces 硬件接口',
'3.3':'Software interfaces 软件接口',
'3.4':'Communication protocols and interfaces 通信协议与接口',
'4':'System Features 系统功能',
'5':'Other Nonfunctional Requirements 其他非功能需求',
'5.1':'Performance requirements 性能需求',
'5.2':'Safety requirements 活动安全需求',
'5.3':'Security requirements 信息安全需求',
'5.4':'Software quality attributes 软件质量属性',
'5.5':'Project documentation 项目文档',
'5.6':'User documentation 用户文档',
}
features=['账号和责任交接','活动组织和参与','装备预约与借还','活动与装备协同','违规处理和申诉','通知和操作记录','统计和工作台']
for i,name in enumerate(features,1):
    titles[f'4.{i}']=f'System feature {chr(64+i)} {name}'
    for j,label in enumerate(['Description and priority 描述与优先级','Action/result 操作与结果','Functional requirements 功能需求'],1):
        titles[f'4.{i}.{j}']=label

def body(s):
    return '\n'.join(l for l in s.splitlines() if not l.startswith('#'))

records=[]
for p in [SOURCE,MD]:
    old=p.read_text(encoding='utf-8-sig')
    seen=[]
    def replace(m):
        level,num,oldtitle=m.groups()
        if num not in titles: return m[0]
        seen.append(num)
        return f'{level} {num} {titles[num]}'
    new=re.sub(r'(?m)^(#{1,3}) (\d+(?:\.\d+)*) (.+)$',replace,old)
    assert set(seen)==set(titles)
    assert body(old)==body(new)
    p.write_text(new,encoding='utf-8')
    records.append({'file':str(p),'aligned_headings':len(seen),'non_heading_content_unchanged':True})
shutil.copy2(MD,WORK/'SRS_draft.md')
shutil.copy2(SOURCE,WORK/'concise_source.md')
(WORK/'verification.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
(WORK/'heading_mapping.md').write_text('# 与手册第 5 页标题对照\n\n英文标题沿用手册，中文为阅读辅助。System feature A/B 是模板占位名称，本项目继续扩展至 G，并附具体模块名称。附录是项目补充内容，手册未规定其标题，因此保留。\n\n| 编号 | 对齐后的标题 |\n|---|---|\n'+'\n'.join(f'| {k} | {v} |' for k,v in titles.items())+'\n',encoding='utf-8')
print('Aligned',len(titles),'headings in each version; body unchanged.')
