DIAGRAMS = {
    'fig01-use-cases': '''
actor "参与者" as U
actor "领队" as L
actor "管理员" as A
rectangle "户外健身活动与共享装备协同调度平台" {
  usecase "UC-B01\\n提交与审核发布" as UC1
  usecase "UC-B02\\n活动报名" as UC2
  usecase "UC-B03\\n报名取消与例外审批" as UC3
  usecase "UC-B04\\n装备预约" as UC4
  usecase "UC-B05\\n借出与归还验收" as UC5
  usecase "UC-B06\\n活动取消或中止" as UC6
  usecase "UC-B07\\n违规与限制评估" as UC7
  usecase "UC-B08\\n违规申诉与裁定" as UC8
  UC1 -[hidden]right- UC6
  UC6 -[hidden]right- UC7
  UC7 -[hidden]right- UC8
  UC8 -[hidden]right- UC3
  UC5 -[hidden]right- UC2
  UC2 -[hidden]right- UC4
  UC1 -[hidden]down- UC5
  UC7 -[hidden]down- UC2
  UC3 -[hidden]down- UC4
}
U -- UC2
U -- UC3
U -- UC4
U -- UC5
U -- UC8
L -- UC1
L -- UC5
L -- UC6
UC1 -- A
UC3 -- A
UC6 -- A
UC7 -- A
UC8 -- A
''',
    'fig02-activity-classes': '''
hide empty methods
skinparam classAttributeIconSize 0
class "用户" as User {
  账号标识
  当前角色
  账号状态
}
class "活动" as Activity {
  状态与中止标记
  人数上限
  起止与有效报名截止时刻
}
class "活动审核记录" as Review {
  审核人
  决定与理由
}
class "名额调整申请" as Capacity {
  申请上限
  处理状态
}
class "报名" as Registration {
  报名时刻
  状态与终结原因
}
class "签到与更正记录" as Attendance {
  参与事实类型和发生时刻
  原记录引用、理由与操作信息
}
class "例外取消申请" as ExceptionRequest {
  提交时刻
  状态、原因与裁决
}
User "1" -- "0..*" Activity : 当前负责人
User "1" -- "0..*" Registration : 参与
Activity "1" -- "0..*" Registration
Activity "1" -- "0..*" Review
Activity "1" -- "0..*" Capacity
Registration "1" -- "0..*" Attendance : 历史事实
Registration "1" -- "0..*" ExceptionRequest
''',
    'fig03-equipment-classes': '''
hide empty methods
skinparam classAttributeIconSize 0
class "装备类型" as Kind
class "装备实例" as Item {
  实物稳定标识与当前资产编号
  状态、临时锁定、管辖领队
}
class "装备资料版本" as Version {
  装备类型与资产编号
  提交版本与审批状态
  交接地点和服务时间
}
class "报名" as Registration
class "预约单" as Order {
  借用人、关联报名（可空）
  预约方式、请求编号
  --
  计算整批展示结果()
}
class "预约明细" as Detail {
  取用时刻、取用截止时刻、应还时刻
  单件状态、占用释放时刻
}
class "交接记录" as Handover {
  确认借出时刻
  实际交回、录入、验收完成时刻
  完好情况与说明
}
class "换装记录" as Swap {
  原实例、替代实例
  同意、决定及理由
}
class "报损记录" as Damage {
  文字说明、证据
}
class "归还更正记录" as Correction
Kind "1" -- "0..*" Version : 版本分类
Item "1" -- "1..*" Version
Registration "0..1" -- "0..*" Order : 关联依据
Order "1" *-- "1..*" Detail
Item "1" -- "0..*" Detail
Version "1" -- "0..*" Detail : 约定版本
Detail "1" -- "0..1" Handover
Detail "1" -- "0..*" Swap
Handover "1" -- "0..*" Correction : 保留历史更正
Item "1" -- "0..*" Damage
Handover "0..1" -- "0..*" Damage : 可关联本次交接
''',
    'fig04-governance-classes': '''
hide empty methods
skinparam classAttributeIconSize 0
class "用户" as User
class "责任移交" as Transfer {
  移交人、接收人
  清单版本与确认、批准结果
}
class "移交清单项" as TransferItem
class "违规" as Violation {
  类型、来源与事件时刻
  首次阅读时刻、是否已消费
}
class "申诉" as Appeal {
  提交时刻、理由与状态
}
class "限制" as Restriction {
  开始、结束与提前解除时刻
}
class "限制依据" as Basis
User "1" -- "0..*" Violation
User "1" -- "0..*" Restriction
Violation "1" -- "0..*" Appeal : 留存历史
Restriction "1" *-- "3" Basis : 固定依据
Violation "1" -- "0..1" Basis : 只消费一次
User "1" -- "0..*" Transfer : 发出
User "1" -- "0..*" Transfer : 接收
Transfer "1" *-- "1..*" TransferItem
''',
    'fig05-activity-flow': '''
start
:领队填写活动资料并提交;
if (资料完整、时间有效？) then (是)
  :保存待审核活动;
else (否)
  :指出错误字段，保留草稿;
  stop
endif
if (管理员在开始前批准？) then (是)
  :发布活动，记录审核与通知待办;
else (驳回或超时)
  :按审核结果退回草稿或拒绝发布;
  stop
endif
:符合参与身份的用户发起报名;
if (资格、活动、截止和名额均满足？) then (是)
  :原子创建有效报名并确认名额;
else (否)
  :返回拒绝原因，保留原名额;
  stop
endif
:活动进行中，领队记录实际签到;
if (活动正常结束？) then (是)
  :系统到时结束，领队给已签到者确认完成;
  :缺席需证据和管理员决定，先处理待审例外;
else (中止)
  :按取消联动处理，保留签到事实;
endif
stop
''',
    'fig06-equipment-flow': '''
start
:用户提交一件或多件装备预约;
if (全部明细满足资格、时段及占用检查？) then (是)
  :同一事务保存预约和全部占用;
else (否)
  :返回各项原因，整体回滚;
  stop
endif
:逐件处理待取用记录;
if (用户取消或到达取用截止？) then (是)
  :取消该明细并释放，不因未取用记违规;
  stop
endif
if (管辖领队在有效时段完成核验？) then (是)
  :确认实物在库、前单均已验收，记录借用中;
else (暂不能交付)
  :保留已建预约并按情况提示交付风险;
  stop
endif
if (超过应还时刻仍未实际交回？) then (是)
  :显示逾期未还，同来源同类型只生效一次;
endif
:管辖领队核实实际交回并登记录入时刻;
:借用中并提示待验收，阻止新预约和再次借出;
if (验收发现损坏？) then (是)
  :记录报损，转维修或停用并提示后单风险;
endif
:登记验收完成，明细转已完成并释放剩余占用;
stop
''',
    'fig07-cancellation-sequence': '''
hide footbox
actor "操作方" as U
participant "应用 API" as API
participant "取消联动协调" as O
participant "活动／报名\\nM02／M03" as A
participant "预约／交接\\nM05／M06" as R
database "集中数据库" as DB
participant "通知与审计\\nM08" as N
U -> API : 提交取消、中止或获批处理
API -> O : 授权检查及请求去重
O -> DB : 开始业务事务并锁定影响范围
O -> A : 重查状态与时间，处理报名与名额
O -> R : 按报名取消尚未借出的关联明细
R --> O : 返回已借出归还责任和通知对象
alt 全部业务更新成功
  O -> DB : 原子提交状态、释放、审计及通知任务
  O --> API : 返回已提交结果
  API --> U : 返回处理结果
  N -> DB : 提交后读取通知任务，持久化发送结果
else 校验或写入失败
  O -> DB : 回滚事务
  O --> API : 返回失败原因
  API --> U : 提示重试或恢复原请求结果
end
''',
    'fig07a-reservation-sequence': '''
hide footbox
actor "参与者" as U
actor "管辖领队" as L
participant "应用 API" as A
participant "预约／资产\\nM05／M04" as R
participant "交接\\nM06" as H
database "集中数据库" as D
U -> A : 提交预约
A -> R : 确认资格、时段和全部实例
R -> D : 检查并原子保存全部明细
R --> A : 返回结果与取用安排
A --> U : 返回预约结果
== 线下借出与归还 ==
L -> A : 核实后确认借出
A -> H : 验证管辖和原约定，登记借出
H -> D : 保存交接及借用中
L -> A : 录入已实际交回
A -> H : 核实交回事实
H -> D : 保存实际交回、录入时刻及待验收
L -> A : 确认验收结果
A -> H : 保存验收，处理损坏及后单风险
H -> D : 原子完成明细、释放占用并记录审计
''',
    'fig07b-publication-sequence': '''
hide footbox
actor "领队" as L
actor "管理员" as A
participant "应用 API" as API
participant "活动管理 M02" as M
database "集中数据库" as D
L -> API : 提交本人活动草稿
API -> M : 检查角色、归属、资料和时间
alt 提交条件满足
  M -> D : 保存待审核状态
  M --> API : 提交成功
  API --> L : 显示待审核
  A -> API : 批准或驳回并填写理由
  API -> M : 核对管理员权限与待审状态
  alt 批准且活动尚未开始
    M -> D : 提交已发布、审核记录及通知任务
  else 驳回
    M -> D : 退回草稿并记录理由及通知任务
  else 批准时活动已经开始
    M --> API : 拒绝发布并说明原因
  end
  API --> A : 返回审核结果
else 缺项、时间错误或无权限
  M --> API : 返回问题，保留原状态
  API --> L : 显示拒绝原因
end
''',
    'fig07c-cancellation-flow': '''
start
:收到报名取消、例外获批、活动取消或中止请求;
if (身份、当前状态与时间符合对应条件？) then (是)
  :在同一事务锁定活动或报名与受影响明细;
else (否)
  :返回原因并保留当前业务状态;
  stop
endif
if (属于活动级取消或中止？) then (是)
  :保存活动结果并记录操作前有效报名者;
  :按活动结果更新报名并关闭待审例外;
else (报名级操作)
  :取消该报名并记录例外决定（如适用）;
endif
:释放相应名额，取消未借出的关联明细并释放占用;
:保留已借出的归还责任和独立预约;
if (全部业务写入成功？) then (是)
  :同一事务提交业务、审计和通知任务;
  :异步生成、保存和推送，失败留痕后重试;
else (否)
  :整体回滚，允许查询原请求或重试;
endif
stop
''',
    'fig08-component': '''
skinparam componentStyle rectangle
component "Web 应用\\n活动／装备／个人记录／工作台" as UI
component "应用 API\\n权限检查、查询与命令入口" as API
component "应用编排\\n取消联动、责任移交、工作台查询" as ORCH
package "业务服务" as BS {
  component "M01\\n身份与访问控制" as M01
  component "M02\\n活动管理" as M02
  component "M03\\n报名管理" as M03
  component "M04\\n装备资产管理" as M04
  component "M05\\n装备预约管理" as M05
  component "M06\\n装备交接管理" as M06
  component "M07\\n违规与申诉管理" as M07
  component "M08\\n通知与审计" as M08
  M01 -[hidden]right- M02
  M02 -[hidden]right- M03
  M03 -[hidden]right- M04
  M05 -[hidden]right- M06
  M06 -[hidden]right- M07
  M07 -[hidden]right- M08
  M01 -[hidden]down- M05
  M02 -[hidden]down- M06
  M03 -[hidden]down- M07
  M04 -[hidden]down- M08
}
component "数据访问层\\n统一事务边界与数据访问" as DAL
component "后台执行器\\n时间任务与通知重试" as W
UI --> API : 提交与查询
API --> ORCH : 分派
ORCH --> BS : 调用模块服务
BS --> DAL : 读写业务数据
W --> BS : 调用到期及待办处理
''',
    'fig09-deployment': '''
skinparam componentStyle rectangle
node "客户端设备" as Client {
  artifact "浏览器" as Browser
}
node "应用服务器" as App {
  artifact "Web 应用与应用 API\\n业务服务 M01–M08、数据访问层\\n后台执行器、附件授权" as Runtime
}
node "数据库节点" as Data {
  database "单一集中数据库" as DB
}
node "受控附件存储" as Attach {
  artifact "证据图片与附件文件" as Evidence
}
node "独立备份位置" as Backup {
  artifact "数据库、附件、配置\\n与必要恢复密钥材料" as Copy
}
cloud "外部短信／邮件服务" as Msg
cloud "外部地图服务（可选）" as Map
Browser --> Runtime : HTTPS／JSON
Runtime --> DB : 受控连接
Runtime --> Evidence : 授权读写
Runtime --> Msg : 验证、消息发送
Runtime --> Map : 必要地点数据
DB ..> Copy : 每日备份
Evidence ..> Copy : 每日备份
Runtime ..> Copy : 配置及恢复资料
''',
}
