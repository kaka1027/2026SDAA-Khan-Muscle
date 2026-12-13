from pathlib import Path
from collections import Counter
import re, json, hashlib
from docx import Document

root=Path('D:/unSAD/output/lab8')
work=root/'archive/alignment_20261119'
c=(root/'archive/source/a_concise/content.md').read_text(encoding='utf-8-sig')
m=Path('C:/Users/Valerie/Downloads/SRS_draft.md').read_text(encoding='utf-8-sig').replace('**','')
oldc=(work/'before/content.md').read_text(encoding='utf-8-sig')
oldm=re.sub(r'\\([\\`*_{}\[\]()#+\-.!>])',r'\1',(work/'before/SRS_draft.md').read_text(encoding='utf-8-sig')).replace('**','')
pat=r'(?m)^((?:FR-\d+|NFR-(?:SAF-)?\d+)(?:\.\d+)*)【(P[01])】([^\n]*)'
def reqs(s):
    found=re.findall(pat,s)
    assert not [k for k,n in Counter(x[0] for x in found).items() if n>1]
    return {k:(p,t) for k,p,t in found}
def main(k):return k.split('.')[0]
def params(s):
    a=s.split('# 附录 A 参数表')[1].split('# 附录 B')[0]
    return [re.sub(r'\s+','',l) for l in a.splitlines() if l.startswith('|')]
cr,mr,ocr,omr=map(reqs,[c,m,oldc,oldm])
expected={f'FR-{i:02}' for i in range(1,31)}|{f'NFR-{i:02}' for i in range(1,10)}|{'NFR-SAF-01','NFR-SAF-02'}
assert {main(k) for k in cr}=={main(k) for k in mr}==expected
assert params(c)==params(m)==params(oldc)==params(oldm), 'parameter drift'
for k,(p,t) in cr.items():
    assert k in mr, k
    assert p==mr[k][0], k
for old,new in [(ocr,cr),(omr,mr)]:
    for k,(p,t) in old.items():
        descendants=[v for nk,v in new.items() if nk==k or nk.startswith(k+'.')]
        assert descendants and all(v[0]==p for v in descendants),k
frozen=['FR-15.1','FR-15.2.1','FR-15.2.2','FR-15.3','FR-16.1','FR-16.3','FR-22.1','FR-22.2','FR-22.3','FR-22.4','FR-13','NFR-01','NFR-02.1','NFR-02.2','NFR-02.3','NFR-05.1','NFR-05.2','NFR-05.3','NFR-06','NFR-07.1.1','NFR-07.1.2']
for k in frozen:assert cr[k]==mr[k]==ocr[k]==omr[k],k
doc=Document(root/'Lab8_SRS_a_concise.docx')
actual=[]
from docx.oxml.ns import qn
for el in doc.element.body:
    if el.tag==qn('w:p'):
        t=''.join(el.itertext()) if False else ''.join(x.text or '' for x in el.iter(qn('w:t')))
        if t.strip():actual.append(t)
    elif el.tag==qn('w:tbl'):
        for row in el.findall(qn('w:tr')):
            for cell in row.findall(qn('w:tc')):
                actual.append(''.join(x.text or '' for x in cell.iter(qn('w:t'))))
expected_text=[]
for l in c.splitlines():
    l=l.strip()
    if not l:continue
    if l.startswith('|'):
        if re.fullmatch(r'[| :\-]+',l):continue
        expected_text.extend(x.strip() for x in l.strip('|').split('|'))
    else:expected_text.append(re.sub(r'^(?:@title |@subtitle |@meta |#{1,3} )','',l))
assert actual==expected_text, 'DOCX/source difference'
assert Path('C:/Users/Valerie/Downloads/SRS_draft.md').read_bytes()==(work/'SRS_draft.md').read_bytes(), 'snapshot mismatch'
assert (root/'archive/a_support/decisions_resolved.md').exists()
assert (work/'decisions.md').exists()
differences=[{'id':k,'concise':cr[k][1],'detailed':mr[k][1]} for k in cr if cr[k]!=mr[k]]
report={'main_requirements':len(expected),'concise_clauses':len(cr),'detailed_clauses':len(mr),'shared_clauses':len(set(cr)&set(mr)),'detail_only':sorted(set(mr)-set(cr)),'common_clause_differences':differences,'all_parameters_unchanged':True,'frozen_clauses':frozen,'docx_blocks_equal_source':len(actual),'snapshot_identical':True,'sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [root/'Lab8_SRS_a_concise.docx',Path('C:/Users/Valerie/Downloads/SRS_draft.md')]}}
(work/'structural_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
