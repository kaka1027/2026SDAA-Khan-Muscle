from pathlib import Path
from collections import Counter
import re, json, hashlib
from docx import Document
from docx.oxml.ns import qn

ROOT=Path('D:/unSAD')
WORK=Path(__file__).resolve().parent
source=ROOT/'output/lab8/archive/source/a_concise/content.md'
md=Path('C:/Users/Valerie/Downloads/SRS_draft.md')
docx=ROOT/'output/lab8/Lab8_SRS_a_concise.docx'
c=source.read_text(encoding='utf-8')
m=md.read_text(encoding='utf-8').replace('**','')
oldc=(WORK/'before/content.md').read_text(encoding='utf-8-sig')
oldm=(WORK/'before/SRS_draft.md').read_text(encoding='utf-8-sig').replace('**','')
pattern=r'(?m)^((?:FR-\d+|NFR-(?:SAF-)?\d+)(?:\.\d+)*)【(P[01])】'
def collect(s):
    matches=list(re.finditer(pattern,s));result={}
    assert len(matches)==len(set(x[1] for x in matches))
    for i,x in enumerate(matches):
        end=matches[i+1].start() if i+1<len(matches) else len(s)
        body=s[x.end():end]
        body=re.split(r'(?m)^#',body)[0]
        result[x[1]]={'priority':x[2],'body':re.sub(r'\s+','',body)}
    return result
cr,mr,ocr,omr=map(collect,[c,m,oldc,oldm])
assert {k:v['priority'] for k,v in cr.items()}=={k:v['priority'] for k,v in ocr.items()}
assert {k:v['priority'] for k,v in mr.items()}=={k:v['priority'] for k,v in omr.items()}
expected={f'FR-{i:02}' for i in range(1,31)}|{f'NFR-{i:02}' for i in range(1,10)}|{'NFR-SAF-01','NFR-SAF-02'}
assert {k.split('.')[0] for k in cr}=={k.split('.')[0] for k in mr}==expected
assert set(mr)-set(cr)=={'FR-07.1.3','FR-10.1.3'}
for k,v in cr.items():
    assert mr[k]['body'].startswith(v['body']), k
    assert v['body']!=ocr[k]['body'],k
for k,v in mr.items():assert v['body']!=omr[k]['body'],k

for s in [c,m]:
    assert '\u2014' not in s and '\u2013' not in s
    assert '不要求交付完整软件' not in s
    assert '完整可运行系统' in s and 'P0、P1' in s
    assert len(re.findall(r'(?m)^# 附录 [ABC] ',s))==3
    for reference in re.findall(r'\b(?:FR-\d+|NFR-(?:SAF-)?\d+)(?:\.\d+)*',s):
        assert reference in mr or any(k.startswith(reference+'.') for k in mr),reference
assert len(re.findall(r'(?m)^## D\d{2} ',m))==13
assert md.read_bytes()==(WORK/'SRS_draft.md').read_bytes()

doc=Document(docx)
actual=[]
for element in doc.element.body:
    if element.tag==qn('w:p'):
        t=''.join(x.text or '' for x in element.iter(qn('w:t')))
        if t.strip():actual.append(t)
    elif element.tag==qn('w:tbl'):
        for row in element.findall(qn('w:tr')):
            for cell in row.findall(qn('w:tc')):
                actual.append(''.join(x.text or '' for x in cell.iter(qn('w:t'))))
expected_text=[]
for line in c.splitlines():
    line=line.strip()
    if not line:continue
    if line.startswith('|'):
        if re.fullmatch(r'[| :\-]+',line):continue
        expected_text.extend(x.strip() for x in line.strip('|').split('|'))
    else:expected_text.append(re.sub(r'^(?:@title |@subtitle |@meta |#{1,3} )','',line))
assert expected_text==actual, 'Word text does not match maintained source'
for item in json.loads((WORK/'backup_hashes.json').read_text(encoding='utf-8-sig')):
    assert hashlib.sha256(Path(item['Path']).read_bytes()).hexdigest().upper()==item['Hash']
assert (WORK/'before/Lab8_SRS_a_concise.docx').read_bytes()!=docx.read_bytes()

rows=['# 重写前后逐条对应','', '本表保留每条原文与重写正文，供人工检查表达变化。自动检查只确认编号、优先级、文本包含关系和文件完整性，不自动证明语义等价。','', '| 编号 | 优先级 | 原精简稿 | 重写后的精简稿 | 详细版补充 |','|---|---|---|---|---|']
for k,v in cr.items():
    extra=mr[k]['body'][len(v['body']):] or '与精简稿采用同一规则。'
    rows.append(f"| {k} | {v['priority']} | {ocr[k]['body']} | {v['body']} | {extra} |")
for k in set(mr)-set(cr):
    rows.append(f"| {k} | {mr[k]['priority']} | 详细稿独有子项，原文：{omr[k]['body']} | 精简稿对应原则保留在父级需求及附录 B。 | {mr[k]['body']} |")
(WORK/'clause_comparison.md').write_text('\n'.join(rows)+'\n',encoding='utf-8')
report={
'main_requirement_count':len(expected),'concise_clause_count':len(cr),'detailed_clause_count':len(mr),
'all_original_ids_and_priorities_preserved':True,'every_requirement_rewritten':True,
'shared_rules_embedded_verbatim_in_detailed_version':True,
'detailed_only_clauses':sorted(set(mr)-set(cr)),
'extra_explanation_clauses':[k for k in cr if mr[k]['body']!=cr[k]['body']],
'docx_text_units_matching_source':len(actual),'detailed_snapshot_identical':True,'backup_hashes_intact':True,
'acceptance_examples_preserved':13,
'sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [docx,source,md]},
'software_tests_executed':False}
(WORK/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k not in {'sha256','extra_explanation_clauses'}},ensure_ascii=True,indent=2))
