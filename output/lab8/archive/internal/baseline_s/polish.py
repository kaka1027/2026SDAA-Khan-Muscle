from pathlib import Path
d=Path(r'D:\unSAD\output\srs\source\s')
p=d/'content.md'
s=p.read_text(encoding='utf-8-sig').replace('地图与短信为可选服务，不可用时按第 3.3 节降级','地图为可选服务，短信和邮件为账号验证依赖；失败按第 3.3 节处理').replace('超过应还时间仍未归还则为逾期未还','到达应还时间仍未归还则为逾期未还')
s=s.replace('FR-21 批量预约应全部成功或全部失败，每个实例形成可独立交接的明细。','FR-21 批量预约应全部成功或全部失败，同一批次重复选择同一实例应拒绝；每个实例形成可独立交接的明细。')
s=s.replace('违规记录状态为待核定、已生效、已撤销，不得物理删除。','违规记录状态为待核定、已生效、已撤销，业务操作不得物理删除，维护清理遵守附录 A。')
p.write_text(s,encoding='utf-8-sig')
p=d/'build.ps1'; s=p.read_text(encoding='utf-8-sig')
s=s.replace("  [void]$body.Append('<w:tbl><w:tblPr>","  if($rows[0][0] -eq '修正对象') { $widths=@(1700,4200,3738) }\n  [void]$body.Append('<w:tbl><w:tblPr>")
s=s.replace("[void]$body.Append('</w:tbl>')","[void]$body.Append('</w:tbl><w:p><w:pPr><w:spacing w:before=\"0\" w:after=\"0\" w:line=\"80\" w:lineRule=\"exact\"/></w:pPr></w:p>')")
p.write_text(s,encoding='utf-8-sig')
p=Path(r'D:\unSAD\output\srs\archive\02_revised\s\decision_brief.md')
s=p.read_text(encoding='utf-8-sig')
if not s.startswith('> 已落实'):
 p.write_text('> 已落实：用户已授权全部待决事项按推荐选择。最新有效规则见 [基线正文](../baseline_s/content.md)，完整记录见 [决策落实记录](../baseline_s/decisions_resolved.md)。下文保留为历史提案，不再代表待批准状态。\n\n'+s,encoding='utf-8-sig')
