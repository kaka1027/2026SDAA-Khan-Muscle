**软件体系结构与设计　Lab 7**

# 4+1 架构设计

**户外健身活动与共享装备协同调度平台**

大家平时在浏览器里报名户外活动、预约公共装备，或者在临近出发时提交例外取消申请。现场工作则由领队把关：带队领队组织活动并登记签到，装备的管辖领队当面确认借出和归还验收，管理员负责审核、例外审批与争议裁决。实物交接发生在线下，平台负责把每一步的约定、履约事实和凭证清楚地记下来。

整个应用采用清晰的分层结构。浏览器对接 Web 页面和应用 API；后端把业务拆成八个模块，部署在同一个应用服务器里，统一通过数据访问层读写一个集中数据库。系统把活动报名、单件预约明细和现场交接记录分开存储，既分清了线上排期和线下履约，也能在活动取消时准确释放名额和未借出的装备档期。

### 视图与阅读入口

| 视图 | 主要回答什么问题 | 对应图表与说明 |
| --- | --- | --- |
| 场景视图（+1） | 系统面向哪些人，他们平时用来办什么事 | 图 1、关键用例 |
| 逻辑视图 | 核心业务对象有哪些，责任和历史记录怎么挂钩 | 图 2–4、实体对应关系 |
| 进程视图 | 请求进来后怎么协作，哪些写入必须打包成败 | 图 5–8、图 11–12、并发与恢复规则 |
| 开发视图 | 后端代码和模块怎么划分，彼此怎么依赖 | 图 9、模块职责和依赖 |
| 物理视图 | 程序和数据分别跑在哪儿，外部服务怎么接 | 图 10、连接和恢复约束 |

### 贯穿各视图的设计约束

- 所有资格和截止判断都以服务器时钟为准，页面统一按 Asia/Shanghai 显示。提交报名必须严格早于有效截止时间和活动开始时间；如果活动没单独设提前截止，就以开始时间为准。
- 每次请求都在服务端核对身份、当前角色和对象归属。领队只能操作自己带的活动和管辖装备；同一账号不能同时担任领队和管理员，也不能切换角色给自己审核。领队和管理员以普通成员身份报名时，同样占名额。
- 关键状态和档期占用都在集中数据库里统一更新。附件文件放进受控文件存储，数据库里保存元数据、权限关联和审计线索。项目最终交付完整可运行系统及配套的设计、测试和用户文档。

本设计依据 Lab 7 实验手册、软件需求规格说明书 A v1.3、Lab 9 集中式数据库约束及课程 4+1 视图讲义编写。

**场景视图**

## 参与者与关键用例

这里的“参与者”包括普通用户，也包括符合报名条件的领队和管理员；一旦他们切回领队或管理员身份处理管理事项，服务端会另外校验对应权限。图里的装备借出和归还验收，统一由该装备的管辖领队当面确认。

**图 1　角色与关键用例**

```plantuml
@startuml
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
actor "参与者" as U
actor "领队" as L
actor "管理员" as A
rectangle "户外健身活动与共享装备协同调度平台" {
  usecase "UC-B01\n提交与审核发布" as UC1
  usecase "UC-B02\n活动报名" as UC2
  usecase "UC-B03\n报名取消与例外审批" as UC3
  usecase "UC-B04\n装备预约" as UC4
  usecase "UC-B05\n借出与归还验收" as UC5
  usecase "UC-B06\n活动取消或中止" as UC6
  usecase "UC-B07\n违规与限制评估" as UC7
  usecase "UC-B08\n违规申诉与裁定" as UC8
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
@enduml
```

