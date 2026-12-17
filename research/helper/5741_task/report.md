# 5741 632补后模板采纳前验收实证：5736补后模板对5711差异/回滚/采纳条件机检，只验收不dispatch不回填

| 项 | 内容 |
|---|---|
| 结论一句 | 5736补后模板对5711差异6/6逐项可核、回滚往返可逆、A1–A5 GO，但A6残项未清零未显式接受，采纳替换5711模板=NO-GO、空白13/13 pending下dispatch=NO-GO，只验收未dispatch未回填，formal_pass=0 |
| 样本/区间 | 验收项不新增回测样本；沿5711/5736回填窗2026-12-01~07、线上基准16,389行（5671时点值）、核查日2026-12-17；632纸面HOLD 0/30，独立周n/a，成本/终值/回撤/两段/逐年/t/OOS均n/a（无新样本） |
| 来源（实读） | PAT get-file status 200拉取5736/5711/5721/5726/5716 report.md及5736/5711 run.py/output.txt；5736=4850/18609/10569字节、5711=5555/25559/9667字节，sha256见output.txt FILE行；双rerun exit=0、输出与仓库output.txt逐字节全等（cmp） |
| 差异清单（5736对5711） | R01 add_field P01 +asset_id/updated_at；R02 add_row新增P13 pre门（基准变先更新E06/E08/E10）+P03 deps改P01+P02+P13，子字段+5；R03 add_field P02 +crawl_ann_queued/backfill_ann_queued/queue_checked_at；R04 add_field P03 +fresh_baseline_rows/fresh_keyset_hash/anchor_at；R05 add_field P11 +pre_approver/approval_path/approval_defined_at；R06 add_field P11 +ann202611处置批准三字段、trace 13→16。合计行12→13、子字段59→78（+19）、残差6→0；标记token在5711 FIXED段全0、5736全>0；5711标记12/12保留（5736 C06，无回归） |
| 回滚路径 | 字节级：恢复5711三文件（report 93337ed4…/run a540c036…/output 5db62d72…）即回滚，再应用5736三文件（8d5ba501…/88209563…/71e894e8…）即前进，三hash全异可核；抽象态逆序回滚6项==5711基线态hash全等且残差6恢复（非假回滚），再应用==5736态，往返可逆（C08–C11）。反向操作逐项：删P13并P03 deps退回P01+P02、删R01/R03/R04/R05/R06新增子字段、trace退回13 |
| 采纳判定 | **采纳GO/NO-GO=NO-GO**。A1差异6/6可核 GO、A2回滚可逆 GO、A3空白全pending GO、A4 retry=False且16643/「RB恢复11月」残留0 GO、A5 5736三文件字节落地可复跑 GO（对比5716时A5曾NO-GO、5721补核清零，本项5736同标准已清）；**A6未核实清零或显式接受 NO-GO**——5736明示A6-2 12-06「0~数行」上限（HYBRID）、A6-3北京19:00窗长（HYBRID）、A6-4线上当前行数/逐日表（EXEC，5726分类）仍未核实且A6清零0/4，无显式接受记录。转GO条件：A6逐项清零或逐项显式接受后重跑本验收（只清/只接受1/4仍NO-GO，C15） |
| dispatch判定 | NO-GO：空白补后副本13/13 pending（5736 C08）；采纳≠dispatch，模拟A6全接受采纳转GO时pending>0或执行时实际值缺失dispatch仍NO-GO（5726双闸，C16） |
| 机检计数 | 机检19/19（C01–C19）、负对照6/6单项回退逐一检出（output.txt）；5736原机检13/13、负对照6/6，5711原机检14/14、负对照12/12（原文） |
| 未核实 | A6-2/A6-3/A6-4本身未核实（清零0/4口径沿5736，A6-1状态本项未单独核实、不称清零）；补后模板未经执行时实证、无显式接受记录；仓库HEAD后续提交、线上当前行数/逐日表未核实 |
| formal_pass | formal_pass=0（验收项，不涉及过线候选，不跑五线/分半，不报过线；632 HOLD 0/30） |
| 边界 | 只新增5741_task三文件；只验收，未dispatch、未回填、未改已有文件/HELPER_TODO、未动真钱/未下单、未推秘密 |

可复跑：`cd research/helper/5741_task && python3 run.py > output.txt`（exit=0，不联网；fixture为2026-12-17实拉文件hash/大小/标记计数，来源注明于run.py头）。

## output摘要
```
DIFF R01..R06 (add_field×5 + add_row P13) +subfields=19 rows=12->13 trace=13->16
ADOPT_COND A1-A5=GO A6=NO-GO
A6_RESIDUAL A6-2/A6-3/A6-4 unverified cleared=0 accepted=0
SUMMARY checks=19 pass=19 fail=0 diff=6/6 neg=6/6 rows=12->13 subfields=59->78 trace=13->16 pending=13/13 A1-A5=GO A6=NO-GO adoption=NO-GO dispatch=NO-GO formal_pass=0
```
