from pathlib import Path
import subprocess
import shutil
import sys
root=Path(r'D:\unSAD\output\lab8\diagrams')
out=root/'custom'
archive=Path(__file__).resolve().parent
file=out/'02_role_use_cases.puml'
style=file.read_text(encoding='utf-8').split('title Role Use Cases')[0]
body=r'''
title Role Use Cases
left to right direction
skinparam nodesep 16
skinparam ranksep 32

actor "User" as U
actor "Leader" as L
actor "Administrator" as A

rectangle "Outdoor Activity &\nEquipment Sharing Platform" {
  usecase "Manage account;\nview records & messages" as U1
  usecase "Join / cancel activities;\nrequest cancellation exceptions" as U2
  usecase "Reserve / cancel equipment;\nreport damage & submit appeals" as U3

  usecase "Manage own activities;\nrecord attendance & completion" as L1
  usecase "Manage assigned equipment;\nconfirm pickup & return" as L2
  usecase "Confirm responsibility transfers;\nview role work queue" as L3

  usecase "Manage roles & transfers;\nreview activities & equipment" as A1
  usecase "Decide exceptions & appeals;\nhandle violations; cancel / abort activities" as A2
  usecase "Resolve equipment exceptions;\ninspect audits, statistics & work queue" as A3
}

U -- U1
U -- U2
U -- U3
L -- L1
L -- L2
L -- L3
A -- A1
A -- A2
A -- A3

caption Leader also has all User capabilities.\nPhysical handovers require the responsible leader.
@enduml
'''
file.write_text(style+body,encoding='utf-8')
java=r'C:\Users\Valerie\.vscode\extensions\redhat.java-1.58.0-win32-x64\jre\25.0.4.1-win32-x86_64\bin\java.exe'
jar=r'C:\Users\Valerie\.vscode\extensions\jebbs.plantuml-2.18.1\plantuml.jar'
result=subprocess.run([java,'-jar',jar,'-charset','UTF-8','-failfast2','-tpng','-o',str(archive/'verification'),str(out/'*.puml')],capture_output=True,text=True)
print(result.returncode,result.stderr)
result.check_returncode()
