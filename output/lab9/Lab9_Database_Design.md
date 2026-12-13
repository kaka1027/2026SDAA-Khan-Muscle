软件架构与设计 / Lab 9

# 数据库设计

户外健身活动与共享装备协同调度平台

## 1 数据库边界和设计约定

整套平台只用一个集中式关系数据库。Web 前端通过应用服务发起请求，M01 到 M08 八个业务模块统一经由共享数据访问层读写这一个库。像扣活动名额、锁装备档期、保留归还责任和写操作审计这类跨模块动作，都放在同一个事务里提交。图片等附件本体存在受控文件存储中，文件元数据、证据归属和访问权限则由这个数据库统一管起来。

| 模块 | 主要持久化职责 |
| --- | --- |
| M01 身份与访问控制 | 保存用户账号、角色授权、登录会话、认证尝试以及领队责任移交记录。 |
| M02 活动管理 | 保存活动本体、历次审核意见和人数上限调整申请。 |
| M03 报名管理 | 保存活动报名、签到与完成事实、签到更正以及例外取消申请。 |
| M04 装备资产管理 | 保存装备实例、多版资料、服务时间窗、资料审核记录和临时锁定状态。 |
| M05 装备预约管理 | 保存批量预约单、逐件档期占用、换装记录以及独立预约的最长借期配置。 |
| M06 装备交接管理 | 保存线下借出、交回、归还验收、归还时间更正和装备报损记录。 |
| M07 违规与申诉管理 | 保存违规来源、每轮限制锁定的三条依据、限制轮次和历次申诉裁决。 |
| M08 通知与审计 | 保存站内消息、通知重试任务、提醒偏好、证据元数据、审计日志、业务事件和清理记录。 |

工作台待办和周月统计由应用层读取各业务表，按当前用户权限汇总展示。数据访问层负责参数化查询、事务控制、幂等防重和加锁顺序，应用层负责把关角色权限、对象归属以及允许执行的状态流转。

### 类型与键

文档里的 ID 指正整数主键和外键（BIGINT）。INT 表示普通整数，V(n) 是最长 n 个字符的字符串，TEXT 是变长正文，BOOL 是布尔值，TS 是统一按 UTC 存储且至少精确到毫秒的时间戳，JSON 用来存经过校验的结构化快照。装备的开放服务时间按对应资料版本的服务时区解释，所有表名和字段名统一采用小写下划线。

PK 表示主键，FK 表示外键，UQ 表示唯一约束，CK 表示检查约束。跨列条件、数量上限和跨行规则会结合具体表和第 4 节一起说明。所有主键和外键保持类型一致，历史业务事实默认禁止级联删除；需要到期清理的个人资料和附件走受控清理流程，只删敏感内容，保留核心 ID、时间和业务关联。

## 2 实体关系图

总图先交代集中数据库里最核心的跨域主线，后面的六张分图再把各业务域的实体和基数展开。线端的数字或范围代表关联基数，星号表示不设上限，灰色卡片表示从其他业务域引过来的复用实体。操作人、审计字段和各类证据的外键都会在下一章数据字典里逐一列出。

### 总图 集中数据库核心关联

```plantuml
@startuml lab9_er_0
!pragma layout smetana
skinparam backgroundColor white
skinparam defaultFontName Microsoft YaHei
skinparam shadowing false
skinparam linetype ortho
hide circle
hide methods

entity "用户账号\nusers" as users #EEF4F3 {
  id : ID <<PK>>
}

entity "活动\nactivities" as activities #EEF4F3 {
  id : ID <<PK>>
  leader_id : ID <<FK>>
}

entity "报名\nregistrations" as registrations #EEF4F3 {
  id : ID <<PK>>
  activity_id : ID <<FK>>
  user_id : ID <<FK>>
}

entity "违规记录\nviolations" as violations #EEF4F3 {
  id : ID <<PK>>
  registration_id : ID <<FK>>
}

entity "装备实例\nequipment_instances" as equipment_instances #EEF4F3 {
  id : ID <<PK>>
  leader_id : ID <<FK>>
}

entity "预约单\nreservation_orders" as reservation_orders #EEF4F3 {
  id : ID <<PK>>
  registration_id : ID <<FK>>
}

entity "违规申诉\nappeals" as appeals #EEF4F3 {
  id : ID <<PK>>
  violation_id : ID <<FK>>
}

entity "借还交接\nhandover_records" as handover_records #EEF4F3 {
  id : ID <<PK>>
  item_id : ID <<FK, UQ>>
}

entity "预约明细与时段\nreservation_items" as reservation_items #EEF4F3 {
  id : ID <<PK>>
  equipment_id : ID <<FK>>
}

users "1" -- "0..*" registrations
users "1" -- "0..*" activities
users "1" -- "0..*" violations
activities "1" -- "0..*" registrations
registrations "0..1" -- "0..*" violations
registrations "0..1" -- "0..*" reservation_orders
violations "1" -- "0..*" appeals
reservation_orders "1" -- "1..*" reservation_items
equipment_instances "1" -- "0..*" reservation_items
reservation_items "1" -- "0..1" handover_records
reservation_items "0..1" -- "0..*" violations

@enduml
```

从活动报名、关联预约到线下借还和后续申诉，全都在同一个库里靠外键串起来；独立预约的报名外键留空。用户经角色授权后负责带队或管装备，责任移交、通知和审计则按后面的分图连到具体业务对象。

### 图 1 账号、会话与责任移交

```plantuml
@startuml lab9_er_1
!pragma layout smetana
skinparam backgroundColor white
skinparam defaultFontName Microsoft YaHei
skinparam shadowing false
skinparam linetype ortho
hide circle
hide methods

entity "角色字典\nroles" as roles #EEF4F3 {
  code : V(16) <<PK>>
}

entity "账号角色历史\nuser_roles" as user_roles #EEF4F3 {
  id : ID <<PK>>
  user_id : ID <<FK>>
  role_code : V(16) <<FK>>
}

entity "登录会话\nsessions" as sessions #EEF4F3 {
  id : ID <<PK>>
  user_id : ID <<FK>>
}

entity "用户账号\nusers" as users #EEF4F3 {
  id : ID <<PK>>
}

entity "责任移交\nresponsibility_transfers" as responsibility_transfers #EEF4F3 {
  id : ID <<PK>>
  from_leader_id : ID <<FK>>
}

entity "渠道验证\nverification_challenges" as verification_challenges #EEF4F3 {
  id : ID <<PK>>
  user_id : ID <<FK>>
}

entity "认证尝试\nauth_attempts" as auth_attempts #EEF4F3 {
  id : ID <<PK>>
  challenge_id : ID <<FK>>
}

entity "责任移交明细\ntransfer_items" as transfer_items #EEF4F3 {
  id : ID <<PK>>
  transfer_id : ID <<FK>>
}

roles "1" -- "0..*" user_roles
users "1" -- "0..*" user_roles
users "1" -- "0..*" sessions
users "0..1" -- "0..*" verification_challenges
verification_challenges "0..1" -- "0..*" auth_attempts
users "1" -- "0..*" responsibility_transfers
responsibility_transfers "1" -- "0..*" transfer_items

@enduml
```

授权历史同时关联账号和角色。每次责任移交涉及交出和接收两位领队，清单按版本存下来；清单里的每一行只对应一个活动、一件装备或一条未完结的预约明细，目标实体见图 2 至图 4。

### 图 2 活动、报名与例外

