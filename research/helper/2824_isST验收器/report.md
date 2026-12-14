# 2824 isST六项验收器脚本化（2026-12-14 晚，只写本地、不推GitHub、不改TODO）

## 结论先行

**2816 六项解除条件已做成 fail-closed 验收脚本 `run.py`；当前数据自检六项全 FAIL（items_pass=0/6，退出码 1），与 2816 实测一致（延段 12766 行 isST/amount/turnover 全 0），BLOCKED 维持、formal_pass=0；补数到位后按约定放文件一键判定，不伪造数据。**

## 用法

```bash
cd ~/workspace/helper2821_2825/2824_isST验收器 && python3 run.py > output.txt 2>&1
# 退出码: 0=六项全PASS(acceptance=PASS)  1=任一FAIL(总体FAIL, fail-closed)
# 补数目录可改: python3 run.py --supp-dir <dir>  或环境变量 ISST_SUPP_DIR
```

约 40 秒（合并 csv.gz 全扫）。只读本地、不联网；缺文件/损坏只记 FAIL 证据、不崩溃；无来源标注的值一律不算数。

检查对象（2816 所指路径）：面板 `~/workspace/18w-work/data/cache_full5_v2.npz`（C=qfq，Cf=C 前填，2742 冻结）、`~/workspace/18w-work/bs_aligned_v2.npz`（amt/close_bs/isST）、`~/workspace/18w-work/turn_aligned_v2.npz`（turn）、合并 `~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`、gap `~/workspace/data-3y/gap_sina.csv` 与 `gap_20261214.csv`。锚点日 2026-12-08，延段 = 合并 csv 中 >2026-12-08 的日期。

补数约定（二选一或并用，补数后一键判定）：

- A) 把延段字段填回合并 csv 延段行（amount/isST/turnover），且面板/bs/turn 延段同步延长（面板延段自带同源口径，视为有源）；
- B) 放补数文件到补数目录（默认 `~/workspace/data-3y/supplement/`）：`ext_fields.csv`（列 date,symbol,isST,isST_source,amount,amount_source,turnover,turnover_source,cf,cf_source,close_bs,close_bs_source，逐行源非空）+ `provenance.json`（键 funnel 非空 dict、sources、fetched_at、http_403_429_record、no_new_data_no_commit=true、blocked_rows_not_formal=true）。

## 六项口径（2816 原文）与脚本判定

1. isST：延段每个交易日对全部有行股（12-09/10 各 3192、12-11/14 各 3191）给出 PIT isST + isST_source（来源与时点入账），覆盖率打印漏斗，未知不填 False；与 12-08 isST_true=140 的逐只变更有据（戴帽/摘帽事件）。脚本：延段每行 isST∈{0,1} 且 isST_source 非空（或 bs 面板延段），打印 isST1、与锚点变更数及其中有源数，变更须全部有源。
2. amount/turnover：同口径（amount 元、turn 原单位）全覆盖，缺失逐只计数，不用涨停池/资金流/板块口径冒充全市场日线。脚本：每行 amount/turnover 有限非负且 amount_source/turnover_source 非空（或 bs/turn 面板延段），打印缺失计数；口径真伪靠源标注+第 6 项入账把关，脚本不替源背书。
3. Cf：qfq C 延段值，或复权因子链 + 除权除息清单可复算 Cf；与 12-08 锚点（C/close_bs=1.0000，n=3192）连续性抽检通过并打印。脚本：每行 cf>0 且 cf_source 非空（或面板 C 延段），且锚点 C/close_bs 中 |r−1|<0.001 占比 =1.0。
4. valid：按冻结定义由 Cf 重算，|R|>0.25 剔除数打印（对照 2807：全期跳变 8 次/6 股）。脚本：valid=finite(C)&~bad、bad=|R|>0.25（2742 冻结；无前值 R=NaN 时 bad=False），Cf 不齐则不可判 FAIL，打印 computable/no_prev/bad/valid 计数。
5. close_bs 延段齐备（供 CAP_new），或新浪 close 与 close_bs 同口径逐值对照抽检通过；合格宇宙（valid & 非 ST & Cf≥3 & CAP 有限>0）可构建且 ≥30 只（2743）。脚本：每行 close_bs>0 且 close_bs_source 非空（或 bs 面板延段；新浪对照须在 close_bs_source 注明），前置 1/3/4 全过后按 CAP_new=close_bs[s−1]×liqaShare（fin_bs PIT 前填）逐日构建宇宙，每日 ≥30 才 PASS。
6. 过程：漏斗逐阶段计数、来源/抓取时点入账、403/429 停手并记录、无新数据不提交；已 BLOCKED 行永不转正式，解除后自次一信号日起按冻结口径记候选（沿 2814）。脚本：provenance.json 六键齐全且两项承诺为 true 才 PASS，缺失即 FAIL。

