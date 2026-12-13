"""Rebuild the custom set with larger text and a compact capability overview."""
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw
from build_diagrams import ROOT, JAVA, JAR, COMMON, CUSTOM

STYLE = '''
skinparam defaultFontSize 20
skinparam titleFontSize 26
skinparam actorFontSize 21
skinparam packageFontSize 20
skinparam rectangleFontSize 20
skinparam usecaseFontSize 20
skinparam stateFontSize 20
skinparam ArrowFontSize 18
skinparam noteFontSize 18
skinparam captionFontSize 17
skinparam nodesep 22
skinparam ranksep 30
skinparam dpi 150
'''

BODIES = {
'01_system_context': r'''
title System Context
left to right direction
actor "User" as U
actor "Leader" as L
actor "Administrator" as A
rectangle "Outdoor Activity &\nEquipment Sharing Platform" as S
rectangle "SMS / Email\nProvider" as M <<service>>
rectangle "Map Service\n(optional)" as MAP <<service>>
U <--> S : Participation & reservations\nRecords, messages & appeals
L <--> S : Own activities\nEquipment & handovers
A <--> S : Reviews & decisions\nRoles, audits & statistics
S --> M : Verification & delivery requests
M --> S : Verification & delivery results
S --> MAP : Necessary location data
MAP --> S : Map display data
note bottom of S
  Browser-based service; offline handovers.
  Leaders also have user capabilities.
  Delivery failure: keep in-app messages.
  Map unavailable: show the text address.
end note
''',
'02_role_use_cases': r'''
title Role Use Cases
top to bottom direction
skinparam nodesep 18
skinparam ranksep 28
actor "User" as U
actor "Leader" as L
actor "Administrator" as A
rectangle "Outdoor Activity & Equipment Sharing Platform" {
  package "Participation & personal services" as GP {
    usecase "Manage account;\nview records & messages" as U1
    usecase "Join / cancel activities;\nrequest exceptions" as U2
    usecase "Reserve / cancel equipment;\nreport damage & appeal" as U3
    U1 -[hidden]down-> U2
    U2 -[hidden]down-> U3
  }
  package "Leader responsibilities" as GL {
    usecase "Manage own activities;\nrecord participation" as L1
    usecase "Manage assigned equipment;\nconfirm pickup & return" as L2
    usecase "Confirm transfers;\nview work queue" as L3
    L1 -[hidden]down-> L2
    L2 -[hidden]down-> L3
  }
  package "Administration" as GA {
    usecase "Manage roles & transfers;\nreview activities / equipment" as A1
    usecase "Decide exceptions & appeals;\nhandle violations / cancellations" as A2
    usecase "Resolve equipment issues;\naudit, statistics & work queue" as A3
    A1 -[hidden]down-> A2
    A2 -[hidden]down-> A3
  }
}
U1 -[hidden]right-> L1
L1 -[hidden]right-> A1
U -[hidden]right-> L
L -[hidden]right-> A
U -down-> U1
U -[norank]-> U2
U -[norank]-> U3
L -down-> L1
L -[norank]-> L2
L -[norank]-> L3
A -down-> A1
A -[norank]-> A2
A -[norank]-> A3
caption Capability overview. Leader inherits User.\nPhysical handovers require the responsible leader.
''',
'03_activity_states': r'''
title Activity Lifecycle
hide empty description
state "Before start" as PRE <<boundary>> {
  state "Draft" as D
  state "Pending Review" as R
  state "Published" as P
  [*] --> D
  D --> R : Owner submits
  R --> D : Admin rejects\n/ save reason
  R --> P : Admin approves\n[before start]
  P --> D : Key changes\n[no registrations]
}
state "In Progress" as IP
state "Ended" as E <<record>>
state "Cancelled" as C <<exception>>
[*] --> PRE
P --> IP : Start time reached
IP --> E : End time reached
IP --> E : Owner / admin aborts\n/ save flag & reason
PRE --> C : Owner / admin cancels\n/ save reason
note right of C
  Key changes with registrations:
  cancel, then copy to a NEW draft.
  Review and re-registration required.
end note
note right of E
  Aborted activities use Ended.
  Preserve participation facts;
  no absence for remaining users.
end note
caption Cancellation / abortion cancels linked uncollected reservations.\nBorrowed equipment must still be returned. Records are retained.
''',
'04_equipment_reservation_states': r'''
title Equipment Reservation Lifecycle
hide empty description
state "Pending Pickup" as PP
state "Borrowed" as B
state "Overdue" as O <<exception>>
state "Completed" as DONE <<record>>
state "Cancelled" as C <<exception>>
[*] --> PP : Reservation succeeds
PP --> B : Leader confirms pickup\n[within pickup / service window;\nitem available; previous return accepted]
PP --> C : Before pickup:\nuser cancels / admin decision /\ncancellation linkage / cutoff reached
B --> DONE : Leader accepts return\n/ record condition & release
B --> O : now > due time\n[not returned]
O --> DONE : Leader accepts return\n/ record condition & release
note right of PP
  pickup <= now < cutoff
  cutoff = min(pickup + 2h, due time)
  Cutoff cancellation adds no violation.
  Lock / exception: flag, not a state.
end note
note left of O
  Block new reservations & handovers.
  Keep later orders; warn of risk.
end note
caption Per item. Only the responsible leader confirms physical handovers.\nActivity cancellation does not remove a borrowed item's return obligation.
'''
}

def main():
    out = ROOT / 'custom'
    for name, body in BODIES.items():
        (out / (name+'.puml')).write_text('@startuml\n!theme plain\n'+COMMON+CUSTOM+STYLE+body+'\n@enduml\n', encoding='utf-8')
    for fmt in ('svg','png'):
        result = subprocess.run([str(JAVA), '-jar', str(JAR), '-charset', 'UTF-8', '-failfast2', '-t'+fmt, str(out/'*.puml')], capture_output=True, text=True)
        print(fmt, result.returncode, result.stderr)
        result.check_returncode()
    rows=[]
    for name in BODIES:
        row=Image.new('RGB',(1800,900),'#F4F1EB')
        draw=ImageDraw.Draw(row)
        for col,theme in enumerate(('minty','custom')):
            im=Image.open(ROOT/theme/(name+'.png')).convert('RGB')
            im.thumbnail((870,840),Image.Resampling.LANCZOS)
            row.paste(im,(col*900+(900-im.width)//2,45+(840-im.height)//2))
            draw.text((col*900+25,15),theme.upper()+' / '+name,fill='#574238')
        rows.append(row)
    sheet=Image.new('RGB',(1800,3600),'white')
    for i,row in enumerate(rows): sheet.paste(row,(0,i*900))
    sheet.save(ROOT/'comparison.png')

if __name__ == '__main__': main()
