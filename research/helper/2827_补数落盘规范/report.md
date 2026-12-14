# 2827 补数落盘规范（2026-12-14）

## 结论先行
**按2824约定写死补数落盘规范：`ext_fields_template.csv`（12列、逐行源非空）+`provenance_template.json`（6键、两承诺须true）；空模板经2824六项镜像校验0/6全FAIL（预期），补数方照此落盘后用2824验收器一键判定，formal_pass=0、fail-closed维持。**

## 字段规范（2824原文口径）
- ext_fields.csv列：date,symbol,isST,isST_source,amount,amount_source,turnover,turnover_source,cf,cf_source,close_bs,close_bs_source。isST∈{0,1}、未知不填False；amount单位元、turnover原单位（单位真伪未核实，靠源标注+过程入账）；cf>0（qfq延段或因子链可复算）；close_bs>0（新浪对照须在close_bs_source注明）；每行每字段_source非空，无源值不算数。
- provenance.json键：funnel（非空dict、逐阶段计数）、sources、fetched_at、http_403_429_record、no_new_data_no_commit=true、blocked_rows_not_formal=true。403/429停手记录、无新数据不提交；已BLOCKED行永不转正式。
- 落盘位置默认 `~/workspace/data-3y/supplement/`（2824）；或填回合并csv延段行+面板同步延长（二选一或并用）。
- 空模板自检（output.txt）：六项[False×6]、pass=0/6，与2824当前真实数据自检一致；模板本身不含任何补数值、不伪造数据。

## 未核实/纪律
补数源口径真伪、turnover单位、延段除权除息：未核实，脚本只验覆盖+源标注+过程。纸面only。
可复跑：`python3 run.py > output.txt 2>&1`