```plantuml
@startuml lab9_er_2
!pragma layout smetana
skinparam backgroundColor white
skinparam defaultFontName Microsoft YaHei
skinparam shadowing false
skinparam linetype ortho
hide circle
hide methods

entity "活动审核\nactivity_reviews" as activity_reviews #EEF4F3 {
  id : ID <<PK>>
  activity_id : ID <<FK>>
}

entity "活动\nactivities" as activities #EEF4F3 {
  id : ID <<PK>>
  leader_id : ID <<FK>>
}

entity "活动减额申请\ncapacity_change_requests" as capacity_change_requests #EEF4F3 {
  id : ID <<PK>>
  activity_id : ID <<FK>>
}

entity "用户账号\nusers" as users #F1F3F3 {
  id : ID <<PK>>
}

entity "报名\nregistrations" as registrations #EEF4F3 {
  id : ID <<PK>>
  activity_id : ID <<FK>>
  user_id : ID <<FK>>
}

entity "签到与更正记录\nattendance_records" as attendance_records #EEF4F3 {
  id : ID <<PK>>
  registration_id : ID <<FK>>
}

entity "例外取消申请\nexception_requests" as exception_requests #EEF4F3 {
  id : ID <<PK>>
  registration_id : ID <<FK>>
}

entity "预约单\nreservation_orders" as reservation_orders #F1F3F3 {
  id : ID <<PK>>
  registration_id : ID <<FK>>
}

activities "1" -- "0..*" activity_reviews
activities "1" -- "0..*" capacity_change_requests
activities "1" -- "0..*" registrations
users "1" -- "0..*" registrations
registrations "1" -- "0..*" exception_requests
registrations "1" -- "0..*" attendance_records
registrations "0..1" -- "0..*" reservation_orders

@enduml
```

每条报名都对应一场活动和一个用户账号，签到事实和例外申请跟着报名一起保存。关联预约通过报名 ID 挂接，取消后重新报名会生成新的报名 ID。

### 图 3 装备实例、资料与服务时间

```plantuml
@startuml lab9_er_3
!pragma layout smetana
skinparam backgroundColor white
skinparam defaultFontName Microsoft YaHei
skinparam shadowing false
skinparam linetype ortho
hide circle
hide methods

entity "装备类型\nequipment_types" as equipment_types #EEF4F3 {
  id : ID <<PK>>
}

entity "装备资料版本\nequipment_profile_versions" as equipment_profile_versions #EEF4F3 {
  id : ID <<PK>>
  equipment_id : ID <<FK>>
  type_id : ID <<FK>>
}

entity "装备实例\nequipment_instances" as equipment_instances #EEF4F3 {
  id : ID <<PK>>
  leader_id : ID <<FK>>
}

entity "装备资料审核\nequipment_reviews" as equipment_reviews #EEF4F3 {
  id : ID <<PK>>
  profile_version_id : ID <<FK>>
}

entity "交接服务窗口\nequipment_service_windows" as equipment_service_windows #EEF4F3 {
  id : ID <<PK>>
  profile_version_id : ID <<FK>>
}

entity "预约明细与时段\nreservation_items" as reservation_items #F1F3F3 {
  id : ID <<PK>>
  profile_version_id : ID <<FK>>
}

equipment_types "1" -- "0..*" equipment_profile_versions
equipment_profile_versions "0..*" -- "1" equipment_instances
equipment_profile_versions "1" -- "0..*" equipment_reviews
equipment_profile_versions "1" -- "0..*" equipment_service_windows
equipment_profile_versions "1" -- "0..*" reservation_items

@enduml
```

同一件装备可以有多版历史资料，当前已审过的版本由实例上的 current_approved_version_id 指向（首次过审前可为空）。管辖负责人和资料版本分开维护，预约明细则锁住下单时生效的那一版。

### 图 4 预约占用、换装与交接

```plantuml
@startuml lab9_er_4
!pragma layout smetana
skinparam backgroundColor white
skinparam defaultFontName Microsoft YaHei
skinparam shadowing false
skinparam linetype ortho
hide circle
hide methods

entity "业务配置版本\nsettings_versions" as settings_versions #EEF4F3 {
  id : ID <<PK>>
}

entity "预约单\nreservation_orders" as reservation_orders #EEF4F3 {
  id : ID <<PK>>
  limit_version_id : ID <<FK>>
}

entity "装备实例\nequipment_instances" as equipment_instances #F1F3F3 {
  id : ID <<PK>>
}

entity "换装记录\nequipment_substitutions" as equipment_substitutions #EEF4F3 {
  id : ID <<PK>>
  item_id : ID <<FK>>
}

entity "预约明细与时段\nreservation_items" as reservation_items #EEF4F3 {
  id : ID <<PK>>
  order_id : ID <<FK>>
  equipment_id : ID <<FK>>
}

entity "借还交接\nhandover_records" as handover_records #EEF4F3 {
  id : ID <<PK>>
  item_id : ID <<FK, UQ>>
}

entity "报损记录\ndamage_reports" as damage_reports #EEF4F3 {
  id : ID <<PK>>
  handover_id : ID <<FK>>
}

entity "归还事实更正\nreturn_corrections" as return_corrections #EEF4F3 {
  id : ID <<PK>>
  handover_id : ID <<FK>>
}

entity "归还事实核查\nreturn_review_requests" as return_review_requests #EEF4F3 {
  id : ID <<PK>>
  handover_id : ID <<FK>>
}

settings_versions "0..1" -- "0..*" reservation_orders
reservation_orders "1" -- "1..*" reservation_items
equipment_instances "1" -- "0..*" reservation_items
reservation_items "1" -- "0..*" equipment_substitutions
reservation_items "1" -- "0..1" handover_records
handover_records "0..1" -- "0..*" damage_reports
handover_records "1" -- "0..*" return_corrections
handover_records "1" -- "0..*" return_review_requests

@enduml
```

一张预约单至少包含一条预约明细，独立预约另外指向当时的借期配置版本。换装会同时记下新旧实物与版本；只有真正借出后才会建交接记录，后续的归还核查、时间更正和验收报损都挂在交接记录下。

### 图 5 违规、限制依据、申诉与证据

```plantuml
@startuml lab9_er_5
!pragma layout smetana
skinparam backgroundColor white
skinparam defaultFontName Microsoft YaHei
skinparam shadowing false
skinparam linetype ortho
hide circle
hide methods

entity "报名\nregistrations" as registrations #F1F3F3 {
  id : ID <<PK>>
}

entity "违规记录\nviolations" as violations #EEF4F3 {
  id : ID <<PK>>
  user_id : ID <<FK>>
}

entity "预约明细与时段\nreservation_items" as reservation_items #F1F3F3 {
  id : ID <<PK>>
}

entity "违规限制轮次\nrestrictions" as restrictions #EEF4F3 {
  id : ID <<PK>>
  user_id : ID <<FK>>
}

entity "限制固定依据\nrestriction_basis" as restriction_basis #EEF4F3 {
  rank_no : INT <<PK>>
  violation_id : ID <<FK, UQ>>
}

entity "违规申诉\nappeals" as appeals #EEF4F3 {
  id : ID <<PK>>
  violation_id : ID <<FK>>
}

entity "例外取消申请\nexception_requests" as exception_requests #F1F3F3 {
  id : ID <<PK>>
}

entity "证据附件元数据\nattachments" as attachments #EEF4F3 {
  id : ID <<PK>>
  appeal_id : ID <<FK>>
}

entity "报损记录\ndamage_reports" as damage_reports #F1F3F3 {
  id : ID <<PK>>
}

registrations "0..1" -- "0..*" violations
reservation_items "0..1" -- "0..*" violations
violations "1" -- "0..1" restriction_basis
restrictions "1" -- "3" restriction_basis
violations "1" -- "0..*" appeals
exception_requests "0..1" -- "0..3" attachments
appeals "0..1" -- "0..3" attachments
damage_reports "0..1" -- "0..3" attachments

@enduml
```

每条违规分别关联一条报名或一件预约明细。每轮 30 天限制锁死 3 条固定依据，单条违规在全历史里最多被用一次。例外、报损、申诉和核查图片均靠外键挂回原记录，详见 3.36 节和第 5 节。

### 图 6 通知任务、请求与审计

