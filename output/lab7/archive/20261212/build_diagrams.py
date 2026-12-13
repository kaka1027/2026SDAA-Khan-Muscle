from pathlib import Path
import os
import subprocess
from diagrams import DIAGRAMS

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'figures'
OUT.mkdir(exist_ok=True)
extensions = Path(os.environ['USERPROFILE']) / '.vscode/extensions'
JAVA = next(extensions.glob('redhat.java-*/jre/*/bin/java.exe'))
JAR = next(extensions.glob('jebbs.plantuml-*/plantuml.jar'))
STYLE = '''@startuml
!pragma layout smetana
skinparam backgroundColor white
skinparam defaultFontName Microsoft YaHei
skinparam defaultFontSize 15
skinparam shadowing false
skinparam dpi 180
skinparam ArrowColor #55646E
skinparam ArrowThickness 1.1
skinparam nodesep 24
skinparam ranksep 25
skinparam classBackgroundColor #F2F6F8
skinparam classBorderColor #647D8A
skinparam packageBackgroundColor #F8FAFC
skinparam componentBackgroundColor #F2F6F8
skinparam componentBorderColor #647D8A
skinparam usecaseBackgroundColor #F0F6F2
skinparam usecaseBorderColor #6A8A78
skinparam activityBackgroundColor #F0F6F2
skinparam activityBorderColor #6A8A78
skinparam sequenceParticipantBackgroundColor #F2F6F8
skinparam sequenceParticipantBorderColor #647D8A
skinparam noteBackgroundColor #FFF9EC
skinparam noteBorderColor #B5A476
'''

for name, body in DIAGRAMS.items():
    source = STYLE + body.strip() + '\n@enduml\n'
    (OUT / f'{name}.puml').write_text(source, encoding='utf-8')
    for extension in ('svg', 'png'):
        proc = subprocess.run(
            [str(JAVA), '-jar', str(JAR), '-charset', 'UTF-8', f'-t{extension}', '-pipe'],
            input=source.encode('utf-8'), capture_output=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f'{name}: {proc.stderr.decode("utf-8", errors="replace")}')
        (OUT / f'{name}.{extension}').write_bytes(proc.stdout)
    print(name)