| 用例 | 核心操作 | 触发条件、结果与例外处理 |
| --- | --- | --- |
| UC-B01 | 活动提交与审核发布 | 领队填完必填项后送审。管理员只要在活动开始前批准就能发布；如果驳回，必须写明理由并退回草稿。 |
| UC-B02 | 活动报名 | 系统依次检查活动状态、用户资格、截止时间和剩余名额。最后一个名额只放行一个人，重复提交不会多占名额。 |
| UC-B03 | 报名取消与例外审批 | 离开始还有 24 小时以上可直接取消；不足 24 小时须在开始前提例外申请，管理员可在开始后继续批。审批前原报名仍有效，已签到或已完成时直接关闭待审申请。 |
| UC-B04 | 装备预约 | 逐件核查装备状态、取还时间窗、现有占用和用户资格。关联预约要核对本人有效报名并覆盖活动时段；一次约多件时，任一件失败整单回滚。 |
| UC-B05 | 装备借出与归还验收 | 管辖领队当面核验人和实物后再登记借出，归还时把实际交回、系统录入和验收完成三个时间分开记，验收通过才释放剩余档期。 |
| UC-B06 | 活动取消或中止 | 按活动阶段和原因更新报名和尚未借出的关联明细，保留已经借出装备的归还责任，并通知操作前所有有效报名者。 |
| UC-B07 | 违规与限制评估 | 迟还由系统自动记，缺席和损坏由管理员核定。核对来源、发生时间和未消费记录后，再决定是否触发新一轮限制。 |
| UC-B08 | 违规申诉与裁定 | 从系统记下用户首次完整阅读详情起算 7 天。管理员写明理由后裁定，申诉成立时撤销违规并按规则提前解除限制。 |

**逻辑视图**

## 活动与参与记录

活动记录保存着当前负责人、有效报名截止、人数上限和生命周期状态。报名记录把用户和活动连起来，而签到、签到更正以及例外取消申请则单独建表，把现场参与事实和审核往来清清楚楚地分开留痕。

**图 2　活动与报名领域类图**

```plantuml
@startuml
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
@enduml
```

### 对象与业务规则

- 同一个人对同一场活动最多只能有一条有效报名。如果取消后想重新报，满足条件时会新建一条记录，原来的取消记录和审批结果都原样留着。
- 活动发布前每次审核的决定和理由都会保存。已发布但还没开始的活动，加名额可以直接改并记审计；想减名额必须找管理员审批，批准那一刻还要重新核对当前有效报名人数。
- 活动正常结束由系统到点推进，领队再给已签到的成员确认完成。如果是中途叫停（中止），已签到或已完成的报名保留原状态和事实并标为终结，其余报名统一记为活动中止。

对应 Lab 9 的活动、活动审核、名额调整申请、报名、签到和例外取消申请。关联需求：FR-03–FR-06、FR-22。

**逻辑视图**

## 装备预约与交接

用户提交的一张预约单里可以包含一件或多件装备，每一件对应一条独立的预约明细，并锁定当时生效的资料版本。如果这次是跟着活动借装备，预约单就挂在本人有效报名上；单独借用时，报名引用留空即可。

**图 3　装备与预约领域类图**

```plantuml
@startuml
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
@enduml
```

### 事实和派生显示

- 每件装备实例的标识固定不变。审核只针对当次提交的资料版本，待审期间有改动就得重审。已批版本决定新预约的类型、编号、交接地点和服务时间，老明细沿用原约定版本（见 FR-07.1.3）。
- 每件装备的借还结果记在各自明细里。“待验收”由交接时间派生，页面显示“借用中”并附提示。实际交回不晚于录入、验收不早于实际交回；维修、锁定和异常各自保留，更正事实须留原值和证据（见 FR-10.1.3）。
- 整张预约单的状态由明细汇总得出：全取消就显示“已取消”，全完成显示“已完成”，既有取消又有完成则显示“已结束”。只要还有没办完的件，就按逾期未还、待验收、借用中、待取用的优先级给出主提示，部分取消和部分借出另列件数。

对应 Lab 9 的装备类型、装备实例、资料版本、预约单、预约明细、交接、报损与换装记录。关联需求：FR-07–FR-11、FR-21、FR-23、FR-27、FR-30。

**逻辑视图**

## 责任移交与违规申诉

领队卸任或调整时，交接清单会列出他手头所有未结束的活动、管辖装备和还没完结的借还单。违规记录都挂着具体的来源单据，管理员看证据处理缺席、损坏和申诉；限制依据表则专门锁住这一轮处罚真正用掉的那三条违规。

**图 4　管理与裁定领域类图**

```plantuml
@startuml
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
@enduml
```