```plantuml
@startuml lab9_er_6
!pragma layout smetana
skinparam backgroundColor white
skinparam defaultFontName Microsoft YaHei
skinparam shadowing false
skinparam linetype ortho
hide circle
hide methods

entity "用户账号\nusers" as users #F1F3F3 {
  id : ID <<PK>>
}

entity "普通提醒偏好\nreminder_preferences" as reminder_preferences #EEF4F3 {
  user_id : ID <<PK, FK>>
}

entity "站内通知\nnotifications" as notifications #EEF4F3 {
  id : ID <<PK>>
  outbox_event_id : ID <<FK, UQ>>
}

entity "幂等请求\nrequest_records" as request_records #EEF4F3 {
  id : ID <<PK>>
}

entity "通知任务\noutbox_events" as outbox_events #EEF4F3 {
  id : ID <<PK>>
  recipient_id : ID <<FK>>
  request_id : ID <<FK>>
}

entity "通知执行历史\nnotification_attempts" as notification_attempts #EEF4F3 {
  id : ID <<PK>>
  notification_id : ID <<FK>>
}

entity "审计记录\naudit_logs" as audit_logs #EEF4F3 {
  id : ID <<PK>>
  request_id : ID <<FK>>
}

entity "业务事件\nbusiness_events" as business_events #EEF4F3 {
  id : ID <<PK>>
  request_id : ID <<FK>>
}

entity "隐私清理记录\ncleanup_records" as cleanup_records #EEF4F3 {
  id : ID <<PK>>
  request_id : ID <<FK, UQ>>
}

users "1" -- "0..1" reminder_preferences
users "1" -- "0..*" outbox_events
request_records "1" -- "0..*" outbox_events
outbox_events "1" -- "0..1" notifications
outbox_events "1" -- "0..*" notification_attempts
notifications "0..1" -- "0..*" notification_attempts
request_records "1" -- "0..*" audit_logs
request_records "1" -- "0..*" business_events
request_records "1" -- "0..1" cleanup_records

@enduml
```

每条通知任务对应一位接收人；就算外部推送失败，站内消息也照常可读。审计日志、业务事件和清理记录都能凭请求编号反查，自动重试和管理员手动重试都会留下执行记录。

## 3 数据字典

下面按表列出每个持久化字段的逻辑类型、是否可空、键约束和业务用途。涉及批准、撤销和完成的字段都跟着对应状态在同一个事务里写入，状态字段长度按最长的枚举值留足余量。JSON 字段只用来放审计前后差异、可校验的配置快照以及稳定的重试引用。

### 3.1 用户账号 `users`

**M01** · 手机号与邮箱分别唯一，至少一项已经验证的联系方式。停用保留历史和受限入口。个人资料清理按专门流程执行。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 账号编号 |
| display_name | V(120) | 必填 |  | 显示名称 |
| mobile | V(32) | 可空 | UQ | 标准化后的已验证手机号 |
| email | V(254) | 可空 | UQ | 标准化后的已验证邮箱 |
| password_hash | V(255) | 必填 |  | 含算法、盐值和参数的密码哈希 |
| status | V(16) | 必填 | CK | ACTIVE 启用，DISABLED 停用 |
| registered_at | TS | 必填 |  | 注册成功时刻和新增用户统计口径 |
| disabled_at | TS | 可空 |  | 停用时刻 |

### 3.2 登录会话 `sessions`

**M01** · 只存令牌摘要。密码重设使该账号全部会话失效，退出仅撤销当前会话。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 会话编号 |
| user_id | ID | 必填 | FK users.id | 所属账号 |
| token_hash | V(128) | 必填 | UQ | 登录令牌摘要 |
| created_at | TS | 必填 |  | 开始时刻 |
| last_seen_at | TS | 必填 |  | 上次有效操作时刻 |
| expires_at | TS | 必填 |  | 绝对到期时刻，创建后 12 小时 |
| revoked_at | TS | 可空 |  | 撤销时刻 |
| reauth_at | TS | 可空 |  | 管理员最近一次再次验证时刻 |

### 3.3 角色字典 `roles`

**M01** · 初始化为普通用户、领队、管理员。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| code | V(16) | 必填 | PK | USER、LEADER、ADMIN |
| name | V(40) | 必填 |  | 角色名称 |

### 3.4 账号角色历史 `user_roles`

**M01** · 同账号同角色至多一条在授记录。LEADER 和 ADMIN 不得同时在授。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 授权记录 |
| user_id | ID | 必填 | FK users.id | 获授权账号 |
| role_code | V(16) | 必填 | FK roles.code | 授权角色 |
| granted_by | ID | 可空 | FK users.id | 操作人，系统初始化可空 |
| granted_at | TS | 必填 |  | 授权时刻 |
| revoked_by | ID | 可空 | FK users.id | 撤权人 |
| revoked_at | TS | 可空 |  | 撤权时刻 |

### 3.5 渠道验证 `verification_challenges`

**M01** · 同用途和目标的重发立即作废原可用验证码。验证码有效 5 分钟，至多输错 5 次。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 验证编号 |
| user_id | ID | 可空 | FK users.id | 注册前没有账号 |
| purpose | V(24) | 必填 | CK | REGISTER／PASSWORD_RESET／CHANNEL_CHANGE |
| channel | V(12) | 必填 | CK | SMS 或 EMAIL |
| target_hash | V(128) | 必填 |  | 标准化目标的密钥摘要，用于限流和核对 |
| code_hash | V(128) | 必填 |  | 验证码的密钥摘要 |
| sent_at | TS | 必填 |  | 发送申请时刻 |
| expires_at | TS | 必填 |  | 到期时刻 |
| failed_checks | INT | 必填 | CK | 失败次数，0 至 5 |
| consumed_at | TS | 可空 |  | 验证成功并消费时刻 |
| revoked_at | TS | 可空 |  | 重发或撤销后失效时刻 |

### 3.6 认证尝试 `auth_attempts`

**M01** · 保留实施限流所需的最小信息。不保存密码、验证码或完整令牌。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 尝试编号 |
| challenge_id | ID | 可空 | FK verification_challenges.id | 对应发送或校验请求 |
| user_id | ID | 可空 | FK users.id | 能识别账号时填写 |
| action | V(24) | 必填 | CK | CODE_SEND／CODE_CHECK／LOGIN／REAUTH |
| target_hash | V(128) | 可空 |  | 渠道标准化目标或账号标识的密钥摘要 |
| ip_hash | V(128) | 必填 |  | IP 密钥摘要 |
| outcome | V(24) | 必填 |  | 结果代码，包含成功、失败、限流 |
| occurred_at | TS | 必填 |  | 尝试时刻 |

### 3.7 活动 `activities`

**M02** · PK 稳定。人数上限大于零，且当前有效报名人数不超过上限。有效报名截止不得晚于开始，结束晚于开始。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 活动编号 |
| leader_id | ID | 必填 | FK users.id | 当前负责人 |
| source_activity_id | ID | 可空 | FK activities.id | 取消后复制时关联源活动 |
| title | V(160) | 必填 |  | 标题 |
| description | TEXT | 必填 |  | 活动说明 |
| route | TEXT | 必填 |  | 路线 |
| meeting_location | V(300) | 必填 |  | 文字集合地点 |
| difficulty | V(24) | 必填 |  | 难度 |
| safety_notes | TEXT | 必填 |  | 安全提示 |
| starts_at | TS | 必填 |  | 计划开始 |
| ends_at | TS | 必填 |  | 计划结束 |
| registration_deadline_at | TS | 必填 |  | 有效报名截止，未提前截止时等于开始 |
| capacity | INT | 必填 | CK | 正整数人数上限 |
| status | V(20) | 必填 | CK | 见活动状态 |
| first_published_at | TS | 可空 |  | 首次发布时刻，只写一次 |
| closed_at | TS | 可空 |  | 取消或实际结束时刻 |
| closed_by | ID | 可空 | FK users.id | 取消或中止操作人，按时结束可空 |
| terminated | BOOL | 必填 |  | 进行中被中止时为真 |
| closure_reason | TEXT | 可空 |  | 取消或中止时必填 |
| created_at | TS | 必填 |  | 建档时刻 |
| updated_at | TS | 必填 |  | 最近业务变更时刻 |

### 3.8 活动审核 `activity_reviews`

**M02** · 每次提交保留审核快照。活动至多有一条待审记录。活动负责人和审核人由角色与归属权限校验。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 审核编号 |
| activity_id | ID | 必填 | FK activities.id | 审核目标 |
| submitted_by | ID | 必填 | FK users.id | 提交者 |
| submitted_at | TS | 必填 |  | 提交时刻 |
| submitted_snapshot | JSON | 必填 |  | 本次提交内容的快照 |
| status | V(16) | 必填 | CK | PENDING／APPROVED／REJECTED／CLOSED |
| reviewed_by | ID | 可空 | FK users.id | 管理员 |
| reviewed_at | TS | 可空 |  | 处理时刻 |
| decision_reason | TEXT | 可空 |  | 决定或关闭理由，处理后必填 |

