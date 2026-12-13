# SRS 工作入口

当前使用 `final` 中的需求基线。A 已于 2026-11-13 更新为 v1.1，完成六项修订与逐条复评；[A 版复评报告](final/a/review_v1.1.md)含十维评分及 41 项检查。成员真实资料由团队补填，本轮不计分。优先级 P0、P1 均属于系统范围；本次课程交付 SRS、图和数据库设计。

| 版本 | Word 交付 | 决策及理由 | 可编辑正文 |
|---|---|---|---|
| A | [A 版 SRS](final/a/Lab8_SRS_a_baseline.docx) | [A 版决策记录](final/a/decisions_resolved.md) | [A 版正文](source/a/content.md) |
| B | [B 版 SRS](final/b/Lab8_SRS_b_baseline.docx) | [B 版决策记录](final/b/decisions_resolved.md) | [B 版正文](source/b/content.md) |
| S | [S 版 SRS](final/s/Lab8_SRS_s_baseline.docx) | [S 版决策记录](final/s/decisions_resolved.md) | [S 版正文](source/s/content.md) |

[基线使用说明](final/基线决策说明.md) 说明了三版的适用边界。各版本规则独立，图和数据库设计应引用同一版，避免交叉拼接。

| 目录 | 用途 |
|---|---|
| `final/` | 当前 Word 交付及已落实决策 |
| `source/` | 每版正文 `content.md` 与构建脚本 `build.ps1` |
| `archive/01_optimized/` | 第一轮优化稿及当时的工作资料 |
| `archive/02_revised/` | 第二轮修订稿、论证与原待决清单 |
| `archive/03_a_baseline_before_review/` | 本轮修改前的 A 原基线、源文与构建脚本 |
| `internal/` | 渲染图片、检查记录、历史生成脚本及移动清单 |

编辑时修改对应 `source/<版本>/content.md`，再运行同目录 `build.ps1` 更新 `final` 中的 Word。重新生成后仍须进行版式检查。历史脚本仅供追溯，当前构建入口只有 `source` 下的三份脚本。

原始输入保存在 [materials/srs_originals](../../materials/srs_originals/)。旧的 `revision_a/decision_brief.md` 已移至 [A 版历史决策简表](archive/02_revised/a/decision_brief.md)；其建议已落实，日常应查看上表中的当前决策记录。
