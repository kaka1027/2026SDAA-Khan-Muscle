from pathlib import Path
import re, shutil

ROOT=Path('D:/unSAD')
WORK=Path(__file__).resolve().parent
source=ROOT/'output/lab8/archive/source/a_concise/content.md'
destination=Path('C:/Users/Valerie/Downloads/SRS_draft.md')

# 第二遍编辑：先保留第一稿，再修正容易误读的措辞。
changes={
'在约定取用时间开始后、取用截止时间之前':'从约定取用时刻起、到取用截止时间之前',
'从未借出、已经取消或超时未取用的旧预约，不需要归还记录。':'已经取消或超时未取用，而且从未借出的旧预约，不需要归还记录。',
'如果做不到，就拒绝这次减少名额的操作，保留原上限。':'如果新上限会低于有效报名人数，就拒绝这次减少名额的操作，保留原上限。',
'冻结':'确定并固定',
'资料审核和装备能否使用是两回事。':'修改装备介绍资料时要审核，装备当前的使用状态则按下面的规则处理。',
'原来的术语是装备实例。':'这也就是需求和设计中所说的装备实例。',
'请求复核或按 FR-16 申诉':'请求重新核查或按 FR-16 申诉',
'都要在触发后 60 秒内完成':'都要在相应事件发生后 60 秒内完成',
}
final=[]
for name in ['concise','detailed']:
    s=(WORK/'draft'/f'{name}.md').read_text(encoding='utf-8')
    for old,new in changes.items():s=s.replace(old,new)
    assert '\u2014' not in s and '\u2013' not in s
    final.append(s)
source.write_text(final[0],encoding='utf-8')
destination.write_text(final[1],encoding='utf-8')
(WORK/'SRS_draft.md').write_text(final[1],encoding='utf-8')
(WORK/'concise_final_source.md').write_text(final[0],encoding='utf-8')
build=source.parent/'build.py'
s=(WORK/'before/build.py').read_text(encoding='utf-8')
s=s.replace("subject='A v1.2.1 精简版'","subject='A v1.3 精简版'")
# 中文编号正文保持原样；只为需要续写的要求设置自然的段落间隔。
build.write_text(s,encoding='utf-8')
print('Published A v1.3 source, detailed original and version snapshot; original backups retained.')