### 3.9 活动减额申请 `capacity_change_requests`

**M02** · 同活动至多一条待处理减额。批准时重新取得活动锁，校验当前上限和有效人数。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 减额申请编号 |
| activity_id | ID | 必填 | FK activities.id | 对应活动 |
| submitted_by | ID | 必填 | FK users.id | 负责人 |
| proposed_capacity | INT | 必填 | CK | 拟调整的正整数上限 |
| reason | TEXT | 必填 |  | 申请原因 |
| status | V(16) | 必填 | CK | PENDING／APPROVED／REJECTED／CLOSED |
| submitted_at | TS | 必填 |  | 申请时刻 |
| reviewed_by | ID | 可空 | FK users.id | 审核管理员 |
| reviewed_at | TS | 可空 |  | 审核或关闭时刻 |
| decision_reason | TEXT | 可空 |  | 处理理由 |

### 3.10 报名 `registrations`

**M03** · 同用户同活动至多一条有效报名。历史报名长期保留。报名准入由活动与账号记录共同判定。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 报名编号 |
| activity_id | ID | 必填 | FK activities.id | 对应活动 |
| user_id | ID | 必填 | FK users.id | 参加者 |
| status | V(20) | 必填 | CK | 见报名状态 |
| activity_terminated_at | TS | 可空 |  | 随所属活动中止写入，保留签到或完成事实，排除中止后的有效名额 |
| registered_at | TS | 必填 |  | 报名成功时刻 |
| status_changed_at | TS | 必填 |  | 最近状态变化时刻 |
| cancelled_at | TS | 可空 |  | 报名取消时刻，与成功时刻分别用于统计 |
| closed_by | ID | 可空 | FK users.id | 操作者，系统任务可空 |
| closure_reason | TEXT | 可空 |  | 取消或中止依据 |

### 3.11 签到与更正记录 `attendance_records`

**M03** · 同报名可有多笔历史事实。更正追加记录，保留原记录、自关联及操作审计。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 事实编号 |
| registration_id | ID | 必填 | FK registrations.id | 对应报名 |
| recorded_by | ID | 必填 | FK users.id | 登记领队 |
| operation | V(24) | 必填 | CK | CHECK_IN／COMPLETE／CORRECT／ABSENCE_EVIDENCE |
| original_record_id | ID | 可空 | FK attendance_records.id | 更正时指向同报名原事实 |
| occurred_at | TS | 必填 |  | 实际发生时间 |
| recorded_at | TS | 必填 |  | 录入时刻 |
| result_status | V(20) | 可空 |  | 形成的报名状态，单记证据可空 |
| reason | TEXT | 可空 |  | 更正原因或证据说明 |
| evidence_reference | TEXT | 可空 |  | 核实依据和受控证据引用 |

### 3.12 例外取消申请 `exception_requests`

**M03** · 每条报名至多一条待处理。重新提交另存一条记录，重新报名关闭旧报名的待处理申请。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 申请编号 |
| registration_id | ID | 必填 | FK registrations.id | 申请对应的报名 |
| submitted_at | TS | 必填 |  | 提交时刻，严格早于活动开始 |
| reason | TEXT | 必填 |  | 文字理由 |
| status | V(16) | 必填 | CK | PENDING／APPROVED／REJECTED／CLOSED |
| decided_by | ID | 可空 | FK users.id | 处理管理员，系统关闭可空 |
| decided_at | TS | 可空 |  | 决定或关闭时刻 |
| decision_reason | TEXT | 可空 |  | 处理说明 |

### 3.13 装备类型 `equipment_types`

**M04** · 一类可有零件或多件装备。已有历史引用的类型保留。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 类型编号 |
| name | V(100) | 必填 | UQ | 类型名称 |
| description | TEXT | 可空 |  | 类型说明 |
| active | BOOL | 必填 |  | 可否选作新资料的类型 |

### 3.14 装备实例 `equipment_instances`

**M04** · 每件实物拥有稳定 ID 和负责人。在役后必须有当前已通过审核资料；当前资产编号全局唯一。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 装备实物 ID |
| leader_id | ID | 必填 | FK users.id | 当前管辖领队 |
| current_approved_version_id | ID | 可空 | FK equipment_profile_versions.id | 当前批准版本，须属本实例 |
| current_asset_no | V(64) | 可空 | UQ | 与当前批准版本编号一致，未批准时可空 |
| status | V(20) | 必填 | CK | 见装备状态 |
| locked | BOOL | 必填 |  | 是否临时锁定 |
| locked_by | ID | 可空 | FK users.id | 当前锁定操作者 |
| locked_at | TS | 可空 |  | 当前锁定开始 |
| lock_reason | TEXT | 可空 |  | 当前锁定原因 |
| created_at | TS | 必填 |  | 首次登记时间 |

### 3.15 装备资料版本 `equipment_profile_versions`

**M04** · 实例与版本号组合唯一。已批准版本只读。服务时间另以子表表示，并随该版本保留。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 资料版本 ID |
| equipment_id | ID | 必填 | FK equipment_instances.id | 稳定实物 ID |
| version_no | INT | 必填 | CK | 从 1 起，按实例递增 |
| type_id | ID | 必填 | FK equipment_types.id | 本版本类型 |
| asset_no | V(64) | 必填 |  | 本版本资产编号，历史允许重复 |
| name | V(150) | 必填 |  | 名称 |
| description | TEXT | 必填 |  | 装备说明 |
| handover_location | V(300) | 必填 |  | 约定交接地点 |
| service_timezone | V(80) | 必填 |  | 服务窗口时区，例如 Asia/Shanghai |
| status | V(16) | 必填 | CK | DRAFT／PENDING／APPROVED／REJECTED／CLOSED |
| created_by | ID | 必填 | FK users.id | 编辑领队 |
| created_at | TS | 必填 |  | 创建时刻 |

### 3.16 交接服务窗口 `equipment_service_windows`

**M04** · 同版本同星期窗口不得重叠。每窗左闭右开。跨午夜窗口拆为相邻两段。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 时间窗口编号 |
| profile_version_id | ID | 必填 | FK equipment_profile_versions.id | 所属版本 |
| weekday | INT | 必填 | CK | 1 至 7，星期一为 1 |
| opens_minute | INT | 必填 | CK | 当天起始分钟，0 至 1439 |
| closes_minute | INT | 必填 | CK | 结束分钟，1 至 1440，晚于开始 |

### 3.17 装备资料审核 `equipment_reviews`

**M04** · 每次送审独立一条历史。每实例至多一个待审版本，每版本至多一条待审记录。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 审核编号 |
| profile_version_id | ID | 必填 | FK equipment_profile_versions.id | 被审核版本 |
| submitted_by | ID | 必填 | FK users.id | 送审领队 |
| submitted_at | TS | 必填 |  | 送审时刻 |
| status | V(16) | 必填 | CK | PENDING／APPROVED／REJECTED／CLOSED |
| reviewed_by | ID | 可空 | FK users.id | 审核管理员 |
| reviewed_at | TS | 可空 |  | 处理时刻 |
| decision_reason | TEXT | 可空 |  | 处理理由 |

### 3.18 业务配置版本 `settings_versions`

**M05** · 键与版本号组合唯一。每键至多一条当前生效配置，历史版本保留。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 配置版本 ID |
| setting_key | V(64) | 必填 |  | 如 INDEPENDENT_MAX_HOURS |
| version_no | INT | 必填 | CK | 正整数版本号 |
| integer_value | INT | 必填 | CK | 正整数小时，初始默认 168 |
| changed_by | ID | 可空 | FK users.id | 管理员，初始化可空 |
| effective_at | TS | 必填 |  | 生效时刻 |
| superseded_at | TS | 可空 |  | 被新版本替代的时刻 |

### 3.19 预约单 `reservation_orders`

