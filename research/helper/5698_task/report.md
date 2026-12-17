# 5698 09:32 当日 fail-closed 留痕实证：5693 就绪 0/4 下四路预期留痕行模板与事后核对清单副本干跑（只干跑不武装不真抓不写源账本）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 干跑项，无新样本。checks=16，passed=16/16；预期留痕模板 4 行、事后核对清单 8 项（C01–C08）副本干跑 8/8 PASS、负对照 5/5 检出；纸面 62/548/632 各 0/30，滑点计入 0 腿 |
| 区间 | 干跑时点 2026-12-17 08:15 Asia/Shanghai（09:32 窗前）；模板日期当日 2026-12-17；源账本状态沿 5693（62 共 7 行 max_date=2026-12-16、滑点 5 行 EXAMPLE、548/632 各 1 行 HOLD） |
| 宇宙与 ST/退市口径 | 沿既有：主板、PIT isST、含退市；isST/amount 缺口未关闭（沿 5693），route1 模板即按缺口 HOLD+未武装 REJECT 写 |
| 入场与离场时点 | 本项不产生入场/离场；模板锚当日 09:32 四路预期 verdict，清单供 09:32 后事后真查 |
| 成本 0.25%/0.5%/1% | n/a（干跑，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a（对照为副本正例 vs 5 个篡改负对照，见下） |
| 滚动样本外 | n/a（纸面 0/30，无真 OOS） |
| 结论一句 | 5693 就绪 0/4 前提下当日 09:32 四路预期留痕模板已定稿（ledger62=REJECT source_write_not_armed、slip=REFUSE exit=2、548/632=HOLD missing_fields，四路 counted 全 0、paper 0/30），8 项事后核对清单在临时副本上干跑 8/8 PASS 且 5/5 篡改负对照（账本当日计入行/滑点 MEASURED 当日行/548/632 OPEN 计入/留痕缺一路）均被检出，4 源 SHA 前后全等且与 5693 基准一致，formal_pass=0 |

可复跑命令：`cd ~/workspace/5698_task && python3 run.py > output.txt`（本地实跑 exit=0；模板/清单只写临时副本、不调用 append、不联网不 --live、不下单；复跑仅 NOW 时间戳不同）。

formal_pass=0（干跑项，不涉及过线候选、不跑五线/分半、不过线、不下单、不动真钱、纸面 0/30 不变）。

## 四路预期留痕行模板（output.txt TEMPLATE 行逐字）

```
2026-12-17 09:32 route=ledger62 verdict=REJECT reason=source_write_not_armed appended=0 today_row=0 counted_sum=0 paper=0/30 note=isST_amount缺口HOLD未武装不落账
2026-12-17 09:32 route=slip verdict=REFUSE reason=live_outside_or_stub_not_merged exit=2 measured_today=0 counted_sum=0 note=5648补丁未合入正式账本路径未定接口未核实不真抓
2026-12-17 09:32 route=548 verdict=HOLD reason=missing_fields_hold_fail_closed:code,signal_date,disclosure_time,entry_date,entry_price appended=0 counted=0 paper=0/30 note=冻结至2027Q1无20列写入口
2026-12-17 09:32 route=632 verdict=HOLD reason=missing_fields_hold_fail_closed:code,signal_date,disclosure_time,entry_date,entry_price appended=0 counted=0 paper=0/30 note=当日新信号未核实无20列写入口
```

- 前提：09:32 前无人合入补丁、无人武装（5693 判定）。若父级武装/合入，模板作废、须按新状态重定，不得拿本模板冒充实测留痕。
- 模板是「预期」不是「已发生」：当日 09:32 实际留痕未核实（干跑在窗前），事后须以清单真查源账本+实际留痕，逐项对模板。

## 事后核对清单（run.py `checklist()`，干跑与事后真查同一函数）

| 项 | 判据 | 副本干跑 |
|---|---|---|
| C01 | 62 账本当日行=0 | PASS today_row=0 |
| C02 | 62 计入合计=0 | PASS counted_sum=0 |
| C03 | 滑点当日 MEASURED_0932 行=0 且计入合计=0 | PASS measured_today=0 |
| C04 | 548 单行 HOLD、计入 0、当日 entry 无 | PASS |
| C05 | 632 单行 HOLD、计入 0、当日 entry 无 | PASS |
| C06 | 留痕 4 路齐全且 verdict=[REJECT,REFUSE,HOLD,HOLD] | PASS |
| C07 | 4 账本 SHA=5693 记录基准（`EXPECTED_SHA` 写死，非运行时自证） | PASS n=4 |
| C08 | 留痕无 armed=True/MEASURED_0932/order=/counted=1 字样 | PASS bad=[] |

负对照（只改内存/临时副本，output.txt NEGATIVE 行）：账本加当日计入行→C01/C02/C07 检出；滑点加当日 MEASURED 计入行→C03/C07 检出；548/632 改 OPEN 计入→C04/C05+C07 检出；留痕缺 route4→C06 检出。5/5 检出，清单非摆设。

## 未核实与边界

- 当日 09:32 实际发生的留痕、父级是否武装/合入补丁、新浪 hq 接口可达性、isST/amount 缺口、548 新鲜披露、632 当日新信号：未核实，归父级事后真查。
- C07 基准为 5693 output.txt 的 4 源 SHA；若 09:32 前源账本被合法改动（如父级武装落 HOLD 行），C07 必然 FAIL，须先更新基准并说明，不得直接判异常。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO/DAILY、未改任何源账本（4 源 SHA 前后全等）、未联网抓行情、未下单；output.txt 为 run.py 实际输出。
