# 软件架构与设计课程作业

按 Lab 管理产物。每个 `output/labN/` 顶层只放当前最终产物，其他文件全部放在该 Lab 的 `archive/` 下。

| 目录 | 内容 |
|---|---|
| [Labs](Labs/) | 课程实验手册 |
| [slides](slides/) | 课程课件 |
| [materials/reference_images](materials/reference_images/) | 共用参考图片 |
| [output/lab8](output/lab8/) | Lab 8 当前精简 SRS A v1.3 |
| [output/lab8/archive](output/lab8/archive/) | 原稿、其他版本、需求决策、评审、正文源文件、构建脚本、渲染及检查记录 |

Lab 8 当前两版 SRS（2026-11-19 A v1.3）：

两版均要求交付完整可运行系统及配套设计、测试与用户文档，区别仅为详细程度。精简版概括需求，Markdown 详细展开规则与验收场景。此前“精简版只要求交文档”的解释已纠正。

- **精简 SRS：[A v1.3 精简 SRS](output/lab8/Lab8_SRS_a_concise.docx)**，17 页。
- 详细 SRS：[同版本 Markdown 快照](output/lab8/archive/heading_alignment_20261119/SRS_draft.md)。维护原件为 `C:/Users/Valerie/Downloads/SRS_draft.md`，两者本轮内容完全相同；后续变更须同步快照和精简稿，不独立维护两套政策。
- 最新调整：[标题对齐与排版检查](output/lab8/archive/heading_alignment_20261119/review.md)。两版各 56 个标题按 Week_8_Lab.pdf 第 5 页采用英文原名并附中文说明，正文保留通俗表达；Word 仍为 17 页。
- 本轮重写与检查：[表达重写、规则及参数核对](output/lab8/archive/plain_language_20261119/rewrite_review.md)、[Word 逐页检查](output/lab8/archive/plain_language_20261119/visual_qa.md)。正文改用完整短句和明确的操作主体，详细稿增加解释和案例。
- 修改前分别备份：[精简 Word](output/lab8/archive/plain_language_20261119/before/Lab8_SRS_a_concise.docx)、[详细 Markdown](output/lab8/archive/plain_language_20261119/before/SRS_draft.md)。
- 精简稿维护源及构建入口：[content.md](output/lab8/archive/source/a_concise/content.md)、[build.ps1](output/lab8/archive/source/a_concise/build.ps1)。

历史资料与后续同步：

- 上一轮 A v1.2.1 的评审与决策：[精简稿问题及关闭记录](output/lab8/archive/alignment_20261119/concise_issues.md)、[Markdown 问题及关闭记录](output/lab8/archive/alignment_20261119/md_issues.md)、[当时的口径复查](output/lab8/archive/alignment_20261119/alignment_after.md)、[统一决策](output/lab8/archive/alignment_20261119/decisions.md)。这些是历史记录，本轮表达重写检查以上面的 A v1.3 报告为准。
- [旧 A v1.1 完整 SRS](output/lab8/archive/alignment_20261119/before/Lab8_SRS_a_baseline.docx) 已归档，不作为本轮 A v1.3 的当前依据；[早期修改前原件](output/lab8/archive/alignment_20261119/before/) 保留可追溯历史。
- 既有中英文 PlantUML 源文件已归档至 [before/diagrams](output/lab8/archive/alignment_20261119/before/diagrams/)，本轮未修订图内容，后续应按当前 A v1.3 同步。中文入口：[系统上下文图源](output/lab8/archive/alignment_20261119/before/diagrams/01_system_context_zh.puml)、[角色用例图源](output/lab8/archive/alignment_20261119/before/diagrams/02_role_use_cases_zh.puml)、[活动状态图源](output/lab8/archive/alignment_20261119/before/diagrams/03_activity_states_zh.puml)、[装备预约状态图源](output/lab8/archive/alignment_20261119/before/diagrams/04_equipment_reservation_states_zh.puml)。
- 这次通过的是两稿文本口径与 Word 排版复查；运行验证尚未执行，详细稿附录 D 为待执行验收场景。

后续 Lab 使用 `output/lab6/`、`output/lab7/`、`output/lab9/` 等同一结构，在开始该 Lab 时建立目录。不要再按 `srs`、`diagrams` 等产物类型建立输出顶层目录。

2026-11-14 按 Lab 重新整理，最终 Word 内容未改动，移动前的 465 个文件均核对保留。归档中的历史记录和脚本可能记载旧路径；当前文件位置以本说明为准。
