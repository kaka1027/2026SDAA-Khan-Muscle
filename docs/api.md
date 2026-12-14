# JSON API

业务接口使用 `application/json`，名单和证据图片按对应格式返回。时间字段使用带时区的 ISO 8601，例如 `2026-12-10T09:00:00+08:00`，服务端统一转为 UTC。普通请求体上限 64 KiB，支持证据的命令最多接收 3 张 JPEG 或 PNG，每张最多 5 MiB，图片使用 Base64 数组 `images`。

成功：

```json
{"data":{"id":1,"message":"操作成功"},"request_id":"request-id"}
```

失败：

```json
{"error":{"code":"CONFLICT","message":"装备时段冲突或逾期未归还"},"request_id":"request-id"}
```

| 业务码 | HTTP | 含义 |
| --- | --- | --- |
| INVALID | 400 | 参数或状态不允许 |
| UNAUTHENTICATED | 401 | 无会话、会话过期、账号密码错误 |
| FORBIDDEN / RESTRICTED | 403 | 权限不足、归属不符、信用限制或 CSRF 不合格 |
| NOT_FOUND | 404 | 记录/接口不存在 |
| CONFLICT | 409 | 名额、库存、重复申请或幂等键冲突 |
| RATE_LIMITED | 429 | 认证请求限速 |
| UNAVAILABLE | 503 | 当前没有配置的验证通道 |
| INTERNAL | 500 | 未预期服务异常；携请求编号排查 |

## 认证与读取

所有 POST 必须包含 `Content-Type: application/json` 和 `X-Requested-With: TrailTogether`。服务端不开放 CORS；浏览器使用 HttpOnly、SameSite=Strict 的服务端会话 Cookie。教学 HTTP 不启用 Secure，非教学会话标记 Secure 并要求 HTTPS。

| 方法 / 路径 | 参数 | 说明 |
| --- | --- | --- |
| POST `/api/verify-contact` | account | 发送注册验证码，返回 challenge |
| POST `/api/signup` | account, name, password, challenge, code | 验证邮箱或大陆手机号后创建普通用户 |
| POST `/api/login` | account, password | 会话最长 12 小时，空闲 30 分钟失效 |
| POST `/api/logout` | `{}` | 立即销毁当前会话 |
| POST `/api/reset-request` | account | 向已验证联系方式发送验证码，返回 challenge |
| POST `/api/reset` | account, challenge, code, password | 验证通过后更新密码并销毁所有旧会话 |
| POST `/api/contact-code`、`/api/update-contact` | account, password；提交时加 challenge, code, primary | 验证并绑定备用联系方式，或设为主联系方式 |
| GET `/api/operation` | id 为本人操作标识或请求编号 | 查询该请求的服务端结果 |
| GET `/api/evidence` | id 为图片编号 | 按申请或借还记录归属检查查看权限 |
| GET `/api/state` | 无 | 按当前身份投影活动、装备、个人/负责业务、通知与信用 |
| GET `/api/roster?id=1` | 活动 ID | 本活动领队；脱敏 CSV；导出审计 |
| GET `/api/audit` | 可选 actor_id, type, id, start, end | 管理员；每页100条，offset选择下一页 |
| GET `/api/statistics` | start, end | 管理员；按半开时间区间计数；页面生成周/月边界 |

验证码有效 5 分钟，按联系方式和客户端 IP 限制发送频率。账号连续 5 次失败、或客户端 IP 在 15 分钟内失败达到 50 次时暂停对应的登录 15 分钟。

## 写命令

以下路径均为 `POST /api/commands/<命令>`。除创建外，`id` 为操作对象的数据库 ID。

| 命令 | 主要参数 | 权限 / 结果 |
| --- | --- | --- |
| save_activity | 可选 id、sport_type、deadline；title, description, route, place, start, end, difficulty, capacity, safety | 领队新建或修改本人草稿。省略截止时间时使用开始时间 |
| submit_activity | id | 本人草稿 → 待审核 |
| review_activity | id, approve:boolean, reason | 管理员，禁止自审，须填写理由 |
| change_capacity、review_capacity | id, capacity；审批提交申请 ID、approve、reason | 领队可增额。减额由管理员审批并复查有效报名数 |
| unpublish_activity | id | 无报名历史的已发布活动 → 草稿 |
| cancel_activity | id, reason | 本人领队或管理员；关联取消，进行中为中止结束 |
| register | id=活动ID | 本人报名；原子容量检查；重复返回已有有效报名 |
| cancel_registration | id, reason | 本人距活动开始至少 24 小时可直接取消 |
| request_cancellation、review_cancellation | id, reason，审批另需 approve | 本人提交例外申请，管理员裁定 |
| checkin | id=报名ID, reason | 本活动领队；活动开始后签到或更正说明 |
| complete_registration | id=报名ID | 活动结束，已签到 → 已完成 |
| report_absence | id=报名ID, evidence | 活动结束，未签到；生成待核定缺席违规 |
| save_equipment、submit_equipment | 实例 id、资料、可选 opens/closes；提交时传 id | 领队保存草稿或生成资料版本，再提交审核 |
| review_equipment | id, approve:boolean, reason, review_token 或 revision_id | 管理员审核当前提交，禁止自审 |
| equipment_state、lock_equipment | id, reason, status 或 locked:boolean | 管辖领队维护使用状态，管理员管理临时锁定 |
| reserve | equipment_ids:array, start, end, 可选 registration_id、operation_id | 本人；全成功/全失败；同 operation_id 重试返回原结果 |
| cancel_reservation | id | 本人可取消待取用预约，管理员可取消待取用异常预约 |
| borrow | id, note | 管辖领队核验借用人、库存、前次验收和取用窗口 |
| receive_return、return | id, received；验收另需 condition、note | 管辖领队分别登记实际交回和验收结果 |
| propose_replacement、accept_replacement、apply_replacement | 预约 ID 和替代实例 ID，后续传换装提议 ID | 管理员提议，借用人同意后由管理员复查库存并原子换装 |
| review_violation | id, approve:boolean, reason | 管理员；待核定 → 生效/撤销 |
| violation_detail、appeal | id 为违规 ID，申诉另需 reason | 本人首次打开完整详情后起算 7 天 |
| review_appeal | id, approve:boolean, reason, password | 管理员重新验密；支持时撤销违规并重算当前限制 |
| manage_user | id, role:user/leader, active:0/1, password | 管理员重新验密；领队有责任则禁止降权/停用 |
| transfer、confirm_transfer、approve_transfer | source_id, owner_id, reason, password；后续传移交 ID | 管理员发起，接收领队确认，管理员复核清单后批准 |
| read_notification | id | 标记本人站内消息已读 |
| read_other_notifications | 无 | 一次标记本人全部普通未读消息，覆盖未加载的分页 |

