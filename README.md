# K's Muscle · 健身器材借用与运动活动平台

**Gear up. Get strong.** 借用合适的器材，找到运动伙伴，让每一次训练更有动力。K's Muscle 提供器材预约借还、活动组织与报名，以及带有侧边虚构教练 **K 教练** 的本地运动推荐助手。

依据 `paper/` 中 SRS V1.1 与课程要求构建的 **MVC Web 系统**。后端采用 Python 标准库和 SQLite，前端采用 HTML / CSS / JavaScript；运行无需安装第三方依赖。

## 启动

需要 Python 3.11 或更高版本，在项目根目录执行：

```powershell
python src/app.py --demo
```

浏览器访问 **http://127.0.0.1:8000**。首次启动创建数据库、三个虚构教学账号、活动和装备样例，后续启动保留数据。`--demo` 还会一次性补入完整行程与消息示例，不覆盖已有业务记录。`Ctrl+C` 停止服务。

登录页及登录后顶部提供 **EN / 中文** 切换，语言偏好保存在当前浏览器。界面、表单、状态、业务错误和内置演示内容支持双语；自定义内容与人工处理说明保留原文，切换不会清空已填写的表单。业务时区始终为北京时间（UTC+8）。

| 角色 | 账号 | 密码 |
| --- | --- | --- |
| 普通用户 | user@example.test | TrailDemo2026! |
| 活动领队 | leader@example.test | TrailDemo2026! |
| 公司管理员 | admin@example.test | TrailDemo2026! |

`--demo` 只允许监听本机，并启用教学密码重置通道。它不发送真实邮件或短信。首次建库后可在界面注册更多普通用户，由管理员授予领队身份。

使用普通用户账号查看“我的行程”和“消息与信用”，可体验待参加、已完成、已取消活动，以及待取用、归还、逾期和申诉撤销示例。它们均为虚构教学数据。自动化浏览器测试使用 `--no-walkthrough` 隔离这些示例。

## MVC 目录

```text
src/
  app.py                    组装数据库、模型、控制器和定时任务
  models/
    database.py             表结构、SQLite 连接与事务
    platform.py             权限、业务规则、状态机、查询与通知发件箱
    coach.py                本地运动推荐及器材使用指南
    demo.py                 幂等初始化虚构行程、借还与消息示例
  controllers/
    http.py                 HTTP 路由、认证、CSRF、限速、响应与错误映射
  views/
    index.html              页面骨架
    app.js                  界面、表单及 JSON API 调用
    i18n.js                 中英文界面及内置内容翻译
    style.css               响应式布局与视觉样式
  data/                     本地数据库，运行时生成，不提交 Git
tests/
  test_platform.py          业务与 HTTP 验收测试
  test_coach.py             推荐目标、在役库存及输入校验测试
  browser-smoke.cjs         双语、菜单、动效和核心业务浏览器检查
docs/
  architecture.md           MVC、4+1 视图、数据模型与设计依据
  api.md                    接口及请求示例
  acceptance.md             需求追踪、测试说明与验收差异
  operations.md             操作、部署与备份恢复指南
```

**Model 执行所有业务约束；Controller 不实现调度规则；View 不接触数据库。** 即使绕过页面直接调用 API，仍受角色、对象归属、状态、时段和库存校验约束。

## 当前可用功能

- **动线式首页**：顶部固定导航、滚动渐入、横向流动字带及“选目标 → 选器材 → 学用法”体验区，连接运动助手、器材预约与活动详情；支持中英、手机布局和减少动态效果设置。

- **运动助手与 K 教练**：本地规则与精选指南，根据目标、经验、时间推荐系统中的开放活动和在役器材，提供准备、使用步骤与注意事项。侧边虚构教练通过讲解气泡展示训练安排；支持中英切换，无需 API 密钥。推荐不会自动报名或占用器材，提交预约时仍检查实际时段。它不提供自由对话或医疗诊断，也不代表真人教练或专业认证。
- **柔和交互**：按钮按压回弹、运动助手圆角浮层选择、页面定向轻滑与淡入；支持键盘操作和减少动态效果。

- 账号注册、登录、退出、教学密码重置，角色授权及责任移交。
- 活动草稿、提交、审核、报名、24小时取消限制、名单导出、签到与完成确认。
- 逐件装备登记审核、批量原子预约、独立或关联预约、线下借出与归还验收。
- 关联取消、时段冲突、装备维修与逾期风险提示、定时状态推进。
- 违规核定、30天滚动统计与限制、7天内申诉、持久化通知、操作审计和周月统计。

## 验证

```powershell
python -m unittest discover -s tests -v
python -m compileall -q src
node --check src/views/app.js
node --check src/views/i18n.js
```

后两项分别检查 Python 和 JavaScript 语法；Node.js 仅用于开发检查，不是运行依赖。课程所需的性能压测、长时间稳定性与恢复演练应按 [验收记录](docs/acceptance.md) 补齐，不能仅凭功能测试认定达标。

