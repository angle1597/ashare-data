# 1830 w取证落盘补丁清单：1825的11项内存字段+1项新增记录逐项给落盘位置/类型/开关草案，全☐待裁定、不实测、不报过线（2026-12-13）

## P2固定表（本项审计/清单类，无回测，相关格不适用/未核实，不编数字）

| 格 | 样本数（笔数/独立周数）与漏斗 | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列（flat终值中位） | 终值中位p10p90 | 最大回撤中位（最差种子） | 两段2021-23/2024-26 | 逐年 | 周t | 对照组差t及对照组 | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1830本项（落盘补丁清单） | 不适用（无回测、无新路径；清单12项=11内存+1新增） | 不适用 | 不适用（退市覆盖未核实） | 不适用（不改持仓期；sched_exit=entry+10为1825已核实定义） | 不适用/不适用/不适用 | **不适用/未核实** | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 未核实（未跑） | 12项草案全☐待裁定，见下表 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-1907/1830 && python3 run.py > output.txt 2>&1`（checks结果见output.txt；输入为1825/1820已核实定位转录于run.py，无引擎复跑）

来源：`research/helper/1825_任务/report.md` 与 `research/helper/1820_任务/report.md`，2026-12-13经PAT get-file拉取、status均200。1825结论：1820的20字段落盘逐笔0/20，1800引擎内存可定位11项、仅可派生6项、部分缺失2项、缺失须新增1项（dedup/skipped_flag+reason）。本项只对11+1=12项给落盘补丁草案；6项派生与2项部分缺失不在本项范围（其口径见1825，未核实部分不补编）。

口径：只编制清单、不改1800引擎、不复跑、不实测（不算P(w=0)/w分位）、不扫阈值、不立规则、不报过线（292门槛：未跑横截面代码末位奇偶分半验证，本项无候选、不得称过线候选）。试次：无新引擎路径、无参数搜索；此前累计试次未核实。下方落盘位置/类型/开关均为草案，全部☐待裁定，裁定前不得据此宣称已落盘或已实测。

## 补丁清单（12项，逐项☐待裁定；明细与机械checks见output.txt）

落盘文件草案共3个（未来实测项目录下 `dump/`，具体编号未定）：基线逐齿 `w_base_teeth.csv.gz`（第1–6项）、日历候选 `w_calendar.csv.gz`（第7–9项）、平移校验 `w_shift.csv.gz`（第10–12项，第12项备选独立 `w_skipped.csv.gz`，二选一待裁定）。开关草案三组、全部默认关：`--dump-w-base` / `--dump-w-calendar` / `--dump-w-shift`；开关关时须不改变引擎原有路径与随机数消耗（草案要求，未实测验证）。

| # | 字段 | 类别 | 内存定位（1825） | 落盘位置草案 | 类型草案 | 开关草案 | 裁定 |
|---|---|---|---|---|---|---|---|
| 1 | seed | 内存11 | 逐seed循环内存（具体行未核实） | w_base_teeth.csv.gz 同名列（与attempt_idx组成行键草案） | int16（0–29） | --dump-w-base（默认关） | ☐待裁定 |
| 2 | attempt_idx/date | 内存11 | att_days L131/L526；date由日历映射派生 | w_base_teeth.csv.gz attempt_idx,attempt_date | int32 / date(YYYY-MM-DD) | --dump-w-base（默认关） | ☐待裁定 |
| 3 | entry_idx/date | 内存11 | closed_detail=(ent,t,hold,r) L120，仅已平仓；nosub/期末未平仓对齐未核实 | w_base_teeth.csv.gz entry_idx,entry_date（无entry空值口径待裁定） | int32可空 / date可空 | --dump-w-base（默认关） | ☐待裁定 |
| 4 | sched_exit_idx | 内存11 | exd=ent+10=entry+10 L103（已核实，非attempt+10） | w_base_teeth.csv.gz 同名列（不另存date待裁定） | int32可空 | --dump-w-base（默认关） | ☐待裁定 |
| 5 | actual_exit_idx/date | 内存11 | closed_detail L120 的t，仅已平仓 | w_base_teeth.csv.gz actual_exit_idx,actual_exit_date（未平仓空值+标记待裁定） | int32可空 / date可空 | --dump-w-base（默认关） | ☐待裁定 |
| 6 | code | 内存11 | 引擎内存可定位（变量/行未核实） | w_base_teeth.csv.gz 同名列 | string(6位保留前导零，禁转int) | --dump-w-base（默认关） | ☐待裁定 |
| 7 | trade_idx/date | 内存11 | 全1431日日历映射（具体行未核实） | w_calendar.csv.gz trade_idx,trade_date（1431行草案） | int32 / date(YYYY-MM-DD) | --dump-w-calendar（默认关） | ☐待裁定 |
| 8 | is_candidate_day | 内存11 | cands_fresh L73/L234，含above[t-1]（L67/L73）；736未在output打印 | w_calendar.csv.gz 同名列 | bool | --dump-w-calendar（默认关） | ☐待裁定 |
| 9 | pool_size+gate_pass | 内存11 | cands_fresh L73/L234；pool_size口径待定（1825） | w_calendar.csv.gz pool_size,gate_pass | int16 / bool | --dump-w-calendar（默认关） | ☐待裁定 |
| 10 | shifted_idx | 内存11 | 平移段rt/seen/roll_dist L614-616（越界齿过滤前追加） | w_shift.csv.gz 同名列（行键口径待裁定） | int32 | --dump-w-shift（默认关） | ☐待裁定 |
| 11 | snapped_idx | 内存11 | 平移段 L614-616（顺延后落点） | w_shift.csv.gz 同名列（去重/越界齿留行与否待裁定） | int32可空 | --dump-w-shift（默认关） | ☐待裁定 |
| 12 | dedup/skipped_flag+reason | 新增1 | 缺失须新增：seen去重静默、busy跳过计数被丢弃、空池continue未计数 | w_shift.csv.gz skipped_flag,skip_reason（被跳过齿也留行）；备选独立w_skipped.csv.gz | bool / enum string（dedup_seen\|busy\|empty_pool\|out_of_range\|other，枚举待裁定） | --dump-w-shift（默认关；新增记录随开关启用） | ☐待裁定 |

## 待裁定要点（裁定前不实测）

1. 行键与留行口径：第1–6项行键（seed+attempt_idx草案）、nosub无entry与期末未平仓是否留行；第10–12项行键与被去重/越界齿是否留行——直接影响1820的G1/G3/G4对账，未裁定前不得默认。
2. 第9项pool_size口径（len(cands_fresh[t]) vs mask日计数）与第8项候选日总数复现736的校验方式，沿1825未决项，不在本项擅定。
3. 第12项枚举与落盘文件二选一（并入w_shift vs 独立w_skipped）；新增记录逻辑只在开关开时执行为草案要求，是否改变原路径未实测验证。
4. 文件格式csv.gz为草案（可读、可diff）；若改parquet须另裁定类型映射，本项不预设。
5. 本清单不含6项仅可派生与2项reason部分缺失字段；实测项若需齐20字段，须另行裁定其派生/补记录口径，不得默认已覆盖。

## 结论与下一步

结论一句：1825的11项内存字段+1项新增记录已逐项给出落盘位置（3个dump文件草案）/类型/默认关开关草案，12项全☐待裁定，未改引擎、未实测、不报过线。

下一步：裁定上表12项与5个要点后，实测项再按裁定版改1800引擎加dump、先核att_days↔closed_detail对齐与候选日736复现、过1820的G1–G5后再报P(w=0)/分位；不据此改持仓期、不扫δ挑档。
