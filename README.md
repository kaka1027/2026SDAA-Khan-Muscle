# 山野同行 · 户外健身活动与共享装备协同调度平台

依据 `paper/` 中 SRS V1.1 与课程要求构建的 **MVC Web 系统**。后端采用 Python 标准库和 SQLite，前端采用 HTML / CSS / JavaScript；运行无需安装第三方依赖。

## 启动

需要 Python 3.11 或更高版本，在项目根目录执行：

```powershell
python src/app.py --demo
```

浏览器访问 **http://127.0.0.1:8000**。首次启动创建数据库、三个虚构教学账号、活动和装备样例，后续启动保留数据。`Ctrl+C` 停止服务。

登录页及登录后顶部提供 **EN / 中文** 切换，语言偏好保存在当前浏览器。界面、表单、状态和业务错误支持双语；活动内容、姓名与人工处理说明保留原文，切换不会清空已填写的表单。业务时区始终为北京时间（UTC+8）。

| 角色 | 账号 | 密码 |
| --- | --- | --- |
| 普通用户 | user@example.test | TrailDemo2026! |
| 活动领队 | leader@example.test | TrailDemo2026! |
| 公司管理员 | admin@example.test | TrailDemo2026! |

`--demo` 只允许监听本机，并启用教学密码重置通道。它不发送真实邮件或短信。首次建库后可在界面注册更多普通用户，由管理员授予领队身份。

## MVC 目录

```text
src/
  app.py                    组装数据库、模型、控制器和定时任务
  models/
    database.py             表结构、SQLite 连接与事务
    platform.py             权限、业务规则、状态机、查询与通知发件箱
  controllers/
    http.py                 HTTP 路由、认证、CSRF、限速、响应与错误映射
  views/
    index.html              页面骨架
    app.js                  界面、表单及 JSON API 调用
    style.css               响应式布局与视觉样式
  data/                     本地数据库，运行时生成，不提交 Git
tests/
  test_platform.py          业务与 HTTP 验收测试
docs/
  architecture.md           MVC、4+1 视图、数据模型与设计依据
  api.md                    接口及请求示例
  acceptance.md             需求追踪、测试说明与验收差异
  operations.md             操作、部署与备份恢复指南
```

**Model 执行所有业务约束；Controller 不实现调度规则；View 不接触数据库。** 即使绕过页面直接调用 API，仍受角色、对象归属、状态、时段和库存校验约束。

## 当前可用功能

- **动线式首页**：顶部固定导航、滚动渐入、横向流动字带及“选目标 → 选器材 → 学用法”体验区，连接运动助手、器材预约与活动详情；支持中英、手机布局和减少动态效果设置。

- **运动助手**：本地规则与精选指南，根据目标、经验、时间推荐系统中的开放活动和在役器材，提供准备、使用步骤与注意事项；支持中英切换，无需API密钥。推荐不会自动报名或占用器材，提交预约时仍检查实际时段。它不提供自由对话或医疗诊断。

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
```

后两项分别检查 Python 和 JavaScript 语法；Node.js 仅用于开发检查，不是运行依赖。课程所需的性能压测、长时间稳定性与恢复演练应按 [验收记录](docs/acceptance.md) 补齐，不能仅凭功能测试认定达标。

本版本面向本机课程演示。公网部署需要正式 HTTP 容器 / 反向代理、HTTPS 和真实验证通道；不要直接向公网暴露标准库开发服务器。
