# 5736 632残差6补模板副本干跑：5731残差6逐条补字段模板副本与5711式机检复跑，只模板不dispatch不回填

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 模板干跑项，不新增回测样本。基线5711副本12行/子字段59/trace13，残差检出6/6（R01–R06）；补后副本13行（新增P13 pre门）/子字段78（+19）/trace16，残差0；机检13/13、负对照6/6（output.txt）；纸面0/30，独立周n/a |
| 区间 | 沿5711/5731：回填窗2026-12-01~07，线上基准16,389行口径（5671时点值），核查日2026-12-17 |
| 宇宙与 ST/退市口径 | 沿632冻结口径，不筛股、不改定义；PIT isST/amount缺口未解，fail-closed |
| 入场与离场时点 | n/a（只模板，未dispatch、未回填） |
| 成本 0.25%/0.5%/1% | n/a（模板项，不跑回测） |
| 终值中位 p10 p90 | n/a（纸面0/30，无新样本） |
| 最大回撤 | n/a（未核实） |
| 两段 2021–23/2024–26 | n/a（无新样本） |
| 逐年 | n/a（无新样本） |
| 按周等权 t | n/a（无收益序列，未核实） |
| 对照组及差值 t | n/a（未核实） |
| 滚动样本外 | 无真OOS；632纸面HOLD 0/30不变 |
| 结论一句 | 5731残差6（PEND01/03/05/08/09/11）逐条补进5711模板副本（基线残差6/6→补后0、13行/子字段78/trace16、5711标记12/12保留无回归、6个单项回退负对照仍逐一检出、空白副本全pending仍NO-GO）；只模板未采纳替换、未dispatch未回填，formal_pass=0 |

可复跑：`cd ~/workspace/5736_task && python3 run.py > output.txt`（exit=0，不联网；5711 FIXED_ROWS逐字内嵌为基线，来源hash见run.py头）。

## 来源（实读，PAT get-file status 200）
- `research/helper/5731_task/report.md` 4,851B sha256`8828b0f4…`、`output.txt` 5,213B sha256`6b792a58…`：残差6=PEND01/03/05/08/09/11，处置5项，A6清零0/4，采纳/dispatch NO-GO。
- `research/helper/5711_task/report.md` 5,555B sha256`93337ed4…`、`run.py` 25,559B sha256`a540c036…`、`output.txt` 9,667B sha256`5db62d72…`：12行/子字段59/trace13，机检14/14、负对照12/12。基线行由拉取的5711 run.py程序化逐字提取内嵌，非转述。

## 残差6逐条补字段（模板副本，output.txt FIXED2行逐行打印）
- R01 PEND01 asset_id/updated_at：P01 evidence/pass补「新asset_id+updated_at」，子字段+`asset_id,updated_at`。
- R02 PEND03 基准变先更新E06/E08/E10再dispatch：新增P13 pre行（deps=P01，source标注「5691 PEND03残差补行、非E覆盖」），子字段`baseline_changed,e06/e08/e10_baseline_updated_ref,baseline_update_completed_at`；P03 deps改为P01+P02+P13，未更新完不dispatch。
- R03 PEND05 排队状态：P02 evidence/pass补两workflow排队状态，子字段+`crawl_ann_queued,backfill_ann_queued,queue_checked_at`，trigger含排队即推迟。
- R04 PEND08 录入新鲜基准锚：P03子字段由四元组扩至+`fresh_baseline_rows,fresh_keyset_hash,anchor_at`，evidence/pass明示非5671时点值、须与P01重算一致。
- R05 PEND09 批准路径/批准人预先明确：P11 evidence/pass补dispatch前预先明确，子字段+`pre_approver,approval_path,approval_defined_at`。
- R06 PEND11 ann_202611新建处置批准：P11子字段+`ann202611_disposition_approver,ann202611_disposition_approval_ref,ann202611_disposition_action`，无处置批准即停；trace同步13→16。

## 机检复跑（C01–C13，13/13；output.txt）
- 基线复现：5711副本残差R01–R06全检出、关键词asset_id/updated_at/排队/新鲜/批准人/预先全缺，与5731 C08/C10一致。
- 补后：残差0、子字段59→78、5711标记12/12保留（19:00/ann_202611/approver/优先级:P01/无恢复分支等）、旧16643与「RB恢复11月」残留0、空白副本13/13 pending⇒dispatch NO-GO、合成填充（SYNTHETIC标记）仅模拟内校验通过、空asset_id子字段被拒、retry_allowed=True被拒。
- 负对照6/6：逐一回退单项补字段（删asset_id/updated_at、删P13、删排队子字段、P03退回四元组、删预先批准三字段、删ann202611处置三字段），对应R编号仍被检出——检出器非恒过。

## 未核实与边界
- **未核实**：A6-2 12-06上限、A6-3 19:00窗长、A6-4线上当前行数/逐日表仍全部未核实（沿5731）；残差6补模板未经执行时实证，是否采纳替换5711模板不在本项范围，采纳仍须另议（5731路径：补模板+机检后「再议采纳」），故A6清零仍0/4、采纳NO-GO、dispatch NO-GO不变。合成干跑填充不是执行证据。
- 只写5736_task三文件；只模板，未dispatch、未回填、未推仓库、未改HELPER_TODO/DAILY、未动真钱/未下单。

formal_pass=0（模板项，不涉及过线候选，不跑五线/分半，不报过线；632 HOLD 0/30）。