批量关联预约示例：

```json
{
  "equipment_ids": [1, 2],
  "registration_id": 1,
  "start": "2026-12-10T08:00:00+08:00",
  "end": "2026-12-10T17:00:00+08:00",
  "operation_id": "a-client-generated-uuid"
}
```

`operation_id` 作用域为当前用户，相同键不同请求内容返回冲突。客户端遇到网络中断时，可查询 `/api/operation?id=...` 或以同一操作标识及请求内容重试。

未提供业务数据删除 API。管理员账号由教学初始化预置，界面不允许自助提升到管理员，也不允许修改管理员身份。


## 验收修订接口（2026-12-12）

| 方法/路径 | 参数与返回 | 权限/语义 |
| --- | --- | --- |
| GET /api/availability | start/end 为带时区时间，type可选；返回当前可预约实例 | 排除非在役、服务窗口外、重叠及未归还逾期；查询不锁库存 |
| GET /api/my-equipment | `view=active` 或 `view=history`，`offset` 为非负分组偏移量，默认取活动借还首批 | 只返回当前账号。每页最多 20 组，批量预约按整组返回；包含 `server_time`、`pagination` 以及 `groups`。各组提供 `focus_id`、状态数量和单件明细。 |
| GET /api/state | limit 1～500，默认50；各集合用 `{collection}_offset`；返回pagination元数据 | 所有集合限制传输数量；角色及active使用数据库实时值 |
| GET /api/roster | id活动；lang=en可选 | Model执行权限、脱敏、导出审计；Controller仅CSV序列化/公式防护 |
| POST /api/contact | id报名或reservation_id预约、reason 3～200字 | 活动负责人/装备负责人/有效管理员；仅当前有效业务范围，查看留痕 |
| POST /api/commands/checkin | id、status=checked_in或registered、checkin可选、reason必填 | 本活动有效领队；时间不得早于活动开始或晚于当前；记录前后值 |

snapshot中非管辖活动领队收到的关联预约只有id、registration_id、equipment_id、equipment_name、status、risk、start、end；无借用人ID、交接备注、完好状况或实际交接时间。完整记录仅对本人、现管辖领队、有效管理员可见。停用账号保留本人查询/申诉，不保留管理查询。

失败的管理请求在审计中保留相同的请求编号、路径、业务对象编号和固定错误码。管理员查看证据附件时记录关联的业务对象。调度失败进入管理员待办，恢复后可按原失败请求编号追溯。独立调度每 15 秒推进，预约、借出和签到按实际时刻校验。

`/api/state` 的活动记录包含 `can_unpublish`，表示当前领队是否可将该活动撤回草稿。判断依据为当前负责人、活动是否已发布且未开始，以及是否曾产生报名。提交撤回时服务端在事务内重新检查。

GET /api/activity?id=：按对象授权加载活动详情，支持记录跨分页打开活动；草稿/待审仍仅本人领队和有效管理员可见。

## 运动入门向导

- `GET /api/guide` 需登录且账号有效。返回 `sports`、`activity` 和 `guide`。可通过 `lang=en` 返回英文指南。
- 传 `sport=hiking|walking|strength|core` 返回准备清单与四阶段流程。传 `activity_id` 时按活动详情权限检查，支持已发布与进行中的活动。活动的 `sport_type` 用于默认选择，未标注时由用户选择。
- 单独传 `equipment`（器材类型名称）返回使用前检查、使用步骤和注意事项。实际可借时段通过 `/api/availability` 查询。
- `save_activity` 的 `sport_type` 使用同一组类型编码。编辑时省略字段保留已有类型，空字符串或 `null` 清除类型。

通知保留message兼容文本，并新增message_key与message_params（JSON字符串）；固定事件键承载id/status等参数，自定义reason不机器翻译。旧记录在建库迁移时幂等补齐。
