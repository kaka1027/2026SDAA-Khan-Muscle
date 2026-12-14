# 系统设计：MVC 与 4+1 视图

课程需求见 [Lab 8 软件需求规格说明书](../output/lab8/Lab8_Software_Requirements.pdf)，4+1 视图见 [Lab 7 架构设计](../output/lab7/Lab7_4plus1_Architecture.pdf)。下文记录应用使用的 MVC 结构。

本期使用 SRS 建议基线：逐件装备、半开区间预约、24小时取消界限、未取用最多保留2小时、30天内3次有效违规触发30天限制、7天申诉。所有业务时间存为规范化 UTC 字符串；浏览器按 Asia/Shanghai 展示和输入。

## MVC 设计与职责

```mermaid
flowchart LR
    U[浏览器用户] --> V[View: HTML / CSS / app.js]
    V -->|JSON HTTP 请求| C[Controller: http.py]
    C -->|调用用例| M[Model: platform.py]
    M --> D[Persistence: database.py / SQLite]
    D --> M
    M -->|结果或领域错误| C
    C -->|JSON + request_id| V
    V --> U
    T[定时任务: app.py] --> M
```

| 层 | 文件 | 负责 | 不负责 |
| --- | --- | --- | --- |
| Model | `src/models/platform.py` | 权限与对象归属、状态转换、报名容量、区间冲突、联动取消、信用、统计、持久化通知 | HTTP、DOM、CSS |
| 数据访问 | `src/models/database.py` | Schema、参数化 SQL、外键、事务、连接生命周期 | 页面流程 |
| Controller | `src/controllers/http.py` | 路由、Cookie 认证、请求限制、CSRF 检查、错误码、CSV 协议输出 | 决定谁能借出、如何累计违规 |
| View | `src/views/` | 页面呈现、数据转义、表单、交互、北京时间显示 | SQL、最终权限与库存判断 |
| 组合入口 | `src/app.py` | 启动、依赖装配、教学样例、定时调度 | 页面规则 |

采用浏览器 View 与服务端 Controller 分离的 Web MVC。业务通过显式命令集中进入 Model，避免只有目录叫 MVC、规则实际散落前端。当前 Model 为一个领域门面，内部按用例分支组织；项目扩展时可在保持此边界的前提下拆成账号、活动、装备和信用服务。

## 1. 逻辑视图

```mermaid
classDiagram
    class Platform {
      authenticate(token)
      command(user, action, data, request)
      snapshot(user)
      tick()
      statistics(user, start, end)
    }
    class Database {
      connect()
      transaction()
    }
    class User
    class Activity
    class Registration
    class Equipment
    class Reservation
    class Violation
    class Restriction
    class Appeal
    class NotificationOutbox
    class Audit
    Platform --> Database
    User "1" --> "*" Activity : 组织
    User "1" --> "*" Equipment : 管辖
    User "1" --> "*" Registration : 报名
    Activity "1" --> "*" Registration
    Registration "0..1" --> "*" Reservation : 关联
    Equipment "1" --> "*" Reservation
    User "1" --> "*" Reservation : 借用
    User "1" --> "*" Violation
    Violation "1" --> "0..1" Appeal
    User "1" --> "*" Restriction
    Platform --> NotificationOutbox
    Platform --> Audit
```

### 主要实体与约束

| 表 | 关键约束 / 用途 |
| --- | --- |
| users / sessions / resets | 账号唯一；scrypt 随机盐慢哈希；服务端会话；一次性重置令牌 |
| activities | owner_id 是领队；first_published 只首次写入，支持准确统计 |
| registrations | 活跃报名的 `(user_id, activity_id)` 局部唯一索引；取消后重报是新事件 |
| equipment | asset 唯一；按独立实物管理，状态不等于某个时段是否空闲 |
| reservations | 关联报名可空；每实例独立交接；保存计划与实际时间、实物情况及风险 |
| operations | 同一用户的重试标识唯一；预约 payload 相同则返回原结果，变化则拒绝 |
| violations | `(kind, object_id)` 唯一，避免重复逾期与重复报损计数；保留撤销历史 |
| restrictions | 保存开始、结束、触发依据；已用记录不重新触发 |
| appeals | 每违规一份申诉；保存裁定理由，原违规不删除 |
| notification_outbox / notifications | 与业务同事务写入发件箱；单独投递事务；outbox_id 唯一，重试不重复 |
| audit | 操作人、角色、服务器时间、动作、对象、请求号、摘要及成功结果；无修改删除 API |

外键始终开启。无业务删除接口，避免删除历史责任和证据。当前审计覆盖成功业务变更；拒绝请求通过稳定错误码和请求号响应，尚未建立独立的拒绝操作审计流水。

## 2. 进程视图

### 关联预约与冲突控制

