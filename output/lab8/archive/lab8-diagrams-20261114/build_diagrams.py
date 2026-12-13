from pathlib import Path
import subprocess
from PIL import Image, ImageOps, ImageDraw

ROOT = Path(__file__).resolve().parent
JAVA = Path(r'C:\Users\Valerie\.vscode\extensions\redhat.java-1.58.0-win32-x64\jre\25.0.4.1-win32-x86_64\bin\java.exe')
JAR = Path(r'C:\Users\Valerie\.vscode\extensions\jebbs.plantuml-2.18.1\plantuml.jar')

COMMON = '''
skinparam backgroundColor white
skinparam defaultFontName Segoe UI
skinparam defaultFontSize 14
skinparam shadowing false
skinparam roundcorner 12
skinparam dpi 150
skinparam padding 8
skinparam nodesep 30
skinparam ranksep 40
'''
CUSTOM = '''
skinparam defaultFontColor #574238
skinparam ArrowColor #887568
skinparam ArrowFontColor #574238
skinparam titleFontColor #574238
skinparam captionFontColor #574238
skinparam actor {
  BackgroundColor white
  BorderColor #887568
  FontColor #574238
}
skinparam rectangle {
  BackgroundColor #FFFBEB
  BorderColor #BCA477
  FontColor #574238
}
skinparam package {
  BackgroundColor #FFFBEB
  BorderColor #BCA477
  FontColor #574238
}
skinparam usecase {
  BackgroundColor #EEF7F2
  BorderColor #7A9B87
  FontColor #574238
}
skinparam state {
  BackgroundColor #EEF7F2
  BorderColor #7A9B87
  FontColor #574238
  AttributeFontColor #574238
  BackgroundColor<<boundary>> #FFFBEB
  BorderColor<<boundary>> #BCA477
  BackgroundColor<<exception>> #FFF1F3
  BorderColor<<exception>> #C7959C
  BackgroundColor<<record>> #F4F1FA
  BorderColor<<record>> #A59AB9
}
skinparam rectangle {
  BackgroundColor<<service>> #F4F1FA
  BorderColor<<service>> #A59AB9
}
skinparam note {
  BackgroundColor #FFF7E6
  BorderColor #BCA477
  FontColor #574238
}
hide stereotype
'''
MINTY_READABILITY = '''
skinparam defaultFontColor #344B45
skinparam ArrowFontColor #344B45
skinparam actorFontColor #344B45
skinparam packageFontColor #344B45
skinparam rectangleFontColor #344B45
skinparam captionFontColor #344B45
hide stereotype
'''

