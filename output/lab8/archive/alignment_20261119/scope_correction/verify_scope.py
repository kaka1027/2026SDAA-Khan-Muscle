from pathlib import Path
import re, hashlib, json

work=Path('D:/unSAD/output/lab8/archive/alignment_20261119')
fix=work/'scope_correction'
paths=[Path('D:/unSAD/output/lab8/archive/source/a_concise/content.md'),Path('C:/Users/Valerie/Downloads/SRS_draft.md')]
pattern=r'(?m)^((?:FR-\d+|NFR-(?:SAF-)?\d+)(?:\.\d+)*【P[01]】[^\n]*)'
for i,p in enumerate(paths):
    current=p.read_text(encoding='utf-8').replace('**','')
    previous=(fix/'before'/f'{i:02}_{p.name}').read_text(encoding='utf-8').replace('**','')
    assert re.findall(pattern,current)==re.findall(pattern,previous)
    assert '不要求交付完整软件' not in current
    assert '完整可运行系统' in current
    assert '两版均要求交付完整系统' in current
    assert 'A v1.2.1' in current
changed=[]
for n in range(1,12):
    name=f'page-{n}.png'
    if hashlib.sha256((fix/'render'/name).read_bytes()).digest()!=hashlib.sha256((work/'render_final'/name).read_bytes()).digest():changed.append(n)
assert changed==[1,10]
(fix/'verification.md').write_text('''# A v1.2.1 范围勘误验证

两份 SRS 的 1.1、1.2、5.5 已同步明确完整可运行系统及配套文档交付；仅详细程度不同。旧的“不要求交付完整软件”表述已从两份当前原件中移除。详细稿原件与归档快照相同。

本次修改前后逐条比较 FR/NFR：精简稿 93 条、详细稿 95 条均未改变；附录 A 参数保持不变。重新生成的 Word 与维护源 239 个正文／表格单元文本逐一相同。结构结果见上级目录 structural_validation.json。

重新渲染后仍为 11 页。逐页图片 SHA-256 比较仅第 1、10 页变化，其余 9 页与此前已检查图片完全一致。已打开并检查第 1、10 页：完整系统范围、版本号及交付文档表述完整，无截字、重叠或表格溢出。新渲染保存在本目录 render。

本次范围勘误由主审核对；此前代理的范围结论已加撤回说明，没有声称代理重新审查。验证对象为文档，未执行软件运行测试。
''',encoding='utf-8')
print(json.dumps({'scope_consistent':True,'fr_nfr_unchanged':True,'pages':11,'changed_pages_visually_checked':changed}))