| 业务对象 | 关联方式与处理边界 |
| --- | --- |
| 责任移交 | 清单必须先由在任且启用的接任领队确认，再交给管理员批准。批准前系统会重新核对清单，如果期间内容变了，必须重新确认。批准后责任和权限同步切换，历史负责人继续留档。 |
| 违规与申诉 | 迟还和损坏挂在预约明细上，缺席挂在报名记录上，同一来源同一种违规不能重复算。首次完整阅读时间记在违规记录上；一条违规可以多次申诉并留存历史，但同一时间最多只能有一份待审申诉。 |
| 本轮限制与依据 | 用户当前没有生效限制时，系统在（评估时刻减 30 天，评估时刻］区间里，按事件时间和记录编号挑出最早的三条有效、未消费违规作为固定依据，并永久标记已消费。限制持续 30 天，只拦新增报名和预约；一旦撤销导致依据不足三条，立即解除限制。 |
| 通知、证据及审计 | 通知任务绑定接收人和业务事件，站内消息记录已读状态，发送尝试表单独记录哪一步失败。图片等附件跟着所属业务对象做权限控制，审计和更正表则完整留住原始事实和改动轨迹。 |

关联需求：FR-02、FR-14–FR-18、FR-23–FR-26、NFR-05。具体表结构、字段和基数见 Lab 9。

**进程视图**

## 活动审核发布与报名签到

活动管理模块 M02 盯紧审核和状态流转，报名管理模块 M03 负责管名额和参与记录。每次写入前都会当场重查资格和截止时间，哪怕后台定时任务晚跑了几秒，也不会放过已经过期的操作。

**图 5　活动组织与参与活动图**

```plantuml
@startuml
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
@enduml
```

### 报名与减额共用检查边界

用户点报名和管理员批减少名额，都会竞争同一条活动记录的互斥锁。拿到锁之后，系统再统一检查活动是否已发布、有没有过有效截止或开始时间、当前有效报名数以及是否重复报名。如果并发报名先一步占满了名额，减额审批就得按新人数重新核对；反过来减额先批下来，新报名就按缩减后的上限判断。网络抖动时，前端凭请求编号查询提交结果即可。

关联用例：UC-B01、UC-B02。需求：FR-03–FR-06、FR-22、NFR-SAF-01、NFR-08、NFR-09。

**进程视图**

## 装备预约、借出与归还验收

装备预约管理 M05 负责查资格和档期，装备资产管理 M04 提供实物信息和已批版本，装备交接管理 M06 负责盯紧线下借出和归还验收。预约单一旦落库，后面借出、交回和验收就按明细逐件推进。

**图 6　装备预约与交接活动图**

```plantuml
@startuml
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
@enduml
```

计划占用按左闭右开区间 [取用时间, 应还时间) 计算，上一单的应还时间和下一单的取用时间刚好接上时允许预约，但真正往外借之前，必须确认上一单已经验收完。东西交回来了但还没验收，页面不再显示当前逾期，真实发生过的迟还记录仍保留，同时继续拦住新预约和再次借出。如果是用户按时还了、领队晚录入造成的误罚，按 FR-14.1.3 留痕撤销并马上重算限制。

关联用例：UC-B04、UC-B05、UC-B07。需求：FR-07–FR-11、FR-14、FR-21、FR-23、FR-27、FR-30。

**进程视图**

## 跨模块交互与联动取消

取消操作往往同时牵扯活动名额和装备档期，所以交由应用编排层统一协调。不管是用户直接退报、例外获批，还是整场活动取消或中止，都会先按 SRS 核对触发条件，通过后在一个事务里同时落库核心状态和通知任务。

**图 7　取消联动与异步通知顺序图**

```plantuml
@startuml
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
hide footbox
actor "操作方" as U
participant "应用 API" as API
participant "取消联动协调" as O
participant "活动／报名\nM02／M03" as A
participant "预约／交接\nM05／M06" as R
database "集中数据库" as DB
participant "通知与审计\nM08" as N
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
@enduml
```

### 联动前后的状态

| 触发场景 | 系统怎么处理 |
| --- | --- |
| 报名直接取消 | 离活动开始还有至少 24 小时可以直接退；不到 24 小时就必须在开始前提交例外申请。 |
| 例外获批 | 管理员写明理由并确认报名仍可取消。如果成员已经签到或完成，就直接关闭待审申请；真是误记了签到，得先走受控更正。 |
| 活动取消或中止 | 还没开始可以取消，已经开始只能中止并记为已结束。系统同步处理受影响的报名和待审例外，保留真实参与事实，中止不记缺席，并通知操作前所有有效报名者。 |
| 关键字段修改 | 活动已发布、未开始且还没人报名时，撤回草稿重审即可。一旦有人报了名，就必须取消原活动并新建草稿重审，让大家重新报名。调人数上限另走 FR-04.2.2。 |