任一 FAIL 总体 FAIL（fail-closed）；验收 PASS ≠ 策略过线，formal_pass 恒 0。

## 当前数据自检（output.txt，预期全 FAIL，实测全 FAIL）

| 项 | 结果 | 证据计数 |
|---|---|---|
| 延段 | 2026-12-09/10/11/14，3192/3192/3191/3191 行，total_rows=12766 | 面板/bs/turn 末日均 2026-12-08；gap 两文件无 isST/amount/turnover 列 |
| ITEM1 isST | FAIL | isST_valid=0、isST_with_source=0、anchor_isST1=140 |
| ITEM2 amount_turnover | FAIL | amount_valid=0、amount_missing=12766、turnover_valid=0、turnover_missing=12766 |
| ITEM3 Cf | FAIL | cf_valid=0、cf_with_source=0；锚点 anchor_C_over_close_bs_n=3192、anchor_share_\|r-1\|<0.001=1.0（锚点本身连续，缺的是延段 Cf） |
| ITEM4 valid | FAIL | cf_chain_computable=0、valid=0（Cf 不齐不可判） |
| ITEM5 close_bs_universe | FAIL | close_bs_valid=0、合格宇宙不可构建 |
| ITEM6 process | FAIL | provenance_json=MISSING（~/workspace/data-3y/supplement/provenance.json 不存在） |
| OVERALL | FAIL | items_pass=0/6、fail_closed=1、acceptance=FAIL、formal_pass=0、退出码 1 |

脚本逻辑冒烟测（合成补数，仅验 PASS 路径、测后已删、不入交付数据、不代表真实补数）：/tmp 合成 ext_fields.csv+provenance.json 全覆盖时六项全 PASS、退出码 0（合格宇宙 2906/2917/2916/2927 只/日，no_prev_cf=1）；真实数据复跑仍全 FAIL，output.txt 为真实自检结果。

## P2 固定表（验收器脚本化，无新回测）

| 项目 | 数值 |
|---|---|
| 样本数 | 延段 4 交易日、12766 行；trials=0 新回测 |
| 区间 | 面板/isST/amt/turn 止 2026-12-08；OHLCV 延段 12-09..12-14 |
| 宇宙与 ST 口径 | 主板 3446、PIT isST 止 12-08，未知不填 False；退市覆盖未核实 |
| 入场/离场/成本/终值/回撤/两段/逐年/t/对照/滚动 OOS | 不适用（验收器）；formal_pass=0 |
| 结论一句（供 TODO 打勾） | 2824 ✅ isST六项验收器脚本化完成，当前数据自检六项全FAIL（12766行全0、provenance缺失）与2816一致，补数后一键判定，fail-closed维持，formal_pass=0 |

未核实：补数源本身的口径真伪（脚本只验覆盖+源标注+过程入账，不替源背书）、turnover 单位、延段除权除息事件。只写本地，未推仓库、未改 HELPER_TODO；纸面 only，不动真钱、不下单、不联网。