**M05** · 单笔成功提交生成一张单。关联预约对应本人有效报名，独立预约记录校验时的配置版本。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 预约单号 |
| borrower_id | ID | 必填 | FK users.id | 借用人 |
| registration_id | ID | 可空 | FK registrations.id | 关联预约绑定的具体报名 |
| limit_version_id | ID | 可空 | FK settings_versions.id | 仅独立预约填写 |
| request_id | ID | 必填 | FK request_records.id，UQ | 原子提交的幂等请求 |
| created_at | TS | 必填 |  | 提交成功时刻 |

### 3.20 预约明细与时段 `reservation_items`

**M05** · 每单可有多件，每件单独取消或交接。资料版本须属于对应实物，换装服务窗口和时段重新核验。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 单件预约 ID |
| order_id | ID | 必填 | FK reservation_orders.id | 所属预约单 |
| equipment_id | ID | 必填 | FK equipment_instances.id | 当前安排的实物 |
| profile_version_id | ID | 必填 | FK equipment_profile_versions.id | 约定资料快照 |
| pickup_at | TS | 必填 |  | 约定取用 |
| due_at | TS | 必填 | CK | 应还时刻，晚于取用 |
| status | V(24) | 必填 | CK | 见单件预约状态 |
| occupancy_released_at | TS | 可空 |  | 取消或验收完成时释放占用 |
| status_changed_at | TS | 必填 |  | 状态变更时间 |
| exception_code | V(48) | 可空 |  | 异常原因代码，供协调 |
| exception_marked_at | TS | 可空 |  | 当前异常标记时刻 |
| cancelled_by | ID | 可空 | FK users.id | 取消操作者，系统处理可空 |
| cancellation_reason | TEXT | 可空 |  | 取消时保留理由 |

### 3.21 换装记录 `equipment_substitutions`

**M05** · 只允许管理员在待取用、未到取用截止且用户同意时换装。保留旧实例和旧约定版本。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 换装编号 |
| item_id | ID | 必填 | FK reservation_items.id | 对应明细 |
| from_equipment_id | ID | 必填 | FK equipment_instances.id | 原装备 |
| to_equipment_id | ID | 必填 | FK equipment_instances.id | 替代装备 |
| from_profile_version_id | ID | 必填 | FK equipment_profile_versions.id | 原资料版本 |
| to_profile_version_id | ID | 必填 | FK equipment_profile_versions.id | 替代版本 |
| approved_by | ID | 必填 | FK users.id | 管理员 |
| consented_at | TS | 必填 |  | 借用人同意时刻 |
| consent_reference | TEXT | 必填 |  | 同意证据 |
| changed_at | TS | 必填 |  | 换装提交时刻 |
| reason | TEXT | 必填 |  | 处理说明 |

### 3.22 借还交接 `handover_records`

**M06** · 每明细至多一条交接记录，实际借出才创建。实际交回不得早于借出或晚于录入。验收不得早于实际交回。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 交接记录编号 |
| item_id | ID | 必填 | FK reservation_items.id，UQ | 对应单件预约 |
| borrowed_by | ID | 必填 | FK users.id | 处理借出的管辖领队 |
| borrowed_at | TS | 必填 |  | 实际借出时刻 |
| actual_returned_at | TS | 可空 |  | 归还事实时间 |
| return_recorded_by | ID | 可空 | FK users.id | 归还录入领队 |
| returned_recorded_at | TS | 可空 |  | 归还录入时间 |
| accepted_by | ID | 可空 | FK users.id | 验收操作人 |
| acceptance_completed_at | TS | 可空 |  | 验收完成时间 |
| condition_code | V(16) | 可空 | CK | 验收结果，INTACT 或 DAMAGED |
| condition_notes | TEXT | 可空 |  | 验收说明 |

### 3.23 归还事实更正 `return_corrections`

**M06** · 更新当前交接记录时原子追加前后值和依据。不同操作权限和原因由业务校验。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 更正编号 |
| handover_id | ID | 必填 | FK handover_records.id | 更正的交接 |
| corrected_by | ID | 必填 | FK users.id | 经授权的更正人 |
| corrected_at | TS | 必填 |  | 本次更正操作时刻 |
| before_values | JSON | 必填 |  | 原时间、验收状态及说明 |
| after_values | JSON | 必填 |  | 核实后事实 |
| reason | TEXT | 必填 |  | 更正理由 |
| evidence_reference | TEXT | 必填 |  | 证据的文字说明或受控引用 |

### 3.24 归还事实核查 `return_review_requests`

**M06** · 借用人对本人交接提出核查和证据，管辖领队核实，有争议由管理员处理。保留结果，有实际更正时关联更正记录。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 归还核查编号 |
| handover_id | ID | 必填 | FK handover_records.id | 相关交接记录 |
| submitted_by | ID | 必填 | FK users.id | 提出核查的借用人 |
| submitted_at | TS | 必填 |  | 提出时刻 |
| reason | TEXT | 必填 |  | 情况及所依据的材料 |
| status | V(16) | 必填 | CK | PENDING／ESCALATED／RESOLVED |
| handled_by | ID | 可空 | FK users.id | 最终处理人 |
| handled_at | TS | 可空 |  | 处理结束时刻 |
| resolution | TEXT | 可空 |  | 核实结果及依据 |
| correction_id | ID | 可空 | FK return_corrections.id | 同次交接的更正记录 |

### 3.25 报损记录 `damage_reports`

**M06** · 至少有对应装备，交接发现则同时关联该次交接。报损是证据输入，支持管理员进一步认定。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 报损编号 |
| equipment_id | ID | 必填 | FK equipment_instances.id | 报损装备 |
| handover_id | ID | 可空 | FK handover_records.id | 相关借还交接 |
| reported_by | ID | 必填 | FK users.id | 提交人 |
| reported_at | TS | 必填 |  | 报损提交时刻 |
| description | TEXT | 必填 |  | 具体说明，禁止空白 |
| discovered_at | TS | 必填 |  | 发现损坏时刻 |

### 3.26 责任移交 `responsibility_transfers`

**M01** · 接收人与移交人不同。接收确认必须对应当前清单版本。批准时重核权限、现存责任和清单版本。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 移交单编号 |
| from_leader_id | ID | 必填 | FK users.id | 移交人 |
| to_leader_id | ID | 必填 | FK users.id | 正常启用的接收领队 |
| initiated_by | ID | 必填 | FK users.id | 发起人 |
| initiated_at | TS | 必填 |  | 创建时刻 |
| reason | TEXT | 必填 |  | 移交原因 |
| manifest_version | INT | 必填 | CK | 当前清单版本，正整数 |
| confirmed_version | INT | 可空 |  | 接收人最后确认版本 |
| confirmed_at | TS | 可空 |  | 确认时刻 |
| status | V(20) | 必填 | CK | PENDING_CONFIRMATION／CONFIRMED／APPROVED／REJECTED／CLOSED |
| decided_by | ID | 可空 | FK users.id | 批准或驳回管理员 |
| decided_at | TS | 可空 |  | 处理时刻 |
| decision_reason | TEXT | 可空 |  | 决定依据 |

### 3.27 责任移交明细 `transfer_items`

**M01** · 活动、装备和未完成预约明细三种目标恰填一项。同一移交清单版本不可重复同目标。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 移交明细 ID |
| transfer_id | ID | 必填 | FK responsibility_transfers.id | 所属移交单 |
| manifest_version | INT | 必填 | CK | 所在清单版本 |
| activity_id | ID | 可空 | FK activities.id | 活动目标 |
| equipment_id | ID | 可空 | FK equipment_instances.id | 装备目标 |
| reservation_item_id | ID | 可空 | FK reservation_items.id | 尚未完成借还的预约目标 |

### 3.28 违规记录 `violations`