本版本面向本机课程演示。公网部署需要正式 HTTP 容器 / 反向代理、HTTPS 和真实验证通道；不要直接向公网暴露标准库开发服务器。

最终课程验收待办见 [总验收 Issue #13](https://github.com/kaka1027/2026SDAA-Khan-Muscle/issues/13)，涵盖业务修复、MVC 边界、测试与报告。品牌更新为 K's Muscle；`paper/` 中保留原题目与 SRS，便于追踪课程需求。


## 本轮验收与运维补充

非教学首位管理员初始化：`python src/app.py --init-admin`，交互输入邮箱、姓名和隐藏密码，仅可创建一次。教学验证仍仅在本机 `--demo` 下开放，不代表真实短信或邮件已发送。

器材借取采用先选择器械、再选择取还时间，表单提供可用性检查并在提交时原子复核；下拉菜单统一iOS风格。领队可带理由撤销误签到、纠正时间，按活动/装备责任范围查看必要联系方式。停用账号不再拥有管理查询权限，归还责任不会因器材停用或人员降权丢失。

验收资料：[问题陈述](docs/problem-statement.md)、[课程报告](docs/course-report.md)、[Issues进度](docs/issue-progress.md)。真实四人成员与教师确认资料按用户要求标为待补，不虚构完成。

```powershell
python scripts/endurance.py --seconds 7200 --output .tmp/acceptance-new
python scripts/backup.py src/data/platform.sqlite3 backups/2026-12-12.sqlite3
```

耗时验收必须实际执行，脚本不足600秒不会判性能通过、不足7200秒不会判稳定性通过。运行数据库和备份不提交仓库；证据索引见docs/evidence。

全站采用首页一致的炭黑、深绿与荧光绿运动配色；iOS风格选择器覆盖器械借取与管理弹窗。补充双语完整业务验证：`node tests/browser-acceptance.cjs`。

登录页、右上角与弹窗标题栏的太阳/月亮按钮切换**黑夜 / 明亮**主题。偏好保存在浏览器，刷新和重新登录后保留；切换不清空表单。主题验证：`node tests/browser-theme.cjs`。

## 软件架构与设计课程作业

本项目围绕“户外健身活动与共享装备协同调度平台”展开。Lab 6 至 Lab 9 的最终提交版统一以《软件需求规格说明书》A v1.3 为准。

| 实验 | 当前提交文件 | 主要内容 |
| --- | --- | --- |
| Lab 6 | [PDF](output/lab6/Lab6_Project_Statement.pdf) · [Word](output/lab6/Lab6_Project_Statement.docx) · [Markdown](output/lab6/Lab6_Project_Statement.md) | 选题说明与问题陈述，包含项目背景、目标、范围边界与阶段交付 |
| Lab 7 | [PDF](output/lab7/Lab7_4plus1_Architecture.pdf) · [Word](output/lab7/Lab7_4plus1_Architecture.docx) · [Markdown](output/lab7/Lab7_4plus1_Architecture.md) | 4+1 架构设计，包含场景、逻辑、进程、开发与物理视图，附需求追踪 |
| Lab 8 | [PDF](output/lab8/Lab8_Software_Requirements.pdf) · [Word](output/lab8/Lab8_Software_Requirements.docx) · [Markdown](output/lab8/Lab8_Software_Requirements.md) | 软件需求规格说明书，包含手册规定的五章、项目参数、状态规则与 95 项编号需求 |
| Lab 9 | [PDF](output/lab9/Lab9_Database_Design.pdf) · [Word](output/lab9/Lab9_Database_Design.docx) · [Markdown](output/lab9/Lab9_Database_Design.md) | 集中式数据库设计，包含完整数据字典、总图与分域 ER 图 |
| Lab 11 | [PDF](output/lab11/Lab11_GUI_MVC_Implementation.pdf) · [Word](output/lab11/Lab11_GUI_MVC_Implementation.docx) · [Markdown](output/lab11/Lab11_GUI_MVC_Implementation.md) · [可运行系统 ZIP](output/lab11/Lab11_KsMuscle_Runnable.zip) | 图形界面与 MVC 实现报告，包含三类角色界面、SQLite 持久化、实跑复验及需求差异对照 |

Word 版可直接编辑正文与表格，报告中的图以图片呈现。Markdown 版在对应位置嵌入 PlantUML 代码，Lab 11 的实跑界面截图使用相对路径引用。

各 `output/labN/` 目录顶层只放当前要交的最终文件；可编辑源文件、历史备份、构建和校验脚本都收在对应实验的 `archive/` 里。课程手册、课件和组员原始交付件分别保存在本机的 `Labs/`、`slides/` 和 `materials/`。

相关入口：[Lab 8 编号需求源](output/lab8/archive/submission_20261212/submission_source.md) · [整合前的 SRS 说明](output/lab8/archive/submission_20261212/README_before_submission.md)
