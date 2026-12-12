"""Export standalone, readable 4+1 overview SVGs without external tooling."""
from html import escape
from pathlib import Path

VIEWS={
    'logical':('逻辑视图 / Logical',['User → Activity → Registration','Equipment → Reservation ← Registration','Violation → Appeal / Restriction','Platform → Database / Audit / Outbox']),
    'process':('进程视图 / Process',['Browser → HTTP Controller → Model','Read: SQLite read transaction → JSON','Write: BEGIN IMMEDIATE → rules → commit','Scheduler (15s) → status / outbox → audit']),
    'development':('开发视图 / Development',['src/views: HTML / CSS / JavaScript','src/controllers/http.py: protocol only','src/models: domain / coach / persistence','tests + scripts + docs: acceptance evidence']),
    'physical':('物理视图 / Physical',['Desktop / mobile browser','Loopback HTTP → Python server','Model + scheduler → SQLite WAL','SQLite Backup API → controlled backup']),
    'scenario':('场景视图 / Scenarios',['Leader draft → Admin approval → User registration','Equipment selection → time interval → atomic booking','Custodian pickup → activity check-in → return','Cancellation / overdue / damage → evidence → appeal'])
}

root=Path('docs/diagrams');root.mkdir(parents=True,exist_ok=True)
for name,(title,steps) in VIEWS.items():
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="620" viewBox="0 0 1000 620" role="img">',f'<title>{escape(title)}</title>', '<rect width="1000" height="620" fill="#f5f7f0"/>','<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0 0L10 5L0 10" fill="#657b38"/></marker></defs>',f'<text x="70" y="65" font-size="28" font-family="Microsoft YaHei,sans-serif" fill="#26331e">K’s Muscle · {escape(title)}</text>']
    for i,step in enumerate(steps):
        y=105+i*110
        parts.append(f'<rect x="70" y="{y}" width="860" height="76" rx="18" fill="#e4edce" stroke="#a1b573"/><text x="100" y="{y+46}" font-family="Microsoft YaHei,sans-serif" font-size="22" fill="#26331e">{escape(step)}</text>')
        if i<3:parts.append(f'<path d="M500 {y+79}V{y+103}" stroke="#657b38" stroke-width="3" marker-end="url(#arrow)"/>')
    parts.append('<text x="70" y="590" font-family="sans-serif" font-size="15">2026-12-12 · Overview export; detailed UML and transaction flows: docs/architecture.md</text></svg>')
    (root/(name+'.svg')).write_text('\n'.join(parts),encoding='utf-8')