**M07** · 缺席关联报名，逾期和损坏关联明细。来源与类型组合唯一且撤销后仍保留。读取时刻写入后不可重置。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 违规编号 |
| user_id | ID | 必填 | FK users.id | 参与者或借用人 |
| type | V(16) | 必填 | CK | ABSENCE／OVERDUE／DAMAGE |
| registration_id | ID | 可空 | FK registrations.id | 缺席来源 |
| reservation_item_id | ID | 可空 | FK reservation_items.id | 逾期或损坏来源 |
| damage_report_id | ID | 可空 | FK damage_reports.id | 损坏证据来源，可附核查依据 |
| status | V(16) | 必填 | CK | EFFECTIVE 生效，REVOKED 撤销 |
| event_at | TS | 必填 |  | 按来源判定的实际事件时间 |
| effective_at | TS | 必填 |  | 确认生效时间 |
| confirmed_by | ID | 可空 | FK users.id | 管理员确认，自动逾期为空 |
| severity | V(16) | 可空 | CK | MINOR 轻微，SERIOUS 严重 |
| evidence_summary | TEXT | 必填 |  | 认定依据 |
| first_read_at | TS | 可空 |  | 用户第一次完整阅读确认时刻 |
| revoked_at | TS | 可空 |  | 撤销时刻 |
| revoked_by | ID | 可空 | FK users.id | 撤销管理员，系统自动撤销可空 |
| revoked_reason | TEXT | 可空 |  | 撤销及更正依据 |

### 3.29 违规限制轮次 `restrictions`

**M07** · 同用户最多一轮执行中。实际资格按服务器时间判断，正常到期后可检查开始下一轮。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 限制轮次 ID |
| user_id | ID | 必填 | FK users.id | 受限账号 |
| starts_at | TS | 必填 |  | 本轮检查成功时刻 |
| ends_at | TS | 必填 |  | 计划结束，开始后 30 天 |
| status | V(16) | 必填 | CK | ACTIVE／EXPIRED／RELEASED |
| closed_at | TS | 可空 |  | 到期或提前解除时刻 |
| closure_reason | TEXT | 可空 |  | 提前解除依据 |

### 3.30 限制固定依据 `restriction_basis`

**M07** · 每轮恰好三条，顺序值为 1 至 3。撤销后依据不删除，违规全历史最多消费一次。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| restriction_id | ID | 必填 | PK，FK restrictions.id | 本轮限制 |
| rank_no | INT | 必填 | PK，CK | 选取顺序，1 至 3 |
| violation_id | ID | 必填 | FK violations.id，UQ | 纳入依据的违规 |

### 3.31 违规申诉 `appeals`

**M07** · 每条违规可以保留多条申诉，每次最多一条待审。所有申诉使用同一个首次阅读时刻计算截止。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 申诉 ID |
| violation_id | ID | 必填 | FK violations.id | 申诉目标 |
| submitted_at | TS | 必填 |  | 申请时刻 |
| reason | TEXT | 必填 |  | 文字理由 |
| status | V(16) | 必填 | CK | PENDING／UPHELD／REJECTED／CLOSED |
| decided_by | ID | 可空 | FK users.id | 管理员，撤销后系统关闭可空 |
| decided_at | TS | 可空 |  | 决定时刻 |
| decision_reason | TEXT | 可空 |  | 决定或关闭理由 |

### 3.32 普通提醒偏好 `reminder_preferences`

**M08** · 只影响普通提醒呈现或外部推送。站内历史始终生成，重要提醒一直醒目显示。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| user_id | ID | 必填 | PK，FK users.id | 所属账号 |
| ordinary_highlight | BOOL | 必填 |  | 普通提醒醒目展示偏好 |
| ordinary_push | BOOL | 必填 |  | 普通提醒外部推送偏好 |
| updated_at | TS | 必填 |  | 最近保存时刻 |

### 3.33 通知任务 `outbox_events`

**M08** · 业务同事务为每名接收人保存发送任务及决策时的接收人。幂等键防止重建相同任务。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 任务 ID |
| recipient_id | ID | 必填 | FK users.id | 接收人 |
| request_id | ID | 必填 | FK request_records.id | 业务请求或系统任务 |
| dedupe_key | V(200) | 必填 | UQ | 事件、接收人与用途合成的防重键 |
| event_type | V(48) | 必填 |  | 通知事件类别 |
| object_type | V(48) | 必填 |  | 源对象类型 |
| object_id | ID | 必填 |  | 源对象编号，供追踪 |
| payload | JSON | 必填 |  | 最小消息数据快照 |
| important | BOOL | 必填 |  | 重要通知标记 |
| status | V(16) | 必填 | CK | PENDING／RUNNING／DONE／MANUAL |
| created_at | TS | 必填 |  | 随业务事务写入 |
| next_attempt_at | TS | 可空 |  | 下一次调度时刻 |
| lease_expires_at | TS | 可空 |  | 工作进程租约超时点 |

### 3.34 站内通知 `notifications`

**M08** · 一个任务至多生成一条站内通知。推送失败不影响已入库消息。通知已读独立于违规阅读。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 站内消息 ID |
| outbox_event_id | ID | 必填 | FK outbox_events.id，UQ | 对应通知任务 |
| title | V(180) | 必填 |  | 站内标题 |
| body | TEXT | 必填 |  | 站内消息正文 |
| created_at | TS | 必填 |  | 消息成功保存时刻 |
| read_at | TS | 可空 |  | 读取该条通知的时刻 |

### 3.35 通知执行历史 `notification_attempts`

**M08** · 记录任务分阶段尝试。相同任务、阶段和执行序号组合唯一。生成或保存失败可在没有站内消息时落库。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 执行记录 ID |
| outbox_event_id | ID | 必填 | FK outbox_events.id | 任务来源 |
| notification_id | ID | 可空 | FK notifications.id | 站内消息，尚未生成时为空 |
| stage | V(16) | 必填 | CK | GENERATE／SAVE／PUSH |
| attempt_no | INT | 必填 | CK | 同阶段的正整数执行序号 |
| triggered_by | ID | 可空 | FK users.id | 人工操作的管理员，自动执行为空 |
| attempted_at | TS | 必填 |  | 尝试时刻 |
| status | V(16) | 必填 | CK | SUCCESS／FAILED／UNKNOWN |
| failure_reason | TEXT | 可空 |  | 失败时的脱敏原因 |

### 3.36 证据附件元数据 `attachments`

**M08** · 业务父记录的外键恰填一项。例外、报损和申诉各自最多 3 张。文件由受控存储保管，数据库保留完整关联。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 证据 ID |
| exception_request_id | ID | 可空 | FK exception_requests.id | 例外证据 |
| damage_report_id | ID | 可空 | FK damage_reports.id | 报损证据 |
| appeal_id | ID | 可空 | FK appeals.id | 申诉证据 |
| attendance_record_id | ID | 可空 | FK attendance_records.id | 签到更正或缺席核查证据 |
| return_correction_id | ID | 可空 | FK return_corrections.id | 已核实的归还更正证据 |
| return_review_id | ID | 可空 | FK return_review_requests.id | 待核查的归还证据 |
| uploaded_by | ID | 必填 | FK users.id | 上传人 |
| uploaded_at | TS | 必填 |  | 上传成功时间 |
| storage_key | V(300) | 必填 | UQ | 随机受控文件键 |
| media_type | V(32) | 必填 | CK | 经实测的 image/jpeg 或 image/png |
| size_bytes | ID | 必填 | CK | 1 至 5,242,880 字节 |
| sha256 | V(64) | 必填 |  | SHA-256 摘要 |
| deleted_at | TS | 可空 |  | 批准清理后记录时间 |

### 3.37 幂等请求 `request_records`

**数据访问层** · 调用范围、操作和幂等键三列组合唯一。同键不同消息摘要拒绝。系统事件使用稳定来源键。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 内部请求编号 |
| scope_key | V(120) | 必填 |  | 账号或系统任务命名范围 |
| actor_id | ID | 可空 | FK users.id | 登录操作者，系统任务可空 |
| operation | V(64) | 必填 |  | 操作名 |
| idempotency_key | V(120) | 必填 |  | 客户端或任务幂等键 |
| payload_hash | V(128) | 必填 |  | 规范化后的请求摘要 |
| received_at | TS | 必填 |  | 首次受理时间 |
| finished_at | TS | 可空 |  | 完成时间 |
| outcome | V(16) | 必填 | CK | RUNNING／SUCCEEDED／REJECTED |
| result_code | V(64) | 可空 |  | 结果或业务拒绝代码 |
| result_reference | JSON | 可空 |  | 重试所用结果引用，禁止存秘密 |

### 3.38 审计记录 `audit_logs`

