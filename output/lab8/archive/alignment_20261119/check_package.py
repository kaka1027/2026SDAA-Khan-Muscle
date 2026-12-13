from pathlib import Path
import json, re, hashlib

root=Path('D:/unSAD')
work=root/'output/lab8/archive/alignment_20261119'
needed=['decisions.md','alignment_after.md','concise_issues.md','md_issues.md','alignment_review_round2.md','md_review_round2.md','visual_qa.md','structural_validation.json','SRS_draft.md']
for name in needed:
    p=work/name
    assert p.is_file(),name
    assert '\ufffd' not in p.read_text(encoding='utf-8-sig'),name
links=re.findall(r'\]\(([^)]+)\)',(root/'README.md').read_text(encoding='utf-8'))
for link in links:
    assert (root/link).exists(),link
for name,n,prefix in [('concise_issues.md',13,'C'),('md_issues.md',12,'M')]:
    tail=(work/name).read_text(encoding='utf-8').split('## 最终逐项关闭记录')[1]
    for i in range(1,n+1):assert f'| {prefix}{i:02} | 已修订并复查关闭 |' in tail
manifest=json.loads((work/'moved_files.json').read_text(encoding='utf-8-sig'))
for item in manifest:
    original=Path(item['OriginalPath'])
    target=work/'before'/('diagrams/'+original.name if original.suffix=='.puml' else original.name)
    assert hashlib.sha256(target.read_bytes()).hexdigest().upper()==item['Sha256']
    assert not original.exists()
assert len(list((work/'scope_correction/render').glob('page-*.png')))==11
for name in ['Lab8_SRS_a_concise.docx','SRS_draft.md','content.md','build.py']:
    assert (work/'before'/name).exists()
original=Path('C:/Users/Valerie/Downloads/SRS_draft.md')
assert original.read_bytes()==(work/'SRS_draft.md').read_bytes()
records=json.loads((work/'structural_validation.json').read_text(encoding='utf-8'))
for p,digest in records['sha256'].items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==digest
out={'all_report_files_exist':True,'readme_links_verified':len(links),'closed_concise_issues':13,'closed_md_issues':12,'archived_files_hash_preserved':len(manifest),'rendered_pages':11,'final_files_match_validated_hashes':True,'runtime_tests_executed':False}
(work/'package_validation.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps(out,indent=2))