BODIES = {
'01_system_context': r'''
title System Context
left to right direction
actor "User" as U
actor "Leader" as L
actor "Administrator" as A
rectangle "Outdoor Activity and\nEquipment Sharing Platform" as S
rectangle "SMS / Email Provider" as M <<service>>
rectangle "Map Service\n(optional)" as MAP <<service>>
U --> S : Activity participation; equipment reservations\nPersonal records, messages and appeals
L --> S : Own activities; assigned equipment\nAttendance and physical handover records
A --> S : Reviews; role administration\nException decisions, audits and statistics
S --> M : Verification / recovery requests;\nexternal notification delivery
M --> S : Verification / delivery outcomes
S --> MAP : Necessary location data
MAP --> S : Location display data
note bottom of S
  Browser-based platform; physical handovers occur offline.
  Leaders also have user capabilities.
  In-app messages remain available if external delivery fails.
  A text address is shown if the optional map is unavailable.
end note
caption Scope: SRS Sections 2 and 4. No payments, logistics or GPS tracking.
''',
'02_role_use_cases': r'''
title Role Use Cases — Capability Overview
top to bottom direction
skinparam nodesep 20
skinparam ranksep 25
actor "User" as U
actor "Leader" as L
actor "Administrator" as A
L --|> U
rectangle "Outdoor Activity and Equipment Sharing Platform" {
  package "Participation and personal services" {
    usecase "Manage account and identity\nFR-01–02" as U1
    usecase "Browse, register and cancel participation;\nrequest cancellation exceptions\nFR-05, FR-22" as U2
    usecase "Find, reserve and cancel equipment;\nlink reservations to an activity\nFR-08–09, FR-11, FR-21" as U3
    usecase "View personal records and messages;\nreport damage and submit appeals\nFR-12, FR-16–17, FR-23–24, FR-28 (P1)" as U4
  }
  package "Leader responsibilities" {
    usecase "Manage own activities\nFR-03–04" as L1
    usecase "Manage participant lists;\nrecord attendance and completion\nFR-06, FR-12" as L2
    usecase "Manage assigned equipment;\nconfirm pickup and return inspection\nFR-07, FR-09–10" as L3
    usecase "Confirm responsibility transfers;\nview role work queue\nFR-02, FR-26 / FR-29 (P1)" as L4
  }
  package "Administration" {
    usecase "Manage accounts and roles;\napprove responsibility transfers\nFR-01–02, FR-26 (P1)" as A1
    usecase "Review activities and equipment;\ncancel or abort activities\nFR-04, FR-07" as A2
    usecase "Decide cancellation exceptions,\nviolations and appeals\nFR-14–16, FR-22, FR-25 (P1)" as A3
    usecase "Resolve equipment exceptions;\nreplace or cancel pending reservations\nFR-07.4, FR-09, FR-30 (P1)" as A4
    usecase "Inspect audits and failed tasks;\nview statistics and role work queue\nFR-17–20, FR-29 (P1)" as A5
  }
}
U1 -[hidden]right-> L1
L1 -[hidden]right-> A1
U1 -[hidden]down-> U2
U2 -[hidden]down-> U3
U3 -[hidden]down-> U4
L1 -[hidden]down-> L2
L2 -[hidden]down-> L3
L3 -[hidden]down-> L4
A1 -[hidden]down-> A2
A2 -[hidden]down-> A3
A3 -[hidden]down-> A4
A4 -[hidden]down-> A5
U -- U1
U -- U2
U -- U3
U -- U4
L -- L1
L -- L2
L -- L3
L -- L4
A -- A1
A -- A2
A -- A3
A -- A4
A -- A5
caption High-level capability groups; FR references include subclauses.\nLeader inherits User. Administrator has no implicit physical-handover permission.
''',
'03_activity_states': r'''
title Activity Lifecycle
hide empty description
state "Before activity start" as PRE <<boundary>> {
  state "Draft" as D
  state "Pending Review" as R
  state "Published" as P
  [*] --> D
  D --> R : Owner submits
  R --> D : Administrator rejects\n/ record reason
  R --> P : Administrator approves\n[before start]
  P --> D : Withdraw for key changes\n[no registrations]
}
state "In Progress" as IP
state "Ended" as E <<record>>
state "Cancelled" as C <<exception>>
[*] --> PRE
P --> IP : Server reaches start time
IP --> E : Server reaches end time
IP --> E : Owner / administrator aborts\n/ record flag and reason
PRE --> C : Owner / administrator cancels\n[before start] / record reason
note right of C
  Key changes with registrations:
  cancel this activity and copy to a NEW draft.
  The new draft requires review and re-registration.
end note
note bottom of E
  Aborting uses Ended with an abort flag.
  Preserve participation facts; do not count
  remaining registrations as absence.
end note
caption FR-04, FR-13 and Appendix B. Cancellation / abortion cancels linked uncollected\nreservations; borrowed equipment must still be returned. Terminal records are retained.
''',
'04_equipment_reservation_states': r'''
title Equipment Reservation Lifecycle — Per Item
hide empty description
state "Pending Pickup" as PP
state "Borrowed" as B
state "Overdue" as O <<exception>>
state "Completed" as DONE <<record>>
state "Cancelled" as C <<exception>>
[*] --> PP : Reservation succeeds\n/ occupy requested interval
PP --> B : Responsible leader confirms pickup\n[pickup <= now < cutoff; saved service window;\nitem available and previous return accepted]
PP --> C : User cancels before pickup;\nadmin resolves an exception;\ncancellation linkage; or cutoff reached
B --> DONE : Responsible leader accepts return\n/ record condition and release
B --> O : now > due time\n[not yet returned]
O --> DONE : Responsible leader accepts return\n/ record condition and release
note right of PP
  cutoff = min(pickup + 2 hours, due time)
  Reaching cutoff cancels without an automatic violation.
  A lock or exception is a flag, not a lifecycle state;
  it blocks handover without silently cancelling the order.
  Admin replacement requires user consent and revalidation;
  a successful replacement remains Pending Pickup.
end note
note bottom of O
  Overdue items block new reservations and handovers.
  Existing later reservations remain, with a risk warning.
end note
caption FR-07–10, FR-13–14 and Appendix B. Occupancy uses [pickup, due).\nActivity cancellation never cancels a borrowed item's return obligation.\nReturn inspection can be recorded outside service hours; terminal records are retained.
'''
}

def main():
    for theme in ('minty', 'custom'):
        out = ROOT / theme
        out.mkdir(parents=True, exist_ok=True)
        for name, body in BODIES.items():
            style = '!theme minty\n' if theme == 'minty' else '!theme plain\n'
            text = '@startuml\n' + style + COMMON + (CUSTOM if theme == 'custom' else MINTY_READABILITY) + body + '\n@enduml\n'
            (out / (name + '.puml')).write_text(text, encoding='utf-8')
        for fmt in ('svg', 'png'):
            result = subprocess.run([str(JAVA), '-jar', str(JAR), '-charset', 'UTF-8', '-failfast2', '-t'+fmt, str(out/'*.puml')], capture_output=True, text=True)
            print(theme, fmt, result.returncode, result.stdout, result.stderr)
            result.check_returncode()
    tiles = []
    for name in BODIES:
        row = Image.new('RGB', (1800, 900), '#F4F1EB')
        draw = ImageDraw.Draw(row)
        for col, theme in enumerate(('minty', 'custom')):
            im = Image.open(ROOT/theme/(name+'.png')).convert('RGB')
            im.thumbnail((870, 845), Image.Resampling.LANCZOS)
            row.paste(im, (col*900+(900-im.width)//2, 45+(845-im.height)//2))
            draw.text((col*900+25, 15), theme.upper()+' / '+name, fill='#574238')
        tiles.append(row)
    sheet = Image.new('RGB', (1800, 3600), 'white')
    for i, row in enumerate(tiles):
        sheet.paste(row, (0, i*900))
    sheet.save(ROOT/'comparison.png')

if __name__ == '__main__':
    main()