**M08** · 仅受控服务追加，业务成功的审计同事务保存。隐私查询与名单导出留痕，审计前后值按字段脱敏。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 审计 ID |
| request_id | ID | 必填 | FK request_records.id | 请求或系统任务编号 |
| actor_id | ID | 可空 | FK users.id | 操作人，系统任务可空 |
| actor_role | V(16) | 可空 | FK roles.code | 当时角色，系统任务为空 |
| activity_id | ID | 可空 | FK activities.id | 活动维度 |
| equipment_id | ID | 可空 | FK equipment_instances.id | 装备维度 |
| subject_user_id | ID | 可空 | FK users.id | 受影响用户 |
| action | V(64) | 必填 |  | 操作类别 |
| object_type | V(48) | 必填 |  | 具体业务对象类型 |
| object_id | ID | 可空 |  | 对象编号，尚未创建可空 |
| before_values | JSON | 可空 |  | 脱敏前值 |
| after_values | JSON | 可空 |  | 脱敏后值 |
| evidence_reference | JSON | 可空 |  | 更正所用的受控证据引用 |
| reason | TEXT | 可空 |  | 处理原因 |
| outcome | V(16) | 必填 | CK | SUCCESS／REJECTED／FAILED |
| occurred_at | TS | 必填 |  | 操作时间 |

### 3.39 业务事件 `business_events`

**M08** · 预约提交、成功、冲突、取消、借出和验收完成均按稳定事件键去重。保留失败操作的事件，避免回滚丢失。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 业务事件 ID |
| request_id | ID | 必填 | FK request_records.id | 请求编号 |
| event_key | V(200) | 必填 | UQ | 请求、事件种类与对象维度去重键 |
| event_type | V(48) | 必填 |  | 业务事件类别 |
| user_id | ID | 可空 | FK users.id | 相关用户 |
| activity_id | ID | 可空 | FK activities.id | 相关活动 |
| equipment_id | ID | 可空 | FK equipment_instances.id | 相关装备 |
| item_id | ID | 可空 | FK reservation_items.id | 相关明细，失败时可空 |
| occurred_at | TS | 必填 |  | 事件发生时刻 |
| code | V(64) | 可空 |  | 失败或冲突代码 |

### 3.40 隐私清理记录 `cleanup_records`

**M08** · 记录实际清理目标与范围，恢复后按同一幂等键重放。保存清理清单的受控备份，覆盖数据库快照后的清理。

| 字段 | 类型 | 空值 | 键与约束 | 用途 |
| --- | --- | --- | --- | --- |
| id | ID | 必填 | PK | 清理记录 ID |
| request_id | ID | 必填 | FK request_records.id，UQ | 清理或恢复重放幂等凭据 |
| initiated_by | ID | 必填 | FK users.id | 发起管理员 |
| initiated_at | TS | 必填 |  | 发起时刻 |
| scope_manifest | JSON | 必填 |  | 目标编号、清理字段或文件键及范围 |
| retention_anchor_at | TS | 必填 |  | 本次清理目标中最晚保留起点 |
| completed_at | TS | 可空 |  | 清理结束时刻 |
| outcome | V(16) | 必填 | CK | PENDING／SUCCEEDED／FAILED |
| result_summary | TEXT | 可空 |  | 结果描述与可恢复进度 |

## 4 状态、事务与索引

### 4.1 状态与派生信息

| 对象 | 状态取值与持续条件 |
| --- | --- |
| 活动 | 包含 DRAFT 草稿、PENDING_REVIEW 待审、PUBLISHED 已发布、IN_PROGRESS 进行中、ENDED 已结束和 CANCELLED 已取消。活动被中途叫停（中止）时同样落为 ENDED，但 terminated 标记为真；正常结束时，closed_at 记计划结束时刻。 |
| 报名 | 包含 REGISTERED 已报名、CHECKED_IN 已签到、COMPLETED 已完成、CANCELLED 已取消和 TERMINATED 活动中止。只有处在前三种状态，且 cancelled_at 与 activity_terminated_at 都为空，才算有效报名。活动中途中止时会写入中止时间，保留已签到和已完成状态，把其余未结束的报名记为 TERMINATED。出席查询仍展示真实签到和完成，名额统计排除已取消和中止记录，且中止活动禁止认定缺席。 |
| 装备 | 包含 DRAFT 草稿、PENDING_REVIEW 待审、ACTIVE 在役、MAINTENANCE 维修和 RETIRED 停用。资料版本的审核状态和装备实物的运行状态分开存，临时锁定由 locked 字段单独控制。 |
| 预约明细 | 包含 PENDING_PICKUP 待取用、BORROWED 借用中、OVERDUE_NOT_RETURNED 逾期未还、COMPLETED 已完成和 CANCELLED 已取消。“待验收”不是独立状态，而是根据“已记实际交回但尚未验收”实时推算出来的。 |
| 预约单 | 整张单子的状态完全从明细算出来：全取消显示已取消，全完成显示已完成，全部办结且既有完成又有取消时显示已结束。只要还有未完结的件，主提示就按逾期未还、待验收、借用中、待取用的顺序排优先级；已经交回的件不再算进当前逾期数。部分取消和部分借出在对应件数大于零且小于总数时各自显示，其中部分借出包含所有已经借出但还没验收的件（含逾期未还和待验收），界面同时列出各类件数和明细。 |
| 违规与限制 | 违规记录的首次阅读时间为空时，7 天申诉期还没开始算；记下首次阅读时间后往后加 7 天就是截止时刻，刚好踩在截止点上也能交。一条违规有没有被处罚用过，直接查固定依据表。限制记录在 [starts_at, ends_at) 区间内且状态为 ACTIVE 时生效。 |

### 4.2 活动、报名与取消

1. 管理员批准发布活动时，必须确认当前仍早于计划开始时间，并核验路线、难度、安全提示和负责人等必填项，同时按账号拦住自己审自己。已发布活动要改关键信息时，还没人报名就撤回草稿重审，已经有人报名就取消原活动并复制新草稿重审。首次发布时间只记一次。
2. 处理报名时同时锁定活动和用户账号，当场核对限制状态、是否已有有效报名以及真实提交时刻。有效报名数从报名状态现算，防重复报名靠活动锁加条件唯一约束，提交时刻必须严格早于活动开始和有效报名截止。
3. 调高人数上限直接生效并记审计；申请减少名额在审批时和报名抢同一把活动锁，重新确认活动仍处于已发布且未开始状态，并且新上限不能低于当前有效报名人数。
4. 离活动开始还有至少 24 小时可以直接取消；不到 24 小时必须在开始前提交例外申请，管理员批准则可以在活动开始后继续完成。如果成员已经签到或完成，就直接关闭待审例外并写明理由。正常活动判缺席前，必须先把按时交上来的例外申请处理完。
5. 活动取消、中止或报名取消时，在同一个事务里更新活动、报名、待审例外和尚未借出的关联预约明细，同步释放名额和装备档期；已经借出去的件保持不变。活动取消或中止的通知名单取操作前全部有效报名者，涉及已借出装备时另外通知借用人和装备负责人。

### 4.3 装备资料、占用与交接

1. 登记或修改候选资产编号时先核对其他实物的现用编号，审核通过时再借全局唯一约束做最后把关并切换当前版本指针。预约明细锁住的是下单时批准的资料版本和交接地点，预约和借出都按那版服务窗口校验；但实际归还哪怕过了服务时间，也要如实录进系统。
2. 提交预约先锁住选中的装备实物，检查在役状态、是否被锁定以及有没有没完结的真实交接。预约单上的 registration_id 和 limit_version_id 有且只能填一个：关联预约要核对本人报名并覆盖活动时段，独立预约则套用下单时生效的最长借期配置。取用时间不能早于服务器收到请求的时刻；取用和应还两端都必须落在服务窗口内，中间借用过程允许跨过闭门时段。
3. 计划占用按 [pickup_at, due_at) 左闭右开区间算。同一件装备两条未释放的档期，只要满足 A.pickup_at < B.due_at 且 B.pickup_at < A.due_at 就算冲突。上一单的应还时间和下一单的取用时间首尾相接允许排期，但真正借出前仍要确认上一单已经验收完。
4. 一次约多件装备时，按装备 ID 从小到大固定顺序加锁，所有校验和明细写入一起提交。明细取消或验收完成时，同步写入 occupancy_released_at 标记计划占用已释放。但只要装备处于逾期未还或已交回待验收，哪怕原计划时段已经过去，真实交接事实依然会拦住新预约和再次借出。
5. 取用截止时间取“约定取用加 2 小时”和“应还时间”里更早的那一个，过点没来拿就自动取消明细并释放档期。换装前同时锁住新旧两件装备，核对管理员权限、用户同意、还没过取用截止以及新版本适配，再在一个事务里把旧占用换成新占用并留档。
6. 借出前核实借用人身份、实物在库、当前状态以及上一单已经验收，再登记借出。交接记录按单件预约生成，数据库约束每条明细最多对应一条交接记录。验收发现损坏时，同事务把装备切为维修或停用并标记后续受影响的预约；管理员临时锁定装备时，同事务写明原因、把未借出预约标为异常并生成通知任务。

