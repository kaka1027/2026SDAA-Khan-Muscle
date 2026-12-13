from pathlib import Path
import subprocess

root = Path(r'D:\unSAD\output\lab8\diagrams')
bodies = [r'''
title 系统上下文图
left to right direction
actor "普通用户" as U
actor "领队" as L
actor "管理员" as A
rectangle "户外活动与\n装备共享平台" as S
rectangle "短信／邮件\n服务商" as M <<service>>
rectangle "地图服务\n（可选）" as MAP <<service>>
U <--> S : 活动参与与装备预约\n个人记录、消息与申诉
L <--> S : 本人活动管理\n管辖装备与借还交接
A <--> S : 审核与裁定\n角色、审计与统计
S --> M : 身份验证与消息发送请求
M --> S : 验证与发送结果
S --> MAP : 必要的地点数据
MAP --> S : 地图展示数据
note bottom of S
  浏览器访问，实物在线下交接。
  领队同时具备普通用户能力。
  外部发送失败时保留站内消息。
  地图不可用时显示文字地址。
end note
''', r'''
title 角色用例图
left to right direction
skinparam nodesep 16
skinparam ranksep 32
actor "普通用户" as U
actor "领队" as L
actor "管理员" as A
rectangle "户外活动与\n装备共享平台" {
  usecase "管理账号；\n查看个人记录与消息" as U1
  usecase "报名或取消活动；\n提交例外取消申请" as U2
  usecase "预约或取消装备；\n报损与提交申诉" as U3
  usecase "管理本人活动；\n记录签到与完成情况" as L1
  usecase "管理管辖装备；\n确认借出与归还验收" as L2
  usecase "确认责任移交；\n查看角色待办" as L3
  usecase "管理角色与责任移交；\n审核活动与装备" as A1
  usecase "裁定例外申请与申诉；\n核定违规、取消或中止活动" as A2
  usecase "处理装备异常；\n查看审计、统计与待办" as A3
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
caption 领队同时具备全部普通用户能力。\n实物借还交接必须由装备管辖领队确认。
''', r'''
title 活动状态图
hide empty description
state "活动开始前" as PRE <<boundary>> {
  state "草稿" as D
  state "待审核" as R
  state "已发布" as P
  [*] --> D
  D --> R : 所属领队提交
  R --> D : 管理员驳回\n／记录原因
  R --> P : 管理员批准\n[活动开始前]
  P --> D : 撤回以修改关键字段\n[无报名]
}
state "进行中" as IP
state "已结束" as E <<record>>
state "已取消" as C <<exception>>
[*] --> PRE
P --> IP : 到达开始时间
IP --> E : 到达结束时间
IP --> E : 所属领队／管理员中止\n／记录中止标记与原因
PRE --> C : 所属领队／管理员取消\n／记录原因
note right of C
  有报名时修改关键字段：
  取消原活动，再复制为新草稿。
  新活动需重新审核、重新报名。
end note
note right of E
  中止活动仍归入“已结束”。
  保留参与事实；其余报名
  以活动中止终结，不计缺席。
end note
caption 取消／中止活动时，联动取消尚未借出的关联预约。\n已借出的装备仍须归还，终结记录予以保留。
''', r'''
title 装备预约状态图
hide empty description
state "待取用" as PP
state "已借出" as B
state "逾期" as O <<exception>>
state "已完成" as DONE <<record>>
state "已取消" as C <<exception>>
[*] --> PP : 预约成功
PP --> B : 管辖领队确认借出\n[处于取用时段与已保存的服务窗口内；\n实物可交付，前单已归还验收]
PP --> C : 借出前：用户取消／管理员异常裁定\n／取消联动／到达取用截止时间
B --> DONE : 管辖领队归还验收\n／记录完好情况并释放占用
B --> O : 当前时间 > 应还时间\n[尚未归还]
O --> DONE : 管辖领队归还验收\n／记录完好情况并释放占用
note right of PP
  预约取用时间 ≤ 当前时间 < 取用截止时间
  截止时间＝min（预约取用时间＋2小时，应还时间）
  到期未取自动取消，不自动记违规。
  锁定／异常属于附加标记，不是主状态。
end note
note left of O
  阻止该实例的新预约与交付。
  保留已有后单，并提示风险。
end note
caption 按单件预约明细绘制，实物交接仅由管辖领队确认。\n活动取消不免除已借出装备的归还义务。
''']
files = sorted(root.glob('*.puml'))
assert len(files) == 4
for source, body in zip(files, bodies):
    style = source.read_text(encoding='utf-8').split('\ntitle ')[0]
    style = style.replace('defaultFontName Segoe UI', 'defaultFontName Microsoft YaHei')
    target = source.with_name(source.stem + '_zh.puml')
    target.write_text(style + '\n' + body + '\n@enduml\n', encoding='utf-8')
java = r'C:\Users\Valerie\.vscode\extensions\redhat.java-1.58.0-win32-x64\jre\25.0.4.1-win32-x86_64\bin\java.exe'
jar = r'C:\Users\Valerie\.vscode\extensions\jebbs.plantuml-2.18.1\plantuml.jar'
result = subprocess.run([java, '-jar', jar, '-charset', 'UTF-8', '-checkonly', str(root/'*_zh.puml')], capture_output=True, text=True)
print('Syntax check:', result.returncode, result.stderr)
result.check_returncode()
print('\n'.join(str(p) for p in root.glob('*_zh.puml')))