联动取消只动那些还没借出去的关联预约明细；已经拿到手的装备照常要还，跟活动无关的独立预约也不受影响。名额、明细和占用在同一个事务里一起改完；后面的通知如果生成、保存或推送失败，各自记账重试，绝不反过来回滚已经成功的取消结果。

关联用例：UC-B03、UC-B06。需求：FR-04、FR-13、FR-17、FR-18、FR-22、NFR-SAF-02、NFR-08。

**进程视图**

## 预约与交接的事务边界

**图 8　预约申请与实物交接顺序图**

```plantuml
@startuml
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
hide footbox
actor "参与者" as U
actor "管辖领队" as L
participant "应用 API" as A
participant "预约／资产\nM05／M04" as R
participant "交接\nM06" as H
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
@enduml
```

| 并发或同步场景 | 提交顺序、重试与异常处理 |
| --- | --- |
| 同一装备并发预约 | 提交时按装备编号固定顺序加锁，重新检查整张单子里的每件装备和时段；只要有一件撞期或不可用，整笔预约都不生效。预约成功后则允许按单件取消并单独释放档期。 |
| 预约、取消与换装 | 操作都以当前明细状态和当初约定的条件为准。换装需要用户同意，并由管理员在取用截止前确认；系统同步核查新装备，把释放旧占用和建立新占用放在同一事务里提交。 |
| 归还和逾期扫描 | 现场交回、验收和后台逾期扫描共享同一条明细的串行锁，防止撞车。逾期统一按应还时刻记账，重复扫描直接复用结果；过了取用截止没来拿，系统只释放档期，不自动记违规。 |
| 责任移交 | 管理员点批准前，系统会再核一遍接收人资格和清单版本；清单只要有变动就得重新确认。批准时把未结束活动、装备、未完结借还和权限打包切给接任者。 |
| 后台任务 | 定时任务负责补齐活动结束、预约超时和限制到期等状态，但业务入口不等任务，收到请求就当场判资格。任务失败时记下对象、原因和请求编号，重试按原事件去重。 |

关联需求：FR-02、FR-07–FR-10、FR-14、FR-15、FR-17、FR-20、FR-21、FR-26、NFR-08、NFR-09。

**开发视图**

## 应用组件与业务模块

Web 应用负责页面和工作台，应用 API 统一做登录校验、入参检查和结果查询。工作台待办和统计由应用层按角色汇总，跨模块流程交给应用编排层，读写统一收口到数据访问层。后台执行器复用同一套业务规则。

**图 9　应用组件图**

```plantuml
@startuml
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
skinparam componentStyle rectangle
component "Web 应用\n活动／装备／个人记录／工作台" as UI
component "应用 API\n权限检查、查询与命令入口" as API
component "应用编排\n取消联动、责任移交、工作台查询" as ORCH
package "业务服务" as BS {
  component "M01\n身份与访问控制" as M01
  component "M02\n活动管理" as M02
  component "M03\n报名管理" as M03
  component "M04\n装备资产管理" as M04
  component "M05\n装备预约管理" as M05
  component "M06\n装备交接管理" as M06
  component "M07\n违规与申诉管理" as M07
  component "M08\n通知与审计" as M08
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
component "数据访问层\n统一事务边界与数据访问" as DAL
component "后台执行器\n时间任务与通知重试" as W
UI --> API : 提交与查询
API --> ORCH : 分派
ORCH --> BS : 调用模块服务
BS --> DAL : 读写业务数据
W --> BS : 调用到期及待办处理
@enduml
```

| 模块 | 主要职责与依赖关系 |
| --- | --- |
| M01 身份与访问控制 | 管账号、登录会话、角色权限、对象归属和账号停用；责任移交时配合应用编排同步切换权限。 |
| M02 活动管理 | 管活动资料、审核发布、关键变更和名额调整；取消联动时调用 M03、M05，并向 M06 查已借出事实。 |
| M03 报名管理 | 管报名名额、现场签到、签到更正和例外取消申请；校验时读取 M02 的活动边界和 M07 的限制状态。 |
| M04 装备资产管理 | 管装备台账、唯一资产编号、资料版本、服务窗口和在役状态，给 M05 和 M06 提供权威资料。 |
| M05 装备预约管理 | 管批量预约、冲突判断、单件取消和整单状态汇总；读取 M03 的有效报名、M04 的实例、M06 的交接和 M07 的限制。 |
| M06 装备交接管理 | 管线下借出、交回、归还验收和报损登记；读取 M04 的管辖归属和 M05 的预约约定，并对外提供履约事实。 |
| M07 违规与申诉管理 | 管逾期、缺席、损坏认定、30 天限制轮次和申诉裁决；核查时读取 M03 的签到记录和 M06 的交接证据。 |
| M08 通知与审计 | 管站内消息、发送重试、业务事件留痕和操作审计，接收其他七个模块发来的通知任务与审计记录。 |

