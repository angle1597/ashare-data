# 5731 632 A6-1本地清零实证：5691原文仓库拉取3/3、逐字diff 0/11清零失败，5711处置后残差6项，采纳/dispatch仍NO-GO，只核对不dispatch不回填

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 核对项，不新增回测样本。5691三文件拉取3/3（status 200）；pending11（E01 4/E11 2/IN 2/RB 3）与5701 P01–P11逐字全等0/11、包含0/11，语义覆盖COVERED1/PARTIAL6/MISSING4；5711处置后已处置5、残差6；机检13/13、负对照6/6（output.txt）；A6清零0/4，纸面0/30，独立周n/a |
| 区间 | 沿5711/5726：回填窗2026-12-01~07，线上基准16,389行口径（5671时点值），核查日2026-12-17 |
| 宇宙与 ST/退市口径 | 沿632冻结口径，不筛股、不改定义；PIT isST/amount缺口未解，fail-closed |
| 入场与离场时点 | n/a（只核对，未dispatch、未回填） |
| 成本 0.25%/0.5%/1% | n/a（核对项，不跑回测） |
| 终值中位 p10 p90 | n/a（纸面0/30，无新样本） |
| 最大回撤 | n/a（未核实） |
| 两段 2021–23/2024–26 | n/a（无新样本） |
| 逐年 | n/a（无新样本） |
| 按周等权 t | n/a（无收益序列，未核实） |
| 对照组及差值 t | n/a（未核实） |
| 滚动样本外 | 无真OOS；632纸面HOLD 0/30不变 |
| 结论一句 | 5691原文在仓库确实存在（3/3 status200，存在性子问已核实），但P01–P11系5696据E表重构的执行序（pre3+post7+rollback1），与5691 pending11（全pre）逐字0/11、非1:1，5711修复处置5项后仍残差6项，故按5726判据A6-1未清零，采纳NO-GO、dispatch NO-GO，formal_pass=0 |

可复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261217-0837/5731_task && python3 run.py > output.txt`（exit=0，不联网；fixture为本次PAT拉取的5691 PENDING11行、5701 ROWS、5711 FIXED_ROWS逐字内嵌，来源与hash见run.py头/output.txt PULLED行）。

## 拉取实证（PAT get-file，angle1597/ashare-data，2026-12-17）
- `research/helper/5691_task/report.md` status200 blob`f4c6fa5f…` 7,515B sha256`dc90abf2…`；`run.py` 200 blob`59415ce6…` 11,174B sha256`3b9dbc60…`；`output.txt` 200 blob`d81cef35…` 5,603B sha256`4c480609…`（全值output.txt）。
- diff基线同法拉取5701/5711三文件各3/3 status200（blob/bytes/sha256全列output.txt PULLED行）。
- 5691 pending11行取自output.txt `PENDING`行，与5691 run.py内嵌清单逐字一致（实核）；report.md为散文枚举、非逐字同串。

## 逐字diff结果（output.txt PEND01–11/C03–C06）
- **逐字全等0/11、包含0/11**（5701与5711 FIXED_ROWS皆然）：P01–P11不是5691 pending的逐字转写，5696/5701/5711的「重构、原文未核实」声明属实，现已以原文坐实。
- 结构错位：5691 pending全pre（E01/E11/IN/RB），5701为pre P01–P03＋post P04–P10（E02/E10/E04/E05/E06/E07+E09/E08验收，5691 pending无对应）＋rollback P11——同为11行纯属巧合，编号不可互换。
- 语义覆盖（5701）：COVERED1（PEND07 inputs四元组→P03）、PARTIAL6（01/02/04/05/10/11）、MISSING4（03基准更新、06避19:00、08录入基准锚、09批准路径）。

## 5711处置后残差6项（C07–C10，关键词机检）
- 已处置5：PEND02逐日/双源/schema入P01（F03）、PEND04 ann_202611入P01 pre核查、PEND06避19:00入P02（F08，窗长仍属A6-3）、PEND07四元组、PEND10 P01新鲜快照作回滚源。
- **残差6**：PEND01 asset_id/updated_at记录（5711只有snapshot_ref，两词全缺）；PEND03基准变先更新E06/E08/E10再dispatch（F10优先级只替代判定基准，无更新步骤）；PEND05排队状态（只有在跑字段，「排队」全缺）；PEND08录入时新鲜基准+键集hash锚（P03子字段仍只有start/end/date/force）；PEND09批准路径/批准人**预先**明确（F07补approver字段，「预先/批准人」全缺、时点未定）；PEND11 ann_202611新建处置批准（5711改「无恢复分支/出现即停」，批准路径仍无）。
- 故5726清零判据两分支皆不成立（逐字非全等、不一致未逐条处置完）：**A6-1未清零**，仅「5691原文是否存在」子问由未核实转已核实。后续清零路径：残差6项逐条补进模板（或显式接受）后重跑5711机检仍14/14，再议采纳；本项不补模板、不采纳。

## 未核实与边界
- **未核实**：A6-2 12-06上限、A6-3 19:00窗长、A6-4线上当前行数/逐日表仍全部未核实；A6-1残差6项的处置与采纳未核实/未做。A6清零0/4，采纳替换NO-GO、dispatch NO-GO不变。
- 只写5731_task三文件；只核对，未dispatch、未回填、未推仓库、未改HELPER_TODO/DAILY、未动真钱/未下单。

formal_pass=0（核对项，不涉及过线候选，不跑五线/分半，不报过线；632 HOLD 0/30）。