### 4.4 责任移交与违规

发起责任移交后会存一份带版本号的清单，接任领队确认时要明确对准这个版本。管理员点批准时锁定相关账号和业务记录，再次核对接任人资格、确认版本是不是最新，以及所有该交接的事项有没有漏掉。整个移交在一个事务里切完，活动和装备负责人同步变更，未完结订单后面的交接权限也跟着装备新负责人走，而已结束活动的历史负责人照常留档。

违规事件时间统一按真实发生点算：缺席记活动计划结束时刻，逾期记应还时刻，损坏记验收发现时刻。逾期只针对真正借出去的装备判断，实际交回刚好等于应还时刻也算按时。如果是领队晚录入导致的误判，通过归还更正撤销逾期，同时留住原违规、已消费标记和更正审计，并关闭对应的待审申诉。

每当新违规生效或上一轮限制正常到期，系统都会对这个账号串行做一次检查：在 (t−30 天, t] 范围内筛出有效且未消费的违规，按事件时间和 ID 挑出最早 3 条，原子写入 30 天限制和 3 条固定依据。如果事后撤销违规导致这轮有效依据不到 3 条，马上解除限制，保留原依据记录，既不拿别的违规补空位，也不立刻重算新一轮。申诉还没出结果前，原有限制照常生效。

### 4.5 幂等、审计与通知

写接口进来后先按稳定的请求键建好或查出请求记录，同一请求串行执行，重复提交直接返回已有结果。一旦业务校验没过，只回滚这次业务数据写入，把请求结果、失败审计和冲突事件原样留下来。后台任务按业务来源和动作去重。所有用户请求都在入口当场查截止、归还和限制条件，后台任务正常情况下在 60 秒内把状态补齐。

核心业务落库时，连同审计日志、业务事件和通知任务一起提交。后台工作进程按租约领任务，把生成、保存、推送三个阶段的报错和重试次数分开记。同一个任务只建一条站内消息，外部推送带上防重键；首次失败后每隔 1 分钟自动重试，最多 3 次，还失败就转进管理员待办。单次外部调用最多等 10 秒，超时或失败绝不回滚已经办成的业务。

### 4.6 键与访问索引

| 业务场景 | 关键约束与访问索引 |
| --- | --- |
| 身份与认证 | 手机号和邮箱分别唯一，会话令牌摘要唯一。认证尝试建 (action, target_hash, occurred_at) 和 (action, ip_hash, occurred_at) 索引。角色互斥靠按账号加锁后核验。 |
| 报名与审核 | 报名建 (activity_id, status, cancelled_at, activity_terminated_at) 和 (user_id, activity_id, registered_at) 索引；有效报名按第 4.1 节条件建条件唯一键 (activity_id, user_id)。审核、减额和例外申请各按父键和状态查待办。 |
| 装备与占用 | 资料版本按 (equipment_id, version_no) 唯一，当前资产编号全局唯一。明细建 (equipment_id, occupancy_released_at, pickup_at, due_at) 索引支撑档期查重，同一装备串行写占用。工作台用 (status, due_at) 和装备负责人查待归还或逾期件。 |
| 违规与申诉 | 缺席按 (type, registration_id) 唯一，逾期和损坏按 (type, reservation_item_id) 唯一。违规建 (user_id, status, event_at, id) 索引，申诉建 (violation_id, status) 索引；同一账号生效中的 ACTIVE 限制建条件唯一键。 |
| 通知及操作追溯 | 通知任务建 (status, next_attempt_at) 和 (recipient_id, created_at) 索引，尝试记录按 (outbox_event_id, stage, attempt_no) 唯一。审计按请求、用户、活动、装备和时间查，业务事件按 (event_type, occurred_at) 汇总。 |

条件唯一约束优先用关系数据库原生能力实现；如果换用的引擎不支持，就锁住父记录或专用互斥行后再查再写，并覆盖全部写入入口。所有需要反向查询的外键列都配索引。跨模块操作按统一资源顺序加锁，同类记录按主键升序锁；重读发现锁范围变了或者撞上死锁时，直接回滚并凭原请求编号安全重试。

## 5 需求追踪与数据库检查

| 对应需求 | 落表位置与验收检查点 |
| --- | --- |
| FR-01、02、26，NFR-03、04 | 核对 users、sessions、roles、user_roles、verification_challenges、auth_attempts 和 responsibility_transfers；重点验会话失效、角色互斥、对象归属和移交清单重确认。 |
| FR-03～06、22，NFR-SAF-01、02 | 核对 activities、activity_reviews、capacity_change_requests、registrations、attendance_records 和 exception_requests；模拟两人抢最后一个名额、报名与减额并发、取消后重报、关闭待审例外和通知对象快照。 |
| FR-07～10、21、23、27、30 | 核对装备版本、服务窗口、审核、预约单与明细、换装、交接、更正、报损和配置表；验证新旧资料并存、跨天档期、整单回滚、临时锁定、超时释放和待验收拦截。 |
| FR-11～13 | 通过 reservation_orders.registration_id 挂接有效报名；验证借期覆盖整场活动、取消时跨表原子更新，以及已借出装备继续走完归还验收。 |
| FR-14～16、25 | 核对 violations、restrictions、restriction_basis 和 appeals；验证事件时间口径、同源去重、误记撤销、依据消费、首次阅读计时、原期限内重提和提前解除限制。 |
| FR-17、24、28 | 核对 outbox_events、notifications、notification_attempts 和 reminder_preferences；模拟三类失败阶段与人工重试，检查站内可读性和重要提醒不可关闭。 |
| FR-18、20，NFR-08、09 | 核对 request_records、audit_logs 和 business_events；确保重复提交不产生重复名额、占用、交接和违规，业务回滚时仍保留失败记录。 |
| FR-19、29，NFR-01、02、06 | 核查核心查询是否命中索引；统计口径按首次发布、成功报名、验收完成、有效违规和注册时间算；工作台归还待办含当前至未来 24 小时边界，逾期单独列出。 |
| NFR-05、07 | 核对 attachments、cleanup_records 和受控备份；演练恢复后逐项核对名额、占用、取消、归还责任、固定依据和通知，并确认备份和附件访问受权控制。 |

### 证据保留与恢复

例外申请、报损和申诉上传的图片，各自通过外键挂在对应的业务记录上；签到更正和缺席核查关联 attendance_records，归还核查申请和核实后的更正分别关联 return_review_requests 与 return_corrections。读取证据时按父记录核验权限，核查时把证据和结果一并呈现；上传前必须校验真实文件类型和大小上限。

证据至少保留 90 天，起点取业务处理结束、相关申诉复查结束和课程验收复查结束三者中最晚的那个时刻。管理员发起清理时，系统会再次检查资格和未结事项；清理过程会保留重试进度和核心关联，以后从备份恢复时必须先重放已登记的清理记录再对外开放。所有备份、密钥材料和证据都按角色受控访问。每天定期备份并在课程验收时实跑恢复演练，确认恢复点不超过 24 小时，且 2 小时内能恢复可用并核对一致。

### 依据

- 《Week 9 Lab》，第 4 页项目任务。
- 《软件需求规格说明书》，A v1.3，需求编号、状态规则与参数。
- 《4+1 架构设计》，Lab 7，模块边界、跨模块事务和部署关系。