**物理视图**

## 部署节点与连接

大家平时直接用手机或电脑浏览器访问平台。后端的 Web 页面、API、八个业务模块、数据访问层和后台执行器都跑在应用服务器上。所有结构化业务数据集中存在一个关系数据库里，图片等附件放在受控存储中，必须经过应用层鉴权才能读写。

**图 10　平台部署图**

```plantuml
@startuml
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
skinparam componentStyle rectangle
node "客户端设备" as Client {
  artifact "浏览器" as Browser
}
node "应用服务器" as App {
  artifact "Web 应用与应用 API\n业务服务 M01–M08、数据访问层\n后台执行器、附件授权" as Runtime
}
node "数据库节点" as Data {
  database "单一集中数据库" as DB
}
node "受控附件存储" as Attach {
  artifact "证据图片与附件文件" as Evidence
}
node "独立备份位置" as Backup {
  artifact "数据库、附件、配置\n与必要恢复密钥材料" as Copy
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
@enduml
```

| 节点连接 | 部署与运维约定 |
| --- | --- |
| 浏览器至应用 | 正式环境强制走 HTTPS，接口用 JSON 返回业务码、提示语和请求编号。本机调试允许 HTTP，所有外部服务密钥都只留在服务端。 |
| 应用至数据节点 | 应用统一读写集中数据库和受控附件存储，每次访问先核对记录归属，数据库保存权限判断和关联线索。到期证据清理与恢复重放按 NFR-05 执行。 |
| 应用至外部服务 | 短信和邮件负责验证码与外部推送。验证通道出故障时按 SRS 规则切备用渠道；推送失败自动重试，站内消息照常可读。地图服务异常时退回显示纯文字地址。 |
| 备份与恢复 | 每天把数据库、附件、配置和必需的恢复密钥材料独立备份到外部位置。要求恢复点距故障不超过 24 小时，2 小时内把核心业务拉起来并做完一致性核查。 |

具体选哪种数据库引擎和托管环境由实现阶段决定。依据：SRS §2.4–3.4、FR-17、NFR-03–NFR-05、NFR-07。

**需求追踪**

## 功能需求与设计对应

这张表按 SRS 主编号梳理了每组功能需求在架构里的落点。更细的子编号规则以 SRS 正文和附录为准，对应的实体和表结构见 Lab 9。

| 需求编号 | 对应视图与图表 | 主要负责模块 | 架构中落实的记录或规则 |
| --- | --- | --- | --- |
| FR-01、FR-02、FR-26 | 图 1、图 4、图 9 | M01、应用编排、M02、M04、M06 | 用户、当前角色、会话、责任移交与清单；清单变动后必须重确认，权限随责任一并移交。 |
| FR-03、FR-04 | UC-B01、UC-B06，图 2、5、7、11、12 | M02、M03、M05 | 活动资料、审核历史、名额调整、关键字段修改和活动中止事实。 |
| FR-05、FR-06、FR-22 | UC-B02、UC-B03，图 2、5、7 | M02、M03、M07、M08 | 有效报名、容量校验、签到及更正、例外取消申请、名单导出和操作审计。 |
| FR-07、FR-30 | UC-B04、UC-B05，图 3、6、8 | M04、M05、M06 | 装备资料及审核版本、唯一实物标识、用户同意的换装、临时锁定与异常提示。 |
| FR-08、FR-11、FR-21、FR-27 | UC-B04，图 3、6、8 | M03、M04、M05、M06 | 关联有效报名、预约单与逐件明细、时段占用和借期上限，整单状态从明细现算。 |
| FR-09、FR-10、FR-23 | UC-B05，图 3、6、8 | M04、M05、M06 | 现场借出；分开记实际交回、录入和验收时间；报损说明及受控图片附件。 |
| FR-12、FR-13 | UC-B03、UC-B06，图 3、7、12 | M02、M03、M05、M06、M08 | 个人记录与按权限汇总的准备视图；取消时原子更新报名、名额、明细和占用。 |
| FR-14、FR-15、FR-16、FR-25 | UC-B07、UC-B08，图 4、6、8 | M03、M06、M07 | 违规来源去重、首次完整阅读起算申诉、固定三条限制依据、严重程度分类和撤销。 |
| FR-17、FR-18、FR-24、FR-28 | 图 4 说明、图 7、9、10 | M08、M01、后台执行器 | 通知任务、分阶段失败尝试、普通提醒偏好、不可关闭的重要提醒和操作审计。 |
| FR-19、FR-20、FR-29 | 图 8、9 及应用层 | M02–M08、应用 API | 按首次发布、报名成功、验收完成、有效违规和注册时间统计；预约事件去重；工作台按权限查 [当前, 当前+24 小时] 待归还并单列逾期；M05 细分预约拒绝原因。 |

