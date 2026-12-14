# 2832 补数验收器与2827模板联调（2026-12-14，只写本地、不推仓库）

## 结论先行
**联调一致：2824验收器对2827空模板目录实跑0/6（exit1）、空模板改名为验收器期望文件名后实跑仍0/6（exit1，模板内容本身fail-closed）、合成全覆盖夹具6/6（exit0）；合成非真实补数、测后已删、不入交付数据，真实补数仍未到位、BLOCKED维持、formal_pass=0。**

## 方法（run.py可复跑，约42秒）
```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-2207-1214/work/out/2832_验收联调 && python3 run.py > output.txt 2>&1
# exit0=联调预期全中(A 0/6、B 0/6、C 6/6)；exit1=任一预期不符(fail-closed)
```
依据：2824验收器 `~/workspace/helper2821_2825/2824_isST验收器/run.py`（--supp-dir期望 `ext_fields.csv`+`provenance.json`）；2827模板 `~/workspace/goals/goal-4/hidden_files/helper-2157-1214/work/out/2827_补数落盘规范/`（`ext_fields_template.csv`+`provenance_template.json`）。只读本地、不联网。

- 静态一致性：模板12列与2824约定逐列一致、数据行0；provenance 6键一致、funnel={}、sources=[]、两承诺false。**落盘注意：模板文件名带`_template`后缀，补数落盘须改名为`ext_fields.csv`/`provenance.json`，否则验收器按MISSING判（A路即此情形，仍0/6、不误放行）。**
- A 空模板目录原样：`--supp-dir`直指2827目录，ext_fields/provenance均MISSING。
- B 空模板改名：模板复制到临时目录改名为期望文件名后实跑，supp_rows=0、provenance六子项全False。
- C 合成全覆盖夹具：临时目录生成、测后删除、绝不入交付目录（output.txt `temp_dirs_deleted=1 no_fixture_in_delivery_dir=1`）。**合成非真实补数**：延段12766行（2026-12-09/10各3192、12-11/14各3191，键取合并csv延段行）；isST抄2026-12-08锚点值（无锚点填0，changed_vs_anchor=0）、cf=close_bs=合并csv延段close、amount=close×volume占位、turnover=0.01常数占位；逐行source与provenance均标注`SYNTHETIC_FIXTURE_NOT_REAL_2832`。只验2824 PASS路径与2827字段/键可被验收器完整消费，不代表isST/amount/turnover/cf/close_bs真实口径已补。

## 实测（output.txt）
| 路 | items_pass | exit | 关键证据 |
|---|---|---|---|
| A 空模板目录原样 | 0/6 | 1 | supp_ext_fields=MISSING、provenance=MISSING；ITEM1 isST_valid=0、ITEM2 amount/turnover_missing=12766、ITEM3 cf_valid=0（锚点C/close_bs n=3192、\|r-1\|<0.001占比1.0）、ITEM4 valid=0、ITEM5宇宙不可构建、ITEM6 FAIL |
| B 空模板改名 | 0/6 | 1 | supp_ext_fields=OK但supp_rows=0；provenance六子项全False；其余同A |
| C 合成全覆盖 | 6/6 | 0 | isST_valid/with_source=12766（合成isST1=554）、amount/turnover_valid=12766缺失0、cf_valid=12766、valid=12766（computable=12765、no_prev_cf=1、bad_\|R\|>0.25=0）、close_bs_valid=12766、合成合格宇宙2823/2834/2834/2844只/日、provenance六子项全True |

判定：三路与预期（0/6、0/6、6/6）全中，2827模板与2824验收器字段/键/文件名约定联调一致；空模板不会误放行、全覆盖格式可被完整验收。C路acceptance=PASS仅为合成夹具的格式/逻辑验证，**不解除BLOCKED、不转正式、formal_pass=0**；真实补数到位后仍须按2827规范落盘（改名）再跑2824一键判定，且源口径真伪靠逐行source+provenance入账把关（未核实）。

## P2固定表（联调，无新回测）
| 项目 | 数值 |
|---|---|
| 样本数 | 延段4交易日12766行；trials=0新回测 |
| 区间 | 锚点2026-12-08；延段2026-12-09..2026-12-14 |
| 宇宙与ST口径 | 主板延段行键；合成isST抄锚点（非PIT真实延段isST，未核实） |
| 入场/离场/成本/终值/回撤/两段/逐年/t/对照/滚动OOS | 不适用（验收联调）；formal_pass=0 |
| 结论一句（供TODO打勾） | 2832 ✅ 2824验收器×2827模板联调一致：空模板0/6（原样与改名均exit1）、合成全覆盖6/6（合成非真实补数、测后删），BLOCKED维持、formal_pass=0 |

未核实：真实补数源口径、turnover单位、延段除权除息、延段PIT isST变更。纸面only，不动真钱、不下单、不联网；只写本地，未推仓库、未改HELPER_TODO。
