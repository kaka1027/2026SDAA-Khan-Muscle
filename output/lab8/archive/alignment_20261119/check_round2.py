from pathlib import Path
import re, zipfile, xml.etree.ElementTree as ET
base=Path('D:/unSAD/output/lab8')
out=base/'archive/alignment_20261119'
c=(base/'archive/source/a_concise/content.md').read_text(encoding='utf-8')
m=Path('C:/Users/Valerie/Downloads/SRS_draft.md').read_text(encoding='utf-8')
def reqs(t):
    return dict(re.findall(r'^((?:NFR-SAF|NFR|FR)-\d+(?:\.\d+)*)【(.*?)$',t.replace('**',''),re.M))
cr,mr=reqs(c),reqs(m)
print('count',len(cr),len(mr))
print('only concise',sorted(cr.keys()-mr.keys()))
print('only MD',sorted(mr.keys()-cr.keys()))
for k in cr.keys() & mr.keys():
    if cr[k]!=mr[k]:print('DIFF',k,'\nC',cr[k],'\nM',mr[k])
def mains(d):return {re.match(r'(?:NFR-SAF|NFR|FR)-\d+',k)[0] for k in d}
print('main counts',len(mains(cr)),len(mains(mr)))
def appa(t):return [re.sub(r'\s|\*','',x) for x in t.split('# 附录 A 参数表')[1].split('# 附录 B')[0].splitlines() if x.startswith('|')]
print('appendix A identical',appa(c)==appa(m))
with zipfile.ZipFile(base/'Lab8_SRS_a_concise.docx') as z:
    x=ET.fromstring(z.read('word/document.xml'))
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
paras=[''.join(t.text or '' for t in p.findall('.//w:t',ns)) for p in x.findall('.//w:p',ns)]
dr=reqs('\n'.join(paras))
print('DOCX req count',len(dr),'exact requirement equality',dr==cr)
print('DOCX subtitle',[p for p in paras if '软件需求规格说明书' in p])
print('DOCX missing non-table lines',[line for line in c.splitlines() if line and not line.startswith(('@','#','|')) and line not in paras])