```mermaid
sequenceDiagram
    actor User as 用户
    participant View
    participant Controller
    participant Model
    participant DB as SQLite
    User->>View: 选择报名、多个装备与时间
    View->>Controller: POST reserve + operation_id
    Controller->>Model: command(user, reserve, data)
    Model->>DB: BEGIN IMMEDIATE
    Model->>DB: 检查幂等结果、资格、报名归属与活动覆盖
    loop 每件装备
      Model->>DB: 检查在役、服务区间、逾期、重叠占用
      Model->>DB: 写入预约明细
    end
    alt 任一实例冲突
      Model->>DB: ROLLBACK
      Model-->>Controller: CONFLICT
    else 全部通过
      Model->>DB: 写入审计与幂等结果，COMMIT
      Model-->>Controller: 全部预约 ID
    end
    Controller-->>View: JSON + request_id
    View-->>User: 展示结果
```

SQLite 的 `BEGIN IMMEDIATE` 在检查前取得写事务锁，串行化“读容量/冲突—写占用”。区间重叠条件为 `existing.start < new.end AND existing.end > new.start`，支持 `[09:00,10:00)` 与 `[10:00,11:00)` 衔接。逾期状态额外阻止该实例的任何新增预约；借出时还检查所有实物未归还记录。

### 取消联动、通知与定时任务

取消报名/活动、取消未借出关联预约、通知发件箱和审计在一个事务中提交。已借出预约保留归还责任；独立预约不受活动取消影响。发件箱投递到站内收件箱使用另一事务，失败保留待投递记录，后续重试；业务不回滚。

每15秒推进活动开始/结束、未取用超时与逾期状态。API 读取/命令前也执行 `tick()`，写接口额外按实际服务器时间校验，避免只依赖定时任务。违规唯一约束、终态判断和消息发件箱唯一键保证重复扫描安全。当前定时器和 HTTP 请求共用数据库写锁，适合教学规模，需要压测后再评估更大负载。

```mermaid
stateDiagram-v2
    [*] --> reserved: 原子预约
    reserved --> borrowed: 管辖领队确认
    reserved --> cancelled: 用户/管理员取消或取用超时
    borrowed --> overdue: 超过应还时间
    borrowed --> completed: 完好验收或报损验收
    overdue --> completed: 归还验收
    cancelled --> [*]
    completed --> [*]
```

## 3. 开发视图

```mermaid
flowchart TD
    APP[src/app.py] --> CTRL[src/controllers/http.py]
    APP --> MODEL[src/models/platform.py]
    APP --> DB[src/models/database.py]
    CTRL --> MODEL
    MODEL --> DB
    CTRL --> VIEW[src/views/index.html + app.js + style.css]
    TEST[tests/test_platform.py] --> CTRL
    TEST --> MODEL
    DOC[docs: 架构 / API / 验收 / 运维] -.追踪.-> TEST
```

建议四人分工为账号与权限、活动与报名、装备与调度、信用与通知及质量验证。实际贡献由小组据实登记，本项目不虚构成员或完成记录。每位成员均应能够说明 MVC 边界、关联取消事务以及时间冲突规则。

## 4. 物理视图

```mermaid
flowchart LR
    B[PC / 手机浏览器] -->|本机 HTTP :8000| S[Python 开发服务器]
    subgraph 本机课程演示主机
      S --> M[Model + 定时线程]
      M --> D[(SQLite WAL 数据库)]
    end
    D -.SQLite Backup API.-> F[受控备份文件]
```

正式部署目标：浏览器 → HTTPS 反向代理 → 正式 HTTP 应用容器 → 数据库。当前只实现本机演示部署，不将标准库服务器宣称为生产部署方案。演示代码不依赖地图、支付、短信、云服务或外部 CDN。

## +1. 场景视图

```mermaid
flowchart LR
    L[活动领队] --> A[创建草稿与提交审核]
    A --> ADM[管理员审核发布]
    ADM --> U[用户报名]
    U --> R[关联预约装备]
    R --> H[管辖领队确认借出]
    H --> C[活动领队签到与确认结果]
    C --> RT[管辖领队验收归还]
    RT --> FIN[完成]
    RT --> V[异常: 逾期自动生效 / 损坏待核定]
    V --> AP[用户申诉与管理员裁定]
    U --> CANCEL[取消报名]
    CANCEL --> RELEASE[取消未借出关联预约]
    CANCEL --> KEEP[已借出保留归还责任]
```

场景与验收编号的对应关系见 `acceptance.md`。展示这些图表时，可按课程要求从 Mermaid 导出 SVG / PDF，原始源保留便于更新。


## 2026-12-12 边界与图表修订

Controller不执行业务SQL。roster用例在Model完成实时账号/对象权限、脱敏和导出审计；Controller仅CSV编码与公式防护。logout、bootstrap、contact、availability也属于Model。读事务使用query_only，命令使用BEGIN IMMEDIATE，独立调度线程每15秒运行；普通读取不执行tick。完整交接记录仅向本人、当前管辖领队或有效管理员返回，活动领队仅获得关联准备摘要。停用管理员不能读取审计/统计或用户管理名单。

4+1可独立打开的SVG总览：[逻辑](diagrams/logical.svg)、[进程](diagrams/process.svg)、[开发](diagrams/development.svg)、[物理](diagrams/physical.svg)、[场景](diagrams/scenario.svg)。详细UML/事务流程以本文件Mermaid源图为准；SVG由scripts/export_views.py可重复生成。教师要求的具体图种仍待课程材料确认，不把总览导出冒充已审核的指定UML作业。
