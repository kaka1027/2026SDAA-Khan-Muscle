# JSON API

所有非静态接口返回 `application/json`，名单导出除外。时间字段须是带时区的 ISO 8601，例如 `2026-12-10T09:00:00+08:00`；服务端统一转为 UTC。请求体上限64KB。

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
| POST `/api/signup` | account, name, password | 邮箱或大陆手机号；默认普通用户 |
| POST `/api/login` | account, password | 创建12小时会话 |
| POST `/api/logout` | `{}` | 立即销毁当前会话 |
| POST `/api/reset-request` | account | 仅 `--demo` 返回教学一次性令牌；10分钟有效 |
| POST `/api/reset` | token, password | 更新密码并销毁所有旧会话 |
| GET `/api/state` | 无 | 按当前身份投影活动、装备、个人/负责业务、通知与信用 |
| GET `/api/roster?id=1` | 活动 ID | 本活动领队；脱敏 CSV；导出审计 |
| GET `/api/audit` | 可选 actor_id, type, id, start, end | 管理员；每页100条，offset选择下一页 |
| GET `/api/statistics` | start, end | 管理员；按半开时间区间计数；页面生成周/月边界 |

认证类接口按客户端地址合计限20次/5分钟。演示服务器直接监听本机，不从不可信的 X-Forwarded-For 读取地址。

## 写命令

以下路径均为 `POST /api/commands/<命令>`。除创建外，`id` 为操作对象的数据库 ID。

| 命令 | 主要参数 | 权限 / 结果 |
| --- | --- | --- |
| save_activity | 可选 id；title, description, route, place, start, end, deadline, difficulty, capacity, safety | 领队；仅新建或本人草稿 |
| submit_activity | id | 本人草稿 → 待审核 |
| review_activity | id, approve:boolean, reason | 管理员，禁止自审；驳回必须给理由 |
| unpublish_activity | id | 无报名历史的已发布活动 → 草稿 |
| cancel_activity | id, reason | 本人领队或管理员；关联取消，进行中为中止结束 |
| register | id=活动ID | 本人报名；原子容量检查；重复返回已有有效报名 |
| cancel_registration | id, reason | 本人≥24小时；领队例外取消必须理由 |
| checkin | id=报名ID, reason | 本活动领队；活动开始后签到或更正说明 |
| complete_registration | id=报名ID | 活动结束，已签到 → 已完成 |
| report_absence | id=报名ID, evidence | 活动结束，未签到；生成待核定缺席违规 |
| save_equipment | 可选 id；asset, name, type, description, place, available_from, available_to | 领队；待审核实例可修改重提 |
| review_equipment | id, approve:boolean, reason | 管理员；禁止自审；审核意见通知 |
| equipment_state | id, status, reason | 管辖领队或管理员；active / maintenance / retired |
| reserve | equipment_ids:array, start, end, 可选 registration_id、operation_id | 本人；全成功/全失败；同 operation_id 重试返回原结果 |
| cancel_reservation | id | 本人或管理员；仅未借出 |
| borrow | id, note | 管辖领队；核验资格、实物在库、取用窗口 |
| return | id, condition:good/damaged, note | 管辖领队；重复返回同一结果；损坏进入维修和待核定 |
| review_violation | id, approve:boolean, reason | 管理员；待核定 → 生效/撤销 |
| appeal | id=违规ID, reason | 本人生效违规，通知7天内 |
| review_appeal | id, approve:boolean, reason, password | 管理员重新验密；支持时撤销违规并重算当前限制 |
| manage_user | id, role:user/leader, active:0/1, password | 管理员重新验密；领队有责任则禁止降权/停用 |
| transfer | id, type:activities/equipment, owner_id, password | 管理员重新验密；转交给有效领队 |
| read_notification | id | 标记本人站内消息已读 |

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

`operation_id` 作用域为当前用户，相同键不同请求内容返回冲突。客户端出现网络中断时保留同一键和同一请求体重试，或通过 `/api/state` 查询最终结果。页面为每次预约对话框创建一个 UUID。

未提供业务数据删除 API。管理员账号由教学初始化预置，界面不允许自助提升到管理员，也不允许修改管理员身份。


## 验收修订接口（2026-12-12）

| 方法/路径 | 参数与返回 | 权限/语义 |
| --- | --- | --- |
| GET /api/availability | start/end 为带时区时间，type可选；返回当前可预约实例 | 排除非在役、服务窗口外、重叠及未归还逾期；查询不锁库存 |
| GET /api/state | limit 1～500，默认50；各集合用 `{collection}_offset`；返回pagination元数据 | 所有集合限制传输数量；角色及active使用数据库实时值 |
| GET /api/roster | id活动；lang=en可选 | Model执行权限、脱敏、导出审计；Controller仅CSV序列化/公式防护 |
| POST /api/contact | id报名或reservation_id预约、reason 3～200字 | 活动负责人/装备负责人/有效管理员；仅当前有效业务范围，查看留痕 |
| POST /api/commands/checkin | id、status=checked_in或registered、checkin可选、reason必填 | 本活动有效领队；时间不得早于活动开始或晚于当前；记录前后值 |

snapshot中非管辖活动领队收到的关联预约只有id、registration_id、equipment_id、equipment_name、status、risk、start、end；无借用人ID、交接备注、完好状况或实际交接时间。完整记录仅对本人、现管辖领队、有效管理员可见。停用账号保留本人查询/申诉，不保留管理查询。

失败管理HTTP请求用相同request_id写入failure审计，只保存路径及固定错误码，不保存请求体、密码、Cookie或令牌。系统任务使用system角色、任务请求号和具体对象审计。查询不再触发tick，独立线程每15秒推进；预约和借出基于实际时间校验。

GET /api/activity?id=：按对象授权加载活动详情，支持记录跨分页打开活动；草稿/待审仍仅本人领队和有效管理员可见。

通知保留message兼容文本，并新增message_key与message_params（JSON字符串）；固定事件键承载id/status等参数，自定义reason不机器翻译。旧记录在建库迁移时幂等补齐。
