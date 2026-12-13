# Lab 9 跨文档对齐口径

- SRS A v1.3 为需求基线。沿用 Lab 7 的 M01–M08 模块边界、数据访问层和单一集中数据库。证据文件由受控存储保存，业务关系和文件元数据驻留数据库。
- 报名截止统一落在 `activities.registration_deadline_at`。未设提前截止时取 `starts_at`，正式报名时刻严格早于二者。
- `reservation_orders.registration_id` 是活动关联预约的依据，独立预约为空。 `reservation_items` 是逐件状态和时间占用的事实来源。采用 `occupancy_released_at` 标记解除占用的原因时间，状态与其原子更新。待验收从 `handover_records.actual_returned_at` 有值、`acceptance_completed_at` 为空派生。
- `violations` 可追查具体报名或预约明细，`first_read_at` 记录第一次完整查看违规。 `appeals` 保留多次历史申诉，至多一份待审。 `restriction_basis` 固定保存本轮 3 条违规依据，每条违规永不重复消费。
- `outbox_events` 持久化每名接收人的通知任务，`notifications` 保存站内通知，`notification_attempts` 引用通知任务记录生成、保存、推送三阶段的失败及重试。业务事务、审计和通知任务原子提交，外部通知异步执行。
- 装备实例有稳定 ID，`equipment_profile_versions` 包含完整的资料快照，`reservation_items.profile_version_id` 保留约定版本。当前编号在 `equipment_instances.current_asset_no` 唯一，当前责任人使用 `equipment_instances.leader_id`。
- 活动取消落为 CANCELLED，进行中中止落为 ENDED 且带中止标记。新装备支持 DRAFT/PENDING_REVIEW/ACTIVE，维修、停用和临时锁定即刻生效。
- 表名尽量继承 E 原稿。加入 `verification_challenges`、`auth_attempts`、`capacity_change_requests`、`equipment_service_windows`、`return_corrections`、`return_review_requests`、`settings_versions`、`reminder_preferences`、`outbox_events`、`request_records`、`cleanup_records` 支撑已有需求。使用数据库无关的逻辑类型，物理引擎由后续实现选定。
- 中止时分别保存签到、完成事实和中止时间。有效名额条件使用报名的三种有效状态、取消时间为空且中止时间为空。取消时间单列以保留统计口径。
- 预约单主提示与部分取消、部分借出计数使用 SRS 详细版 FR-21.2。证据附件以业务外键关联例外、报损、申诉、签到记录、归还核查或归还更正，写入约束确保恰属一项。

## 提交件和复核

- 提交件为 `output/lab9/Lab9_Database_Design.pdf`，共 24 页，含 1 张集中库核心关联图、6 张分域 ER 图、40 张数据库表和 369 个字段。
- 课程手册第 4 页的 Task 1 对应第 1、3、4 节，Task 2 对应第 2 节。第 5 节按 SRS 编号检查数据落表与状态约束。
- 已核对所有表有主键、外键目标键和类型匹配、常用状态长度覆盖枚举。已渲染全部页面，检查 ER 标签、数据字典、表头分页、中文文本和页码。检查为文档和逻辑设计复核。运行时数据库和恢复测试在系统实现后执行。
- 构建入口为同目录 `build.ps1`，数据字典源为 `schema.txt`，图版和连接源为 `build.py`。渲染图、提取文本与 PDF 构建中间件在 `qa/`。
