from pathlib import Path
import json, hashlib, re, os

ROOT=Path(r'D:\unSAD')
SRS=ROOT/'output/srs'
HERE=SRS/'internal/organization'
PYTHON=Path(r'C:\Users\Valerie\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe')

def target(p):
    rel=p.relative_to(ROOT)
    parts=rel.parts
    if len(parts)==1:
        if p.suffix.lower()=='.docx': return ROOT/'materials/srs_originals'/p.name
        if p.suffix.lower() in ('.jpg','.jpeg','.png'): return ROOT/'materials/reference_images'/p.name
        if p.name=='存在问题.md': return ROOT/'materials/notes'/p.name
    if parts[0]=='_temp_srs_work': return SRS/'internal/early_work'/Path(*parts[1:])
    if len(parts)>2 and parts[:2]==('output','srs'):
        sub=parts[2:]
        first=sub[0]
        for v in 'abs':
            if first==f'Lab8_SRS_{v}_baseline.docx': return SRS/f'final/{v}'/first
            if first==f'baseline_{v}':
                if len(sub)==2 and sub[1]=='decisions_resolved.md': return SRS/f'final/{v}'/sub[1]
                if len(sub)==2 and sub[1] in ('content.md','build.ps1'): return SRS/f'source/{v}'/sub[1]
                return SRS/f'internal/baseline_{v}'/Path(*sub[1:])
            if first==f'revision_{v}': return SRS/f'archive/02_revised/{v}'/Path(*sub[1:])
            if first==f'work_{v}': return SRS/f'archive/01_optimized/{v}'/Path(*sub[1:])
            if first in (f'Lab8_SRS_{v}_optimized.docx',f'Lab8_SRS_{v}_optimized.review.md'):
                return SRS/'archive/01_optimized'/first
            if first==f'Lab8_SRS_{v}_revised.docx': return SRS/'archive/02_revised'/first
        if first=='qa': return SRS/'internal/qa'/Path(*sub[1:])
        if first=='基线决策说明.md': return SRS/'final'/first
        if first in ('优化说明.md','revision_context.md','revision_guidance.md'): return SRS/'archive'/first
        if first in ('finalize_s_assignment.txt','render_paths.txt'): return SRS/'internal/assignments'/first
    return p

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def plan():
    entries=[]
    for p in ROOT.rglob('*'):
        if p.is_file() and p!=Path(__file__):
            dest=target(p)
            if dest!=p:
                assert ROOT in dest.resolve().parents
                assert not dest.exists(),f'Collision: {dest}'
                entries.append({'old':str(p),'new':str(dest),'sha256':sha(p)})
    assert len({x['new'].lower() for x in entries})==len(entries)
    (HERE/'move_manifest.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Planned {len(entries)} file moves; no collisions.')

def finish():
    entries=json.loads((HERE/'move_manifest.json').read_text(encoding='utf-8'))
    mapping={x['old']:x['new'] for x in entries}
    aliases=dict(mapping)
    for v in 'abs':
        aliases[str(SRS/f'baseline_{v}')]=str(SRS/f'source/{v}')
        aliases[str(SRS/f'revision_{v}')]=str(SRS/f'archive/02_revised/{v}')
        aliases[str(SRS/f'work_{v}')]=str(SRS/f'archive/01_optimized/{v}')
        for folder in ('render','render_final','render_verified','render_delivery','render_1','package'):
            aliases[str(SRS/f'baseline_{v}'/folder)]=str(SRS/f'internal/baseline_{v}'/folder)
    aliases[str(SRS/'qa')]=str(SRS/'internal/qa')
    aliases[str(ROOT/'_temp_srs_work')]=str(SRS/'internal/early_work')
    pairs=[]
    for old,new in aliases.items():
        pairs.extend(((old,new),(old.replace('\\','/'),new.replace('\\','/')),
                      (old.replace('\\','\\\\'),new.replace('\\','\\\\'))))
    pairs=sorted(set(pairs),key=lambda x:len(x[0]),reverse=True)
    changed=[]
    for e in entries:
        p=Path(e['new']);old=Path(e['old'])
        assert p.is_file() and sha(p)==e['sha256'],f'Move integrity failed: {p}'
        if p.suffix.lower() not in ('.md','.ps1','.py','.json','.txt'): continue
        raw=p.read_bytes()
        try: text=raw.decode('utf-8-sig')
        except UnicodeDecodeError: continue
        before=text
        if p.suffix.lower()=='.md':
            def link(m):
                label,href=m.group(1),m.group(2)
                h=href.strip('<>')
                if re.match(r'^[a-z]+://|^#',h,re.I):return m.group(0)
                body,sep,anchor=h.partition('#')
                if not body:return m.group(0)
                if body.startswith('/D:'): body=body[1:]
                orig=Path(body) if Path(body).is_absolute() else old.parent/body
                resolved=str(orig.resolve())
                if resolved not in mapping:return m.group(0)
                dest=mapping[resolved]
                relative=os.path.relpath(dest,p.parent).replace('\\','/')
                return f'[{label}]({relative}{sep}{anchor})'
            text=re.sub(r'\[([^\]]*)\]\(([^)]+)\)',link,text)
        for a,b in pairs:text=text.replace(a,b)
        if text!=before:
            p.write_bytes((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') or p.suffix=='.ps1' else b'')+text.encode('utf-8'))
            changed.append(str(p))
    immutable=[e for e in entries if Path(e['new']).suffix.lower() not in ('.md','.ps1','.py','.json','.txt')]
    assert all(sha(Path(e['new']))==e['sha256'] for e in immutable)
    report={'moved_files':len(entries),'updated_text_files':len(changed),'binary_files_unchanged':len(immutable),'changed_text_paths':changed}
    (HERE/'organization_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='changed_text_paths'},ensure_ascii=False))

if __name__=='__main__':
    import sys
    {'plan':plan,'finish':finish}[sys.argv[1]]()