**需求追踪**

## 质量要求与设计核对

下表把非功能需求拆到了具体的架构设计和后续验收动作里。架构本身只负责留好支撑条件，最终达不达标要看实测环境和真实运行结果。

| 质量需求 | 架构里的支撑方式 | 开发完成后怎么验 |
| --- | --- | --- |
| NFR-01、NFR-02 | 见图 9、10。核心写入保持短事务，外部地图和消息推送从主流程拆出去，账号验证按接口约定独立超时。 | 在固定硬件和数据集下跑 100 人负载，核对浏览和写操作 P95、错误率与超时；按 SRS 检查浏览器和视口适配。 |
| NFR-SAF-01、NFR-SAF-02 | 图 5 在提交入口拦住缺路线、难度、安全提示或负责人的活动；图 7 在取消或中止前锁住有效报名名单并建通知任务。 | 测试缺项拦截；验证活动取消或中止后，通知是否覆盖所有原有效报名者，以及失败后的恢复记录。 |
| NFR-03、NFR-04 | 见图 9、10。M01 和 API 统一做服务端鉴权、会话失效和敏感操作再验证；线上走 HTTPS，附件与隐私按归属放行。 | 核查密码慢哈希与随机盐、登录限速、会话失效、跨账号越权拦截，以及常规输入和浏览器安全防护。 |
| NFR-05 | 见图 4、10。业务事实、附件元数据、审计和清理记录互相关联，附件和备份均按角色受控访问。 | 验证 90 天保护期、未结事项排除、受控清理流程，以及从备份恢复后重放清理记录、防止已删隐私复现。 |
| NFR-06 | 见图 5–8、9。用统一业务流程和幂等机制兜住核心事务，执行失败的事件自动进后台重试和管理员待办。 | 做连续 2 小时稳定性测试，每 5 分钟至少跑完一轮核心流程，专门带上重复提交和卡点截止场景。 |
| NFR-07 | 见图 10。每天把数据库、附件、配置和必要密钥材料备份到独立位置。 | 实际做一次恢复演练，确认恢复点不超过 24 小时、2 小时内恢复可用，并核对名额、占用、归还、违规和通知。 |
| NFR-08、NFR-09 | 见图 5–9。靠原子事务、请求去重、入口当场判资格和后台按对象回查，避免漏跑或重复扣减。 | 压测并发抢位、重复提交、批量预约撞期、取消中断、迟还扫描以及后台任务故障后的恢复。 |

### 参考资料

1\. M Faizan Khan, Software Architecture and Design Lab Manual, Week 7, Architectural Representation。

2\. Software Architecture，Lecture 3，第 48–64 页，4+1 视图、UML 表示和部署视图。

3\. 本项目《软件需求规格说明书》A v1.3，以及《集中式数据库设计》Lab 9。

**进程视图补充图**

## 审核发布与取消联动

**图 11　提交审核与发布顺序图**

```plantuml
@startuml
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
@enduml
```

领队提交草稿后，管理员批准、驳回或超时未审的交互。UC-B01；FR-03、FR-04.1.1、FR-17.1、FR-18.1.1。

**图 12　取消联动活动图**

```plantuml
@startuml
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
@enduml
```

活动取消、中止及个人退报在事务内释放名额与占用，提交后发通知。UC-B03、UC-B06；FR-04.1.2、FR-04.3、FR-13、FR-17、FR-22、NFR-08。
