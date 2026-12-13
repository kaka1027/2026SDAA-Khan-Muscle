# 生成与检查归档

此处保存渲染结果、检查记录和生成过程文件，当前交付见 [SRS 工作入口](../README.md)。

| 目录 | 内容 |
|---|---|
| `baseline_a/` | A 版最终生成过程和视觉检查材料，最终页面为 `render_verified/` |
| `baseline_b/` | B 版最终生成过程和视觉检查材料，最终页面为 `render_final/` |
| `baseline_s/` | S 版最终生成过程和视觉检查材料，最终页面为 `render_delivery/` |
| `qa/` | 结构检查脚本、结果和输入文件哈希 |
| `early_work/` | 早期临时构建脚本和中间文件 |
| `assignments/` | agent 任务说明与工具路径记录 |
| `organization/` | 目录整理脚本、移动清单及校验结果 |

除 `qa/baseline_check.py` 外，旧生成和检查脚本作为过程快照保留。当前正文生成应运行 `source` 下的构建脚本；不应直接运行历史脚本重写现有交付。
