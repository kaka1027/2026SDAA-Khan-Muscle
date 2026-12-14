# 四页 UI 改版验收

依据 SRS_draft_v1 验证角色工作台、审计与业务统计、消息与信用。改版前后使用相同的虚构活动、交接、审核、审计和信用记录。测试使用临时 SQLite 数据库，浏览器和服务端均固定在北京时间 2026 年 12 月 16 日 14:00。

## 前后对比

| 页面 | 首屏任务与交互 | 桌面 1440 × 1000 | 手机 360 × 820 | 手机交互截图 |
| --- | --- | --- | --- | --- |
| 领队工作台 | 从待交接队列选择一件器材，查看预约、借出、交回和验收进度，再办理当前步骤。可筛选逾期、未来 24 小时应还和已结束记录。 | [改版前](leader-desktop-before.png) · [改版后](leader-desktop-after.png) | [改版前](leader-mobile-before.png) · [改版后](leader-mobile-after.png) | [登记实物交回](leader-mobile-handover.png) |
| 管理控制台 | 默认进入待审核。选中装备资料后，同屏对照当前生效值和待审核值。业务异常、人员权限、调度移交各有入口。 | [改版前](admin-desktop-before.png) · [改版后](admin-desktop-after.png) | [改版前](admin-mobile-before.png) · [改版后](admin-mobile-after.png) | [交接地点变更](admin-mobile-review.png) |
| 审计与统计 | 默认显示本周统计，用横条对照成功报名总数和其中已取消的数量。切到操作审计后，可按条件查询并展开已经记录的变更。 | [改版前](audit-desktop-before.png) · [改版后](audit-desktop-after.png) | [改版前](audit-mobile-before.png) · [改版后](audit-mobile-after.png) | [操作详情](audit-mobile-event.png) |
| 消息与信用 | 优先阅读重要未读通知，沿通知入口定位本人信用记录。信用页首先展示生效限制和时间，其次展示违规和申诉。 | [改版前](messages-desktop-before.png) · [改版后](messages-desktop-after.png) | [改版前](messages-mobile-before.png) · [改版后](messages-mobile-after.png) | [限制与申诉记录](messages-mobile-credit.png) |

## 验证

| SRS 范围 | 关键结果 |
| --- | --- |
| FR-09、FR-10、FR-29 | 逾期单进入交回登记，已交回单进入验收。历史、逾期筛选和手机返回焦点通过。原有借还专项覆盖取用边界、待验收、迟还、时间更正及报损。 |
| FR-04、FR-07、FR-29 | 装备审核样本只显示一个更改的交接地点，保留原审核弹窗。活动审核和管理权限的回归路径通过。 |
| FR-18、FR-19 | 周统计显示 4 次成功报名，其中 2 次已取消。自然月以北京时间划界。审计覆盖查询空结果、清除筛选、100 条分页和键盘展开。 |
| FR-16、FR-17、FR-28 | 重要未读通知排在前面。进入收件箱、打开消息和定位信用记录均保留首次阅读状态。自动化确认标记通知已读后也保持该状态，明确打开完整违规详情后，截止时间恰好为服务器记录的首次阅读时间加 7 天。 |

使用 Windows 上的 Microsoft Edge 无头浏览器。360 和 1440 像素使用中文深色，768 像素使用英文浅色，另由主题脚本覆盖语言、主题、触控和减少动态效果。截图为演示状态，真机和其他浏览器未纳入本轮。

```powershell
python -B -m unittest discover -s tests -q
node tests/browser-smoke.cjs
node tests/browser-theme.cjs
node tests/browser-acceptance.cjs
node tests/browser-loans.cjs
node tests/browser-operations.cjs
```

如需重拍同一组前后截图，可用以下命令提取改版前的 `23cca0b`，并将生成结果写入临时目录。

```powershell
git archive --format=zip --output=.tmp/operations-before.zip 23cca0b src
Expand-Archive -LiteralPath .tmp/operations-before.zip -DestinationPath .tmp/operations-before
node tests/browser-operations.cjs .tmp/operations-before .tmp/operations-comparison
```

工作台和消息详情沿用本地 GSAP 与 Flip 3.15.1。统计页按需加载本地 Chart.js 4.6.3，内含 @kurkle/color 0.6.6。审计变更对照取自记录中确有的前后值，其余记录展示已有摘要。 [GSAP Standard License](https://gsap.com/standard-license/) · [Chart.js 固定版本](https://www.npmjs.com/package/chart.js/v/4.6.3) · [Chart.js 与内嵌依赖许可](../../../src/views/vendor/chart.LICENSE.txt)
