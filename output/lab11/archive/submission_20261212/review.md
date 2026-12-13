# Lab 11 交付核查

交付包依据 GitHub 提交 `1b16ea7909146366c5d60dfb3e50d98ca5f84db5`。仓库原件位于 `upstream/`。打包时以 `git archive` 取得已跟踪文件，并加入中文快速启动说明和 Windows 启动入口。包内源代码与该提交逐文件核对。最初的本机实现草稿保存在 `app/`。

## 核查记录

- `qa/unittest.log` 保存 22 项自动化测试结果。Python 语法与两份 JavaScript 文件的语法检查通过。
- `upstream/.tmp/browser-smoke-retry.log` 保存仓库的 Edge 浏览器测试结果。
- `qa/bundle-validation.txt`、`qa/startup.log` 与 `qa/restart.log` 对应独立解压启动、三角色界面、取消联动和数据库重启验证。Windows 启动入口在带空格的解压路径中完成 Python 与启动脚本解析检查。
- `qa/report-page-*.png` 为提交报告渲染页。已核对排版、截图、分页及嵌入链接。

报告最后一页记录现有代码针对 Lab 8 A v1.3 及 Lab 9 逻辑数据模型的差异，以及尚待实测的性能、稳定性和恢复验收。
